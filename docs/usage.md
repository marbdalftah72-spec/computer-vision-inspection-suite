# Usage guide

## CLI

```bash
export PYTHONPATH=src
python3 -m cv_inspection demo
python3 -m cv_inspection recipes
python3 -m cv_inspection inspect --defect rectangle|circle|scratch|mixed|none
python3 -m cv_inspection inspect --defect mixed --format json|markdown|html|text
python3 -m cv_inspection inspect --recipe pcb-board --store runs.db
python3 -m cv_inspection generate --out part.pgm --defect circle
python3 -m cv_inspection inspect-file part.pgm --recipe metal-part
python3 -m cv_inspection batch --count 50 --store runs.json --format csv
python3 -m cv_inspection summary --store runs.json
python3 -m cv_inspection health
```

`--store` ending in `.db`/`.sqlite` selects SQLite; anything else is JSON.
`inspect` exits `0` on pass, `2` on fail/review.

## Inspecting your own images

Save grayscale frames as PGM (P2 ASCII or P5 binary, maxval 255) — most
tools can export PGM, and it needs no decoder library. Or build a
`GrayImage` directly from rows of ints in code, or convert RGB rows with
`cv_inspection.image.rgb_to_gray`.

## Tuning a recipe

- Defects missed → lower `min_defect_area`, raise `threshold` (dark-defect
  mode marks pixels below threshold), or switch `segmentation` to `otsu`.
- False alarms from texture → raise `min_defect_area`, keep `blur=True`,
  or use `adaptive` segmentation under uneven lighting.
- Bright defects on dark parts → set `invert=False`.
- Measurements wrong → calibrate: photograph a known length, then
  `Calibration.from_two_points(a, b, known_mm)` gives `pixels_per_mm`.

## Batch quality review

`svc.summary()` returns yield, mean/min/max score, defect counts by type,
score control limits, and a defect Pareto — the inputs for a shift report
or an SPC chart. `svc.batch_report("csv")` feeds spreadsheets;
`batch_report("defects-csv")` gives one row per defect.
