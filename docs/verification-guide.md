# Operator verification guide

This additive guide complements the README and the existing docs folder.
It changes no source module and no recipe preset.

## Five-minute verification

```bash
export PYTHONPATH=src
python3 -m cv_inspection demo
python3 -m cv_inspection inspect --defect none
python3 -m cv_inspection inspect --defect mixed --format markdown
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Expected behaviour, as documented in the README: a clean part exits 0;
`inspect` / `inspect-file` exit 2 for fail/review, so the CLI can gate a
shell script or CI job.

## Auditing a verdict

Every classification carries human-readable reasons in the defect notes.
When a verdict looks wrong, check in this order: recipe threshold and
segmentation mode, minimum defect area, pixels-per-mm calibration, then
the rule that produced the label (scratch / crack / dent / hole / stain /
discoloration) and its severity grade.

## Logo

![Computer Vision Inspection logo](assets/logo.svg)

Author: Ammar Abdel Fattah - AI Engineer.
