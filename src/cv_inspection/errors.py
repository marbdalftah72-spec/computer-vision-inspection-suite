"""Typed errors for the Computer Vision Inspection Suite."""
class InspectionError(Exception):
    """Base error."""
class ValidationError(InspectionError, ValueError):
    """Invalid input, recipe, image, or configuration."""
class ImageFormatError(InspectionError, ValueError):
    """Unsupported or malformed image data."""
class CalibrationError(InspectionError, ValueError):
    """Invalid calibration."""
class PipelineError(InspectionError, RuntimeError):
    """Pipeline execution failure."""
class PersistenceError(InspectionError, RuntimeError):
    """Storage failure."""
class NotFoundError(InspectionError, KeyError):
    """Requested record does not exist."""
