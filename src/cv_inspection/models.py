"""Domain models: defects, measurements, inspection results."""
from __future__ import annotations
import time, uuid
from dataclasses import dataclass, field, asdict
from enum import Enum
from .geometry import BoundingBox, Point
from .validation import validate_probability, validate_name

class Severity(str,Enum):
    INFO="info"; MINOR="minor"; MAJOR="major"; CRITICAL="critical"
    @property
    def rank(self): return ["info","minor","major","critical"].index(self.value)

class Verdict(str,Enum):
    PASS="pass"; FAIL="fail"; REVIEW="review"

class DefectType(str,Enum):
    SCRATCH="scratch"; DENT="dent"; STAIN="stain"; CRACK="crack"
    HOLE="hole"; DISCOLORATION="discoloration"; MISSING_FEATURE="missing_feature"
    EXTRA_FEATURE="extra_feature"; UNKNOWN="unknown"

@dataclass
class Defect:
    defect_type: str
    box: BoundingBox
    confidence: float = 0.8
    severity: str = "minor"
    area_px: int = 0
    centroid: Point | None = None
    mean_intensity: float = 0.0
    notes: str = ""
    def __post_init__(self):
        validate_probability(self.confidence,"confidence")
        if self.severity not in {s.value for s in Severity}:
            raise ValueError(f"bad severity {self.severity}")
        if self.area_px==0: self.area_px=self.box.area
        if self.centroid is None: self.centroid=self.box.center
    def to_dict(self):
        return {"defect_type":self.defect_type,"box":self.box.to_dict(),
                "confidence":self.confidence,"severity":self.severity,
                "area_px":self.area_px,"centroid":self.centroid.to_dict(),
                "mean_intensity":self.mean_intensity,"notes":self.notes}
    @classmethod
    def from_dict(cls,d):
        return cls(d["defect_type"],BoundingBox.from_dict(d["box"]),d.get("confidence",0.8),
                   d.get("severity","minor"),d.get("area_px",0),
                   Point.from_dict(d["centroid"]) if d.get("centroid") else None,
                   d.get("mean_intensity",0.0),d.get("notes",""))

@dataclass
class Measurement:
    name: str; value: float; unit: str="px"; nominal: float|None=None
    tolerance: float|None=None
    @property
    def deviation(self):
        return None if self.nominal is None else self.value-self.nominal
    @property
    def within_tolerance(self):
        if self.nominal is None or self.tolerance is None: return None
        return abs(self.value-self.nominal) <= self.tolerance
    def to_dict(self): return asdict(self)|{"deviation":self.deviation,"within_tolerance":self.within_tolerance}
    @classmethod
    def from_dict(cls,d):
        return cls(d["name"],float(d["value"]),d.get("unit","px"),d.get("nominal"),d.get("tolerance"))

@dataclass
class InspectionResult:
    image_name: str
    recipe_name: str
    verdict: str
    score: float
    defects: list = field(default_factory=list)
    measurements: list = field(default_factory=list)
    image_width: int = 0
    image_height: int = 0
    duration_ms: float = 0.0
    run_id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    created_at: float = field(default_factory=time.time)
    metadata: dict = field(default_factory=dict)
    def __post_init__(self):
        validate_name(self.recipe_name,"recipe_name")
        validate_probability(self.score,"score")
        if self.verdict not in {v.value for v in Verdict}:
            raise ValueError(f"bad verdict {self.verdict}")
    @property
    def defect_count(self): return len(self.defects)
    @property
    def passed(self): return self.verdict=="pass"
    @property
    def worst_severity(self):
        if not self.defects: return "info"
        return max(self.defects,key=lambda d: Severity(d.severity).rank).severity
    @property
    def total_defect_area(self): return sum(d.area_px for d in self.defects)
    def defect_counts_by_type(self):
        out={}
        for d in self.defects: out[d.defect_type]=out.get(d.defect_type,0)+1
        return out
    def to_dict(self):
        return {"run_id":self.run_id,"image_name":self.image_name,"recipe_name":self.recipe_name,
                "verdict":self.verdict,"score":self.score,
                "defects":[d.to_dict() for d in self.defects],
                "measurements":[m.to_dict() for m in self.measurements],
                "image_width":self.image_width,"image_height":self.image_height,
                "duration_ms":self.duration_ms,"created_at":self.created_at,
                "metadata":self.metadata,"defect_count":self.defect_count,
                "worst_severity":self.worst_severity}
    @classmethod
    def from_dict(cls,d):
        return cls(image_name=d["image_name"],recipe_name=d["recipe_name"],verdict=d["verdict"],
                   score=float(d["score"]),defects=[Defect.from_dict(x) for x in d.get("defects",[])],
                   measurements=[Measurement.from_dict(x) for x in d.get("measurements",[])],
                   image_width=d.get("image_width",0),image_height=d.get("image_height",0),
                   duration_ms=d.get("duration_ms",0.0),run_id=d.get("run_id",uuid.uuid4().hex[:16]),
                   created_at=d.get("created_at",time.time()),metadata=d.get("metadata",{}))
