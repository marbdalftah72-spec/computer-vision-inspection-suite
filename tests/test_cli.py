import io, json, tempfile, unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from cv_inspection.cli import main

def run_cli(argv):
    out,err=io.StringIO(),io.StringIO()
    with redirect_stdout(out),redirect_stderr(err):
        code=main(argv)
    return code,out.getvalue(),err.getvalue()

class TestCli(unittest.TestCase):
    def test_health(self):
        code,out,_=run_cli(["health"]); self.assertEqual(code,0)
        self.assertEqual(json.loads(out)["status"],"ok")
    def test_recipes(self):
        code,out,_=run_cli(["recipes"]); self.assertEqual(code,0); self.assertIn("pcb-board",out)
    def test_demo(self):
        code,out,_=run_cli(["demo"]); self.assertEqual(code,0)
        self.assertIn("demo-clean",out); self.assertIn("demo-defective",out)
    def test_inspect_clean_exit0(self):
        code,out,_=run_cli(["inspect","--defect","none"])
        self.assertEqual(code,0); self.assertIn("PASS",out)
    def test_inspect_defective_exit2_json(self):
        code,out,_=run_cli(["inspect","--defect","rectangle","--format","json"])
        self.assertEqual(code,2); data=json.loads(out)
        self.assertEqual(data["verdict"],"fail"); self.assertGreaterEqual(data["defect_count"],1)
    def test_inspect_markdown(self):
        code,out,_=run_cli(["inspect","--defect","mixed","--format","markdown"])
        self.assertIn("# Inspection",out)
    def test_generate_and_inspect_file(self):
        with tempfile.TemporaryDirectory() as d:
            path=str(Path(d)/"part.pgm")
            code,out,_=run_cli(["generate","--out",path,"--defect","circle"])
            self.assertEqual(code,0); self.assertTrue(Path(path).exists())
            code,out,_=run_cli(["inspect-file",path])
            self.assertIn("Verdict:",out)
    def test_batch_and_summary_with_store(self):
        with tempfile.TemporaryDirectory() as d:
            store=str(Path(d)/"runs.json")
            code,out,_=run_cli(["batch","--count","10","--store",store])
            self.assertEqual(code,0); self.assertIn("Inspected: 10",out)
            code,out,_=run_cli(["summary","--store",store])
            self.assertEqual(code,0); self.assertEqual(json.loads(out)["count"],10)
    def test_batch_csv(self):
        code,out,_=run_cli(["batch","--count","5","--format","csv"])
        self.assertEqual(code,0); self.assertIn("run_id",out)

if __name__=="__main__": unittest.main()
