# Architecture

## Layers

```
CLI (cli.py) ──────────────┐
                           ▼
API facade (api.py) ── InspectionService
                           │
        ┌──────────────────┼───────────────────┐
        ▼                  ▼                   ▼
   Pipeline           Batch / Jobs        Persistence
   (pipeline.py)      (batch.py)          (persistence.py)
        │
        ▼
 preprocessing → segmentation → detection → classification
        │                                      │
        └──── measurement / calibration ───────┘
                           │
                    quality (score/verdict)
                           │
                    reporting (text/md/html/json/csv)
```

Foundation modules (`errors`, `validation`, `geometry`, `statistics`,
`image`, `models`) have no upward dependencies. Every higher layer only
depends on layers below it, so any subsystem can be unit-tested or replaced
in isolation — for example swapping rule-based `classification.py` for a
learned model that emits the same `Defect` objects.

## Data flow

1. A `GrayImage` enters from synthetic generation, a PGM file, or code.
2. An `InspectionRecipe` (validated data, JSON-serialisable) configures
   thresholding/segmentation, minimum defect size, allowances, severity
   policy, and calibration (`pixels_per_mm`).
3. `InspectionPipeline.run` blurs (optional), segments, finds blobs,
   classifies them into `Defect`s with reasons, computes calibrated
   `Measurement`s, scores quality, and decides pass/review/fail.
4. The `InspectionResult` is returned, optionally persisted (JSON/SQLite),
   and rendered by `reporting.py` in the caller's format.

## Key decisions

- **Standard library only.** Deterministic, install-free, auditable.
  Algorithms are textbook implementations (Otsu, Sobel, connected
  components, integral-image adaptive threshold, 1-D k-means).
- **Auditable classification.** Rules produce `reasons`; no black box.
- **Recipes as data.** A line change is a JSON edit, not a code change,
  and recipes round-trip through validation on load.
- **Failure isolation in batches.** One corrupt frame records a failure
  entry; the rest of the batch still completes and is persisted.
- **Transport-free API.** `InspectionService` mirrors REST resources
  (recipes, inspections, results, reports, health, jobs) without binding
  to a web framework; wrap it in HTTP later without touching the core.

## Extension points

| Want | Do |
|---|---|
| New segmentation | add a branch in `pipeline.segment` + recipe choice |
| Learned classifier | replace `classify_blob`, keep `Defect` output |
| New report format | add a renderer in `reporting.py`, wire into `api.report` |
| New storage | implement the store interface used by `api.py` |
| Colour input | convert with `image.rgb_to_gray` or add a colour model |
