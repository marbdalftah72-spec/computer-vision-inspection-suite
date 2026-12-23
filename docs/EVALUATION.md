# Evaluation Protocol — Measured Results, Thresholds, and Limits

This document adds an auditable evaluation layer to the Computer Vision
Inspection Suite. It does not change any existing module or verdict logic;
it defines how results are reported so a reader can reproduce, challenge,
or extend them.

## 1. Report measured results, not adjectives

Every result table must state, in the same place as the number:

| Field | Why it matters |
|---|---|
| Dataset and split | A score without its split cannot be compared |
| Number of test images | Small splits have wide uncertainty |
| Threshold and how it was chosen | The threshold decides pass / review / fail |
| False positives and false negatives | Accuracy alone hides the failure mode |
| Seed / configuration | Reproducibility starts with a fixed configuration |

## 2. Verified reference results from related work

These figures come from the ELE 261 casting-defect work that motivates
this suite. They are reference points for the inspection problem, not
claims about this dependency-free toolkit:

- Casting dataset: **7,348 images**.
- Custom CNN: **76.36%** on its evaluation split.
- MobileNetV2: **715 / 715** correct on that test split.

Read the MobileNetV2 figure exactly as written: perfect on that split,
not a promise of perfect performance on a production line, a new camera,
new lighting, or a different casting process. A result that hides its
split is marketing; a result that names its split is engineering.

## 3. Threshold calibration

1. Choose the threshold on validation / calibration images only.
2. Never tune the threshold on the test split you report.
3. Report the operating point: threshold value, false-positive rate,
   and false-negative rate at that threshold.
4. For inspection, a missed defect and a false alarm have different
   costs. State which error the chosen threshold prefers to avoid, and
   route borderline parts to **review** instead of forcing pass/fail.

## 4. Error inspection

For every evaluation run, keep:

- a confusion summary (pass / review / fail vs. ground truth),
- the worst false negatives with their defect type and size,
- the worst false positives with the likely cause (lighting, texture,
  capture quality),
- per-defect-type counts, so a rare but critical defect is not averaged
  away by common cosmetic ones.

## 5. Limitations

- This suite is grayscale, in-memory, and pure Python. It is built for
  teaching, prototyping, recipe development, and deterministic testing.
- Rule-based classification is auditable by design; it is not a learned
  detector and should not be presented as one.
- Synthetic parts prove the pipeline logic, not real-world accuracy.
  Real accuracy requires real images, a named split, and the protocol
  above.
- Latency, camera integration, and line-speed behaviour are out of scope
  until measured on target hardware; do not quote them unmeasured.

## 6. Next experiments (in order)

1. Run the recipe presets on a small labelled real-image set and publish
   the table from Section 1, including failures.
2. Add a calibration split and report threshold sensitivity
   (false-positive vs. false-negative trade-off).
3. Compare the rule-based classifier against a learned model behind the
   same `Defect` interface, on the identical split.
4. Measure per-image latency on the target machine before any
   deployment claim.

## Author

Ammar Abdel Fattah — AI Engineer
