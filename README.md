# Computer Vision Inspection Suite

A runnable, **dependency-free** (Python standard library only)
visual-inspection toolkit. It models a visual-inspection workflow — capture-side image handling, preprocessing,
segmentation, detection, defect classification, calibrated measurement,
pass/fail quality judgement, batch processing, reporting, and persistence —
without requiring a camera, native libraries, or any third-party package.

Synthetic part generation is built in, so the whole system can be demoed,
tested, and benchmarked deterministically on any machine.

## Highlights

- **23 source modules** in `src/cv_inspection/`, each with one clear job
- **Image model** — grayscale images, synthetic parts with planted defects,
  PGM (P2/P5) read/write, RGB→gray conversion
- **Preprocessing** — threshold, invert, normalize, contrast stretch,
  histogram + equalization, box/Gaussian blur, sharpen, median filter,
  erode/dilate/opening/closing, flip, rotate, resize, crop, pad, gamma
- **Segmentation** — Otsu, adaptive (integral-image) threshold, 1-D k-means,
  region growing
- **Detection** — connected components, blobs (area, centroid, perimeter,
  fill ratio, circularity), Sobel edges, corners, template matching,
  non-maximum suppression
- **Classification** — auditable rule-based defect labels
  (scratch / crack / dent / hole / stain / discoloration) with reasons,
  severity grading, capture-quality assessment
- **Measurement & calibration** — pixels-per-mm calibration from reference
  targets, distances, angles, blob dimensions, equivalent diameter
- **Recipes** — validated, JSON-serialisable inspection configurations with
  presets for general surface, PCB, metal part, textile, bottle cap, glass
- **Pipeline & quality** — preprocess → segment → detect → classify →
  measure → verdict, scoring, SPC-style batch summaries, defect Pareto
- **Batch & jobs** — batch processor with per-frame failure isolation and
  progress callbacks, in-memory job queue
- **Reporting** — text, Markdown, HTML, JSON, CSV (results and defects)
- **Persistence** — JSON file store and SQLite store (indexed queries)
- **API-like facade** — `InspectionService` mirrors a REST layer in-process
- **CLI** — demo, inspect, inspect-file, recipes, batch, generate, summary, health
- **Annotation** — defect box overlays and ASCII previews

## Quick start

No installation or dependencies are required. Python 3.10+.

```bash
cd computer-vision-inspection-suite
export PYTHONPATH=src

python3 -m cv_inspection demo
python3 -m cv_inspection recipes
python3 -m cv_inspection inspect --defect mixed --format markdown
python3 -m cv_inspection inspect --defect none          # clean part, exit 0
python3 -m cv_inspection generate --out /tmp/part.pgm --defect circle
python3 -m cv_inspection inspect-file /tmp/part.pgm --recipe metal-part
python3 -m cv_inspection batch --count 20 --store /tmp/results.json
python3 -m cv_inspection summary --store /tmp/results.json
python3 -m cv_inspection health
```

Exit code of `inspect` / `inspect-file` is `0` for pass and `2` for
fail/review, so the CLI composes with shell scripts and CI gates.

## Python API

```python
from cv_inspection import InspectionService, synthetic_part

svc = InspectionService()
print(svc.list_recipes())

clean = svc.inspect_synthetic("general-surface", defects=[])
bad = svc.inspect_synthetic("pcb-board", defects=[
    {"kind": "rectangle", "x": 10, "y": 8, "width": 12, "height": 8, "value": 30},
    {"kind": "line", "x1": 6, "y1": 36, "x2": 54, "y2": 38, "value": 20},
])
print(clean.verdict, clean.score)
print(bad.verdict, bad.defect_count, bad.defect_counts_by_type())
print(svc.report(bad.run_id, format="markdown"))
print(svc.summary())
```

Custom recipes are plain validated data:

```python
svc.create_recipe({
    "name": "my-line", "threshold": 100, "min_defect_area": 6,
    "segmentation": "otsu", "pixels_per_mm": 12.5,
    "max_defects_allowed": 1, "fail_on_severity": "critical",
})
```

Persist runs to JSON or SQLite:

```python
from cv_inspection.persistence import SqliteStore
svc = InspectionService(store=SqliteStore("inspection.db"))
```

## How inspection works

1. **Preprocess** — optional Gaussian blur to suppress sensor noise.
2. **Segment** — fixed threshold, Otsu, adaptive, or k-means, per recipe.
   By default defects are darker than the background (`invert=True`).
3. **Detect** — connected components become blobs with shape features.
4. **Classify** — transparent rules label each blob and grade severity.
5. **Measure** — calibrated mm / mm² measurements of image and objects.
6. **Judge** — a 0–1 score plus recipe rules produce pass / review / fail.

Every classification carries human-readable `reasons` (stored in the
defect's `notes`), because an operator must be able to audit a verdict.

## Project layout

```
src/cv_inspection/
  errors.py        typed exceptions
  validation.py    shared input validation
  geometry.py      Point, BoundingBox, Polygon, angles
  statistics.py    descriptive stats, SPC, capability, regression
  image.py         GrayImage, synthetic parts, PGM I/O
  preprocessing.py filters, morphology, transforms, histogram
  segmentation.py  Otsu, adaptive, k-means, region growing
  detection.py     components, blobs, Sobel, corners, template match, NMS
  classification.py defect rules, severity, capture quality
  calibration.py   pixels-per-mm calibration
  measurement.py   dimensional measurements
  models.py        Defect, Measurement, InspectionResult
  recipes.py       InspectionRecipe + presets
  quality.py       scoring, verdicts, batch summaries, Pareto
  pipeline.py      end-to-end inspection pipeline
  batch.py         batch processor + job queue
  annotation.py    box overlays, ASCII preview
  reporting.py     text / Markdown / HTML / JSON / CSV
  persistence.py   JSON store + SQLite store
  api.py           InspectionService facade
  cli.py           command-line interface
tests/             unittest suite (50+ tests)
docs/              architecture, usage, API reference, recipes
examples/          runnable example script
```

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Documentation

- [Architecture](docs/architecture.md)
- [Usage guide](docs/usage.md)
- [API reference](docs/api.md)
- [Recipes](docs/recipes.md)

## Design notes & limits

- Grayscale, in-memory, pure Python: ideal for teaching, prototyping,
  recipe development, and deterministic testing. It is not a replacement
  for a GPU/native vision stack on a high-speed line.
- Rule-based classification is deliberately auditable; swap
  `classification.py` for a learned model behind the same `Defect`
  interface when labelled data exists.
- PGM is the interchange format because it is trivially readable/writable
  with the standard library alone.

## Author

Ammar Abdel Fattah (عمار عبد الفتاح) — AI Engineer

## License

MIT — see [LICENSE](LICENSE).


---

## 🖼️ Project Snapshot

![Computer Vision Inspection cover](https://capsule-render.vercel.app/api?type=waving&color=0:11998e,100:38ef7d&height=160&section=header&text=Computer%20Vision%20Inspection&fontSize=36&fontColor=ffffff&animation=fadeIn)

![Computer Vision Inspection repository card](https://github-readme-stats.vercel.app/api/pin/?username=marbdalftah72-spec&repo=computer-vision-inspection-suite&theme=tokyonight&hide_border=true)

[🌐 Portfolio](https://marbdalftah72-spec.github.io/portfolio/) · [🐙 GitHub Profile](https://github.com/marbdalftah72-spec)
