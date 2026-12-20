"""Inspection pipeline: preprocess -> segment -> detect -> classify -> judge."""
from __future__ import annotations
import time
from .classification import blobs_to_defects, classify_image_quality
from .detection import find_blobs, edge_density
from .errors import PipelineError
from .measurement import image_measurements
from .models import InspectionResult
from .preprocessing import gaussian_blur, threshold, image_stats
from .quality import score_defects, decide_verdict
from .segmentation import otsu_segment, adaptive_threshold, kmeans_segment

class InspectionPipeline:
    def __init__(self,recipe):
        self.recipe=recipe
    def segment(self,image):
        r=self.recipe
        work=gaussian_blur(image) if r.blur else image
        if r.segmentation=="otsu":
            binary=otsu_segment(work,invert=r.invert)
        elif r.segmentation=="adaptive":
            binary=adaptive_threshold(work)
            if r.invert:
                from .preprocessing import invert
                binary=invert(binary)
        elif r.segmentation=="kmeans":
            segmented,_=kmeans_segment(work,k=2)
            binary=threshold(segmented,128,invert=r.invert)
        else:
            # threshold(invert=True) marks dark pixels; recipe.invert=True
            # means defects are darker than the background.
            binary=threshold(work,r.threshold,invert=r.invert)
        return work,binary
    def run(self,image):
        start=time.perf_counter()
        try:
            work,binary=self.segment(image)
            blobs=find_blobs(binary,source=image,
                             min_area=self.recipe.min_defect_area,
                             max_area=self.recipe.max_defect_area)
            stats=image_stats(image)
            background=stats["median"]
            defects=blobs_to_defects(blobs,image.size,background)
            score=score_defects(defects,image.size)
            verdict=decide_verdict(defects,score,self.recipe,image.size)
            if self.recipe.expected_objects is not None and len(blobs)!=self.recipe.expected_objects:
                verdict="fail" if verdict=="pass" else verdict
            measurements=image_measurements(image,binary,self.recipe.calibration)
            capture=classify_image_quality(stats["mean"],stats["stdev"],edge_density(image))
            duration=(time.perf_counter()-start)*1000
            return InspectionResult(
                image_name=image.name,recipe_name=self.recipe.name,verdict=verdict,
                score=round(score,6),defects=defects,measurements=measurements,
                image_width=image.width,image_height=image.height,
                duration_ms=round(duration,3),
                metadata={"segmentation":self.recipe.segmentation,
                          "threshold":self.recipe.threshold,
                          "capture_quality":capture.label,
                          "image_mean":stats["mean"],"image_stdev":stats["stdev"]})
        except Exception as exc:
            if isinstance(exc,PipelineError): raise
            raise PipelineError(f"inspection failed for {image.name}: {exc}") from exc

def inspect_image(image,recipe):
    return InspectionPipeline(recipe).run(image)
