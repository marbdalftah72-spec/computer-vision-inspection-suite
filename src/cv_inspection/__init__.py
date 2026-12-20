"""Computer Vision Inspection Suite.

A dependency-free (Python standard library only) industrial inspection
toolkit: image model, preprocessing, segmentation, blob/edge detection,
rule-based defect classification, calibrated measurement, recipes,
pipelines, batch processing, reporting, persistence, an API-like service
facade, and a CLI.
"""
from .api import InspectionService
from .calibration import Calibration
from .geometry import BoundingBox, Point, Polygon
from .image import GrayImage, synthetic_part
from .models import Defect, InspectionResult, Measurement, Severity, Verdict
from .pipeline import InspectionPipeline, inspect_image
from .recipes import InspectionRecipe, preset_recipes, get_preset

__version__="1.0.0"
__all__=["InspectionService","Calibration","BoundingBox","Point","Polygon",
         "GrayImage","synthetic_part","Defect","InspectionResult","Measurement",
         "Severity","Verdict","InspectionPipeline","inspect_image",
         "InspectionRecipe","preset_recipes","get_preset","__version__"]
