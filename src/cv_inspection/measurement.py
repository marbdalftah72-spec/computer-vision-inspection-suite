"""Dimensional measurement on images and blobs."""
from __future__ import annotations
import math
from .calibration import Calibration
from .detection import Blob, find_blobs
from .geometry import Point, angle_degrees
from .models import Measurement

def measure_distance(a: Point,b: Point,calibration=None,name="distance"):
    cal=calibration or Calibration()
    return Measurement(name,round(cal.distance_mm(a,b),6),"mm")
def measure_angle(a,b,c,name="angle"):
    return Measurement(name,round(angle_degrees(a,b,c),6),"degrees")
def blob_measurements(blob: Blob,calibration=None,prefix="blob"):
    cal=calibration or Calibration()
    equiv_diameter_px=2*math.sqrt(blob.area/math.pi) if blob.area else 0
    return [
        Measurement(f"{prefix}_width",round(cal.px_to_mm(blob.box.width),6),"mm"),
        Measurement(f"{prefix}_height",round(cal.px_to_mm(blob.box.height),6),"mm"),
        Measurement(f"{prefix}_area",round(cal.area_px_to_mm2(blob.area),6),"mm2"),
        Measurement(f"{prefix}_equivalent_diameter",round(cal.px_to_mm(equiv_diameter_px),6),"mm"),
        Measurement(f"{prefix}_perimeter",round(cal.px_to_mm(blob.perimeter),6),"mm"),
    ]
def image_measurements(image,binary,calibration=None):
    cal=calibration or Calibration()
    blobs=find_blobs(binary,source=image,min_area=1)
    out=[Measurement("image_width",round(cal.px_to_mm(image.width),6),"mm"),
         Measurement("image_height",round(cal.px_to_mm(image.height),6),"mm"),
         Measurement("object_count",float(len(blobs)),"count"),
         Measurement("foreground_area",round(cal.area_px_to_mm2(sum(b.area for b in blobs)),6),"mm2")]
    if blobs:
        out+=blob_measurements(blobs[0],cal,"largest_object")
    return out
def check_measurement(measurement: Measurement):
    if measurement.within_tolerance is None: return "not_specified"
    return "pass" if measurement.within_tolerance else "fail"
def gap_between_blobs(a: Blob,b: Blob,calibration=None):
    cal=calibration or Calibration()
    return Measurement("gap",round(cal.distance_mm(a.centroid,b.centroid),6),"mm")
