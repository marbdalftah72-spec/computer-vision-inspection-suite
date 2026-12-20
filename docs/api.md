# API reference

## `InspectionService` (`cv_inspection.api`)

| Method | Returns |
|---|---|
| `health()` | dict: status, recipe count, in-memory results, queued jobs |
| `list_recipes()` | sorted recipe names |
| `get_recipe(name)` | `InspectionRecipe` (raises `NotFoundError`) |
| `create_recipe(dict \| InspectionRecipe)` | validated, stored recipe |
| `delete_recipe(name)` | `True` |
| `inspect(image, recipe_name)` | `InspectionResult` |
| `inspect_synthetic(recipe_name, defects, width, height, name)` | `InspectionResult` |
| `inspect_pgm(path, recipe_name)` | `InspectionResult` |
| `inspect_batch(images, recipe_name)` | `BatchOutcome` (results + failures + summary) |
| `list_results(recipe_name=None, verdict=None)` | `[InspectionResult]` |
| `get_result(run_id)` | `InspectionResult` |
| `summary()` | batch quality dict + defect Pareto |
| `report(run_id, format)` | text / markdown / html / json string |
| `batch_report(format)` | markdown / csv / defects-csv string |
| `enqueue(image_name, recipe_name)` | job dict |

## Core types

- `GrayImage(pixels, name, metadata)` — `.width/.height/.size`, `.crop(box)`,
  `.draw_rectangle/.draw_circle/.draw_line`, `.save_pgm/.load_pgm`,
  `.blank/.gradient/.checkerboard`, `synthetic_part(...)`.
- `InspectionRecipe` — see [recipes](recipes.md); `.to_json/.from_json`,
  `.save/.load`, `.calibration`.
- `InspectionResult` — `verdict`, `score`, `defects`, `measurements`,
  `defect_count`, `passed`, `worst_severity`, `to_dict/from_dict`.
- `Defect` — `defect_type`, `box`, `confidence`, `severity`, `area_px`,
  `centroid`, `mean_intensity`, `notes` (classification reasons).
- `Measurement` — `name`, `value`, `unit`, optional nominal/tolerance with
  `deviation` and `within_tolerance`.
- `Calibration(pixels_per_mm)` — `px_to_mm`, `mm_to_px`,
  `area_px_to_mm2`, `point_to_mm`, `distance_mm`,
  `from_reference`, `from_two_points`.

## Subsystem modules

`preprocessing`, `segmentation`, `detection`, `classification`,
`measurement`, `quality`, `statistics`, `geometry`, `annotation`,
`reporting`, `persistence` (`JsonStore`, `SqliteStore`), `batch`
(`BatchProcessor`, `JobQueue`) — each function is documented by its
docstring and covered by the test suite in `tests/`.

## Errors

All errors derive from `InspectionError`: `ValidationError`,
`ImageFormatError`, `CalibrationError`, `PipelineError`,
`PersistenceError`, `NotFoundError`.
