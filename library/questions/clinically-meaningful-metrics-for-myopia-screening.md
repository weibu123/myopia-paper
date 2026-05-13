# Which metrics are clinically meaningful for myopia screening?

## Status

- State: open
- Priority: medium
- Date opened: 2026-05-13
- Last updated: 2026-05-13

## Short Answer

Unknown. AUC alone is likely insufficient. Screening usefulness probably depends on sensitivity at high specificity, calibration, referral accuracy, and performance in high-risk subgroups.

## Why It Matters

Model papers often report generic metrics, but clinical deployment needs thresholds, false-positive/false-negative tradeoffs, and evidence that the model helps referral or monitoring decisions.

## Candidate Metrics

- AUC
- Sensitivity at fixed specificity
- Specificity at fixed sensitivity
- Calibration error
- Decision curve analysis
- Referral accuracy
- Progression prediction error
- Agreement with expert grading
- Subgroup performance

## Current Evidence

- [[papers/2026-05-12-zhou-near-work-wide-field-octa]] reports physiological OCTA changes, not screening performance.
- [[papers/2026-05-12-gupta-medical-image-parsing]] argues that structured outputs may better match clinical reporting than masks or labels.

## Gaps

- No myopia screening metric standard has been summarized in this library.
- No comparison between classification metrics and clinical decision metrics.

## Next Reading Targets

- Clinical myopia screening guidelines.
- AI papers reporting referral thresholds.
- Pediatric myopia progression prediction studies.
- Ophthalmic AI evaluation papers with calibration or decision curve analysis.

## Linked Concepts

- [[concepts/medical-image-parsing]]

