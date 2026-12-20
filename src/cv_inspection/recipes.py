"""Inspection recipes: named, validated, serialisable configurations."""
from __future__ import annotations
import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from .calibration import Calibration
from .errors import ValidationError
from .validation import validate_name, validate_threshold, validate_positive, validate_choice

SEGMENTATION_METHODS={"otsu","fixed","adaptive","kmeans"}

@dataclass
class InspectionRecipe:
    name: str
    threshold: int = 110
    invert: bool = True            # defects darker than background by default
    segmentation: str = "fixed"
    min_defect_area: int = 8
    max_defect_area: int | None = None
    blur: bool = True
    max_defects_allowed: int = 0
    max_total_defect_ratio: float = 0.02
    review_score_below: float = 0.85
    fail_on_severity: str = "major"
    pixels_per_mm: float = 10.0
    expected_objects: int | None = None
    tags: list = field(default_factory=list)
    description: str = ""
    def __post_init__(self):
        self.name=validate_name(self.name,"recipe name")
        self.threshold=validate_threshold(self.threshold)
        validate_choice(self.segmentation,SEGMENTATION_METHODS,"segmentation")
        if self.min_defect_area<1: raise ValidationError("min_defect_area >=1")
        if self.max_defect_area is not None and self.max_defect_area<self.min_defect_area:
            raise ValidationError("max_defect_area >= min_defect_area")
        if self.max_defects_allowed<0: raise ValidationError("max_defects_allowed >=0")
        if not 0<=self.max_total_defect_ratio<=1: raise ValidationError("ratio 0..1")
        if not 0<=self.review_score_below<=1: raise ValidationError("review score 0..1")
        validate_choice(self.fail_on_severity,{"info","minor","major","critical"},"fail_on_severity")
        validate_positive(self.pixels_per_mm,"pixels_per_mm")
    @property
    def calibration(self): return Calibration(self.pixels_per_mm)
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls,d):
        known={f for f in cls.__dataclass_fields__}
        unknown=set(d)-known
        if unknown: raise ValidationError(f"unknown recipe fields: {sorted(unknown)}")
        return cls(**d)
    def to_json(self): return json.dumps(self.to_dict(),indent=2,sort_keys=True)
    @classmethod
    def from_json(cls,text): return cls.from_dict(json.loads(text))
    def save(self,path):
        Path(path).parent.mkdir(parents=True,exist_ok=True)
        Path(path).write_text(self.to_json()+"\n",encoding="utf-8"); return str(path)
    @classmethod
    def load(cls,path): return cls.from_json(Path(path).read_text(encoding="utf-8"))

def preset_recipes():
    return {
        "general-surface": InspectionRecipe(
            "general-surface",threshold=110,min_defect_area=8,
            description="General dark-defect surface inspection."),
        "pcb-board": InspectionRecipe(
            "pcb-board",threshold=90,min_defect_area=4,max_defects_allowed=0,
            pixels_per_mm=20.0,tags=["electronics"],
            description="Printed circuit board: small defects matter."),
        "metal-part": InspectionRecipe(
            "metal-part",threshold=100,min_defect_area=12,segmentation="otsu",
            pixels_per_mm=8.0,tags=["metal"],
            description="Machined metal part, Otsu segmentation."),
        "textile": InspectionRecipe(
            "textile",threshold=120,min_defect_area=20,segmentation="adaptive",
            max_defects_allowed=2,max_total_defect_ratio=0.05,tags=["fabric"],
            description="Woven fabric with adaptive thresholding."),
        "bottle-cap": InspectionRecipe(
            "bottle-cap",threshold=105,min_defect_area=6,expected_objects=None,
            pixels_per_mm=15.0,tags=["packaging"],
            description="Round packaging closures."),
        "glass-panel": InspectionRecipe(
            "glass-panel",threshold=140,min_defect_area=5,blur=False,
            fail_on_severity="minor",tags=["glass"],
            description="Glass: cracks fail even when minor, no blur."),
    }
def get_preset(name):
    presets=preset_recipes()
    if name not in presets:
        raise ValidationError(f"unknown preset {name!r}; choices {sorted(presets)}")
    return presets[name]
