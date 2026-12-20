import json, tempfile, unittest
from pathlib import Path
from cv_inspection import InspectionService, synthetic_part
from cv_inspection.annotation import annotate_defects, ascii_preview, overlay_mask
from cv_inspection.batch import BatchProcessor, JobQueue
from cv_inspection.errors import NotFoundError, ValidationError
from cv_inspection.persistence import JsonStore, SqliteStore
from cv_inspection.recipes import get_preset
from cv_inspection.reporting import (result_to_text,result_to_markdown,result_to_html,
    results_to_csv,defects_to_csv,batch_to_markdown,result_to_json)

RECT=[{"kind":"rectangle","x":10,"y":8,"width":12,"height":8,"value":30}]

class TestApi(unittest.TestCase):
    def test_health_and_recipes(self):
        svc=InspectionService(); self.assertEqual(svc.health()["status"],"ok")
        self.assertIn("general-surface",svc.list_recipes())
        with self.assertRaises(NotFoundError): svc.get_recipe("missing")
    def test_create_and_delete_recipe(self):
        svc=InspectionService()
        svc.create_recipe({"name":"my-line","threshold":100,"min_defect_area":5})
        self.assertIn("my-line",svc.list_recipes())
        self.assertTrue(svc.delete_recipe("my-line"))
        with self.assertRaises(ValidationError): svc.create_recipe({"name":"x","threshold":999})
    def test_inspect_and_query(self):
        svc=InspectionService()
        bad=svc.inspect_synthetic(defects=RECT)
        svc.inspect_synthetic(defects=[])
        self.assertEqual(len(svc.list_results()),2)
        self.assertEqual(len(svc.list_results(verdict="pass")),1)
        self.assertEqual(svc.get_result(bad.run_id).run_id,bad.run_id)
        with self.assertRaises(NotFoundError): svc.get_result("nope")
    def test_summary_and_reports(self):
        svc=InspectionService(); bad=svc.inspect_synthetic(defects=RECT)
        self.assertEqual(svc.summary()["count"],1)
        for fmt in ("text","markdown","html","json"):
            self.assertTrue(svc.report(bad.run_id,format=fmt))
        self.assertIn("run_id",svc.batch_report("csv"))
        self.assertIn("defect_type",svc.batch_report("defects-csv"))
        with self.assertRaises(ValidationError): svc.report(bad.run_id,format="xml")
    def test_enqueue(self):
        svc=InspectionService(); job=svc.enqueue("part-1")
        self.assertEqual(job["status"],"queued"); self.assertEqual(svc.health()["queued_jobs"],1)

class TestPersistence(unittest.TestCase):
    def _exercise(self,store):
        svc=InspectionService(store=store)
        bad=svc.inspect_synthetic(defects=RECT); svc.inspect_synthetic(defects=[])
        svc.create_recipe({"name":"stored-recipe","threshold":95})
        self.assertEqual(store.get_result(bad.run_id).defect_count,1)
        self.assertEqual(len(store.list_results()),2)
        self.assertEqual(len(store.list_results(verdict="pass")),1)
        self.assertEqual(store.get_recipe("stored-recipe").threshold,95)
        self.assertTrue(store.delete_result(bad.run_id))
        with self.assertRaises(NotFoundError): store.get_result(bad.run_id)
    def test_json_store(self):
        with tempfile.TemporaryDirectory() as d:
            self._exercise(JsonStore(str(Path(d)/"store.json")))
    def test_sqlite_store(self):
        with tempfile.TemporaryDirectory() as d:
            store=SqliteStore(str(Path(d)/"store.db"))
            self._exercise(store)
            self.assertEqual(store.count_results(),1)
            self.assertIn("pass",store.verdict_counts())
            store.close()
    def test_sqlite_memory(self):
        store=SqliteStore(":memory:"); self.assertEqual(store.count_results(),0); store.close()

class TestBatchReportingAnnotation(unittest.TestCase):
    def test_batch_processor_and_progress(self):
        seen=[]
        images=[synthetic_part(defects=[],name="a"),synthetic_part(defects=RECT,name="b")]
        outcome=BatchProcessor(get_preset("general-surface"),
                               on_progress=lambda i,n,img: seen.append(i)).process(images)
        self.assertEqual(len(outcome.results),2); self.assertEqual(outcome.failures,[])
        self.assertEqual(seen,[1,2]); self.assertEqual(outcome.summary["count"],2)
    def test_job_queue(self):
        q=JobQueue(); q.enqueue("a","general-surface"); q.enqueue("b","general-surface")
        self.assertEqual(len(q),2); job=q.dequeue(); self.assertEqual(job["status"],"running")
        q.complete(job["id"]); self.assertEqual(len(q.pending()),1)
        with self.assertRaises(KeyError): q.complete(999)
    def test_reporting_formats(self):
        svc=InspectionService(); bad=svc.inspect_synthetic(defects=RECT)
        self.assertIn("FAIL",result_to_text(bad))
        self.assertIn("| Type |",result_to_markdown(bad))
        self.assertIn("<table>",result_to_html(bad))
        self.assertEqual(json.loads(result_to_json(bad))["run_id"],bad.run_id)
        self.assertIn(bad.run_id,results_to_csv([bad]))
        self.assertIn(bad.defects[0].defect_type,defects_to_csv([bad]))
        self.assertIn("Batch inspection report",batch_to_markdown([bad]))
    def test_annotation(self):
        img=synthetic_part(defects=RECT)
        svc=InspectionService(); bad=svc.inspect(img)
        annotated=annotate_defects(img,bad.defects)
        self.assertEqual(annotated.size,img.size)
        preview=ascii_preview(img,width=32)
        self.assertEqual(len(preview.splitlines()[0]),32)
        self.assertEqual(overlay_mask(img,img).size,img.size)

if __name__=="__main__": unittest.main()
