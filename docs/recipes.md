# Recipes

A recipe is validated configuration data — change behaviour without
changing code. Unknown fields, out-of-range thresholds, and bad choices
are rejected with `ValidationError` at construction and on JSON load.

## Fields

| Field | Default | Meaning |
|---|---|---|
| `name` | required | unique recipe name |
| `threshold` | 110 | fixed-threshold cut-off, 0–255 |
| `invert` | `true` | `true` = defects darker than background |
| `segmentation` | `fixed` | `fixed` \| `otsu` \| `adaptive` \| `kmeans` |
| `min_defect_area` | 8 | blobs smaller than this (px) are ignored |
| `max_defect_area` | `null` | optional upper blob size |
| `blur` | `true` | Gaussian blur before segmentation |
| `max_defects_allowed` | 0 | defects tolerated before review/fail |
| `max_total_defect_ratio` | 0.02 | defect area / image area fail limit |
| `review_score_below` | 0.85 | score under this needs review |
| `fail_on_severity` | `major` | severity at/above which defects fail |
| `pixels_per_mm` | 10.0 | measurement calibration |
| `expected_objects` | `null` | exact blob count required, if set |
| `tags`, `description` | `[]`, `""` | documentation metadata |

## Presets

| Preset | Tuned for |
|---|---|
| `general-surface` | default dark-defect surface inspection |
| `pcb-board` | small defects, fine calibration (20 px/mm) |
| `metal-part` | Otsu segmentation on machined parts |
| `textile` | adaptive threshold, some defects allowed |
| `bottle-cap` | packaging closures, 15 px/mm |
| `glass-panel` | no blur; even minor cracks fail |

## Example JSON

```json
{
  "name": "my-line",
  "threshold": 100,
  "segmentation": "otsu",
  "min_defect_area": 6,
  "max_defects_allowed": 1,
  "fail_on_severity": "critical",
  "pixels_per_mm": 12.5,
  "description": "Line 3 final check"
}
```

Load with `InspectionRecipe.load("my-line.json")` or pass the dict to
`InspectionService.create_recipe(...)`.
