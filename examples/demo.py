"""Runnable example: clean vs defective parts, batch, reports, persistence.

Run:  PYTHONPATH=src python3 examples/demo.py
"""
import json, tempfile
from pathlib import Path
from cv_inspection import InspectionService, synthetic_part
from cv_inspection.annotation import annotate_defects, ascii_preview
from cv_inspection.persistence import SqliteStore
from cv_inspection.reporting import result_to_text

def main():
    with tempfile.TemporaryDirectory() as tmp:
        svc = InspectionService(store=SqliteStore(str(Path(tmp) / "runs.db")))
        print("recipes:", ", ".join(svc.list_recipes()))
        clean = svc.inspect_synthetic(defects=[], name="clean-part")
        print(result_to_text(clean)); print()
        defective_image = synthetic_part(defects=[
            {"kind": "rectangle", "x": 10, "y": 8, "width": 12, "height": 8, "value": 30},
            {"kind": "line", "x1": 6, "y1": 38, "x2": 54, "y2": 40, "value": 20, "thickness": 2},
        ], name="defective-part")
        bad = svc.inspect(defective_image, "general-surface")
        print(result_to_text(bad)); print()
        print("annotated preview:")
        print(ascii_preview(annotate_defects(defective_image, bad.defects), width=64))
        images = [synthetic_part(name=f"part-{i}", seed=i,
                                 defects=[] if i % 2 else
                                 [{"kind": "circle", "x": 32, "y": 24, "radius": 6, "value": 25}])
                  for i in range(10)]
        outcome = svc.inspect_batch(images)
        print("\nbatch summary:")
        print(json.dumps(outcome.summary, indent=2, default=str))
        print("\nmarkdown report for the defective part:\n")
        print(svc.report(bad.run_id, format="markdown"))

if __name__ == "__main__":
    main()
