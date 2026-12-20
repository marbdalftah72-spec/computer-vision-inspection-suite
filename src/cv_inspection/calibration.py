"""Camera / measurement calibration: pixel<->mm, reference targets."""
from __future__ import annotations
import math
from dataclasses import dataclass
from .errors import CalibrationError
from .geometry import Point
from .validation import validate_positive

@dataclass
class Calibration:
    pixels_per_mm: float = 10.0
    origin_x: float = 0.0
    origin_y: float = 0.0
    rotation_degrees: float = 0.0
    def __post_init__(self):
        if self.pixels_per_mm<=0: raise CalibrationError("pixels_per_mm > 0")
    @property
    def mm_per_pixel(self): return 1/self.pixels_per_mm
    def px_to_mm(self,px): return px/self.pixels_per_mm
    def mm_to_px(self,mm): return mm*self.pixels_per_mm
    def area_px_to_mm2(self,area_px): return area_px/(self.pixels_per_mm**2)
    def point_to_mm(self,p: Point) -> Point:
        x=(p.x-self.origin_x)/self.pixels_per_mm
        y=(p.y-self.origin_y)/self.pixels_per_mm
        if self.rotation_degrees:
            r=math.radians(-self.rotation_degrees)
            x,y=x*math.cos(r)-y*math.sin(r),x*math.sin(r)+y*math.cos(r)
        return Point(x,y)
    def distance_mm(self,a: Point,b: Point): return a.distance_to(b)/self.pixels_per_mm
    def to_dict(self):
        return {"pixels_per_mm":self.pixels_per_mm,"origin_x":self.origin_x,
                "origin_y":self.origin_y,"rotation_degrees":self.rotation_degrees}
    @classmethod
    def from_dict(cls,d): return cls(**{k:d[k] for k in ("pixels_per_mm","origin_x","origin_y","rotation_degrees") if k in d})
    @classmethod
    def from_reference(cls,measured_px,known_mm):
        validate_positive(measured_px,"measured_px"); validate_positive(known_mm,"known_mm")
        return cls(pixels_per_mm=measured_px/known_mm)
    @classmethod
    def from_two_points(cls,a: Point,b: Point,known_mm):
        return cls.from_reference(a.distance_to(b),known_mm)

def estimate_pixels_per_mm(observations):
    """observations: [(px, mm), ...] least-squares through origin."""
    if not observations: raise CalibrationError("observations required")
    num=sum(px*mm for px,mm in observations)
    den=sum(mm*mm for px,mm in observations)
    if den==0: raise CalibrationError("degenerate observations")
    return num/den

def calibration_error(calibration: Calibration, observations):
    if not observations: raise CalibrationError("observations required")
    errors=[abs(calibration.px_to_mm(px)-mm) for px,mm in observations]
    return {"mean_abs_error_mm":sum(errors)/len(errors),"max_abs_error_mm":max(errors),
            "count":len(errors)}
