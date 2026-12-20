import unittest
from cv_inspection import InspectionService, synthetic_part
from cv_inspection.calibration import Calibration, estimate_pixels_per_mm, calibration_error
from cv_inspection.classification import classify_image_quality
from cv_inspection.errors import ValidationError, NotFoundError
from cv_inspection.geometry import Point
from cv_inspection.measurement import measure_distance, measure_angle, check_measurement
from cv_inspection.models import Measurement, InspectionResult
from cv_inspection.pipeline import inspect_image
from cv_inspection.quality import batch_quality_summary, pareto_defects
from cv_inspection.recipes import InspectionRecipe, preset_recipes, get_preset
from cv_inspection.statistics import (mean, median, stdev, percentile, summary,
    control_limits, process_capability, correlation, linear_regression, histogram)

RECT=[{"kind":"rectangle","x":10,"y":8,"width":12,"height":8,"value":30}]
SCRATCH=[{"kind":"line","x1":6,"y1":24,"x2":56,"y2":26,"value":20,"thickness":2}]

class TestStatistics(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(mean([1,2,3]),2); self.assertEqual(median([1,3,2]),2)
        self.assertAlmostEqual(stdev([2,2,2]),0); self.assertEqual(percentile([0,100],50),50)
    def test_summary_and_limits(self):
        s=summary([1,2,3,4]); self.assertEqual(s["count"],4); self.assertEqual(s["max"],4)
        lim=control_limits([10,11,9,10]); self.assertLess(lim["lower"],lim["center"]); self.assertGreater(lim["upper"],lim["center"])
    def test_capability_correlation_regression(self):
        cap=process_capability([10,10.1,9.9,10],9,11); self.assertGreater(cap["cpk"],0)
        self.assertAlmostEqual(correlation([1,2,3],[2,4,6]),1)
        reg=linear_regression([1,2,3],[3,5,7]); self.assertAlmostEqual(reg["slope"],2); self.assertAlmostEqual(reg["intercept"],1)
        self.assertEqual(sum(c for _,_,c in histogram([1,2,3,4],bins=2)),4)

class TestCalibrationMeasurement(unittest.TestCase):
    def test_calibration_conversions(self):
        cal=Calibration(10); self.assertEqual(cal.px_to_mm(100),10); self.assertEqual(cal.mm_to_px(5),50)
        self.assertEqual(cal.area_px_to_mm2(100),1)
        self.assertEqual(cal.distance_mm(Point(0,0),Point(30,40)),5)
    def test_calibration_from_reference(self):
        cal=Calibration.from_two_points(Point(0,0),Point(200,0),20)
        self.assertEqual(cal.pixels_per_mm,10)
        self.assertAlmostEqual(estimate_pixels_per_mm([(100,10),(200,20)]),10)
        self.assertEqual(calibration_error(cal,[(100,10)])["mean_abs_error_mm"],0)
    def test_measurements(self):
        self.assertEqual(measure_distance(Point(0,0),Point(30,40),Calibration(10)).value,5)
        self.assertAlmostEqual(measure_angle(Point(1,0),Point(0,0),Point(0,1)).value,90)
        m=Measurement("width",10.1,"mm",nominal=10,tolerance=0.2)
        self.assertTrue(m.within_tolerance); self.assertEqual(check_measurement(m),"pass")

class TestRecipesPipeline(unittest.TestCase):
    def test_presets_exist_and_validate(self):
        presets=preset_recipes(); self.assertGreaterEqual(len(presets),6)
        self.assertEqual(get_preset("pcb-board").name,"pcb-board")
        with self.assertRaises(ValidationError): get_preset("nope")
        with self.assertRaises(ValidationError): InspectionRecipe("bad",threshold=999)
        with self.assertRaises(ValidationError): InspectionRecipe.from_dict({"name":"x","bogus":1})
    def test_recipe_json_roundtrip(self):
        r=get_preset("textile"); self.assertEqual(InspectionRecipe.from_json(r.to_json()).to_dict(),r.to_dict())
    def test_clean_part_passes(self):
        result=inspect_image(synthetic_part(defects=[]),get_preset("general-surface"))
        self.assertEqual(result.verdict,"pass"); self.assertEqual(result.defect_count,0); self.assertEqual(result.score,1.0)
    def test_defective_part_fails(self):
        result=inspect_image(synthetic_part(defects=RECT),get_preset("general-surface"))
        self.assertEqual(result.defect_count,1); self.assertEqual(result.verdict,"fail")
        self.assertLess(result.score,1.0); self.assertTrue(result.measurements)
    def test_scratch_classified_elongated(self):
        result=inspect_image(synthetic_part(defects=SCRATCH),get_preset("general-surface"))
        self.assertGreaterEqual(result.defect_count,1)
        self.assertIn(result.defects[0].defect_type,("scratch","crack"))
    def test_all_segmentation_methods_run(self):
        img=synthetic_part(defects=RECT)
        for method in ("fixed","otsu","adaptive","kmeans"):
            recipe=InspectionRecipe(f"r-{method}",segmentation=method)
            result=inspect_image(img,recipe)
            self.assertIn(result.verdict,("pass","fail","review"))
            self.assertGreaterEqual(result.defect_count,1,method)
    def test_result_dict_roundtrip(self):
        result=inspect_image(synthetic_part(defects=RECT),get_preset("general-surface"))
        restored=InspectionResult.from_dict(result.to_dict())
        self.assertEqual(restored.run_id,result.run_id); self.assertEqual(restored.defect_count,1)
        self.assertEqual(restored.defects[0].box,result.defects[0].box)
    def test_capture_quality(self):
        self.assertEqual(classify_image_quality(10,20,0.1).label,"underexposed")
        self.assertEqual(classify_image_quality(240,20,0.1).label,"overexposed")
        self.assertEqual(classify_image_quality(120,40,0.05).label,"good")
    def test_batch_summary_and_pareto(self):
        svc=InspectionService()
        results=[svc.inspect_synthetic(defects=[]),svc.inspect_synthetic(defects=RECT)]
        s=batch_quality_summary(results)
        self.assertEqual(s["count"],2); self.assertEqual(s["passed"],1)
        self.assertTrue(pareto_defects(results))
        self.assertEqual(batch_quality_summary([])["count"],0)

if __name__=="__main__": unittest.main()
