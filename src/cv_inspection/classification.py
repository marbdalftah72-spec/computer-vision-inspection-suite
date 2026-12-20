"""Rule-based defect classification from blob shape/intensity features.

Transparent rules are deliberate: in inspection, an operator must be able
to audit *why* a region was called a scratch rather than a stain.
"""
from __future__ import annotations
from dataclasses import dataclass
from .detection import Blob
from .models import Defect

@dataclass
class Classification:
    label: str; confidence: float; reasons: list
    def to_dict(self): return {"label":self.label,"confidence":self.confidence,"reasons":self.reasons}

def extract_features(blob: Blob, image_area: int, background: float=180.0):
    return {
        "area": blob.area, "area_ratio": blob.area/max(1,image_area),
        "aspect_ratio": blob.aspect_ratio, "fill_ratio": blob.fill_ratio,
        "circularity": blob.circularity, "mean_intensity": blob.mean_intensity,
        "contrast": abs(background-blob.mean_intensity),
        "width": blob.box.width, "height": blob.box.height,
        "perimeter": blob.perimeter,
    }

def classify_blob(blob: Blob, image_area: int, background: float=180.0) -> Classification:
    f=extract_features(blob,image_area,background); reasons=[]
    aspect=max(f["aspect_ratio"],1/f["aspect_ratio"]) if f["aspect_ratio"] else 99
    if aspect>=6 and f["fill_ratio"]>0.4:
        reasons.append(f"elongated aspect {aspect:.1f}")
        # very thin + dark -> crack, otherwise scratch
        if min(f["width"],f["height"])<=2 and f["contrast"]>100:
            return Classification("crack",0.82,reasons+["thin and high contrast"])
        return Classification("scratch",0.80,reasons)
    if f["fill_ratio"]>0.92:
        return Classification("missing_feature",0.72,
                              [f"rectangular fill {f['fill_ratio']:.2f}"])
    if f["circularity"]>0.45 and f["fill_ratio"]>0.55:
        reasons.append(f"round circularity {f['circularity']:.2f}")
        if f["contrast"]>120:
            return Classification("hole",0.84,reasons+["very dark centre"])
        return Classification("dent",0.74,reasons)
    if f["area_ratio"]>0.05 and f["contrast"]<70:
        return Classification("discoloration",0.70,[f"large low-contrast area {f['area_ratio']:.2%}"])
    if f["contrast"]<60:
        return Classification("stain",0.68,[f"low contrast {f['contrast']:.0f}"])
    if f["fill_ratio"]<0.35:
        return Classification("crack",0.66,[f"sparse fill {f['fill_ratio']:.2f}"])
    return Classification("unknown",0.55,["no rule matched strongly"])

def severity_for(blob: Blob, image_area: int, label: str) -> str:
    ratio=blob.area/max(1,image_area)
    if label in ("crack","hole") and ratio>0.02: return "critical"
    if ratio>0.05: return "major"
    if ratio>0.01 or label in ("crack","hole"): return "major"
    if ratio>0.001: return "minor"
    return "info"

def blobs_to_defects(blobs, image_area, background=180.0):
    defects=[]
    for blob in blobs:
        c=classify_blob(blob,image_area,background)
        defects.append(Defect(defect_type=c.label,box=blob.box,confidence=c.confidence,
                              severity=severity_for(blob,image_area,c.label),
                              area_px=blob.area,centroid=blob.centroid,
                              mean_intensity=blob.mean_intensity,
                              notes="; ".join(c.reasons)))
    return defects

def classify_image_quality(mean_intensity, stdev_intensity, edge_density_value):
    """Coarse capture-quality label, independent of part defects."""
    if mean_intensity<30: return Classification("underexposed",0.9,["mean < 30"])
    if mean_intensity>225: return Classification("overexposed",0.9,["mean > 225"])
    if stdev_intensity<5: return Classification("low_contrast",0.85,["stdev < 5"])
    if edge_density_value<0.001: return Classification("blurry_or_blank",0.7,["few edges"])
    return Classification("good",0.85,["exposure and contrast in range"])
