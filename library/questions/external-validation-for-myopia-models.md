# How strong is external validation for myopia detection models?

## Status

- State: open
- Priority: high
- Date opened: 2026-05-13
- Last updated: 2026-05-13

## Short Answer

Unknown. The current library has no direct myopia AI papers with external validation evidence.

## Why It Matters

Ophthalmic models often degrade across devices, hospitals, age groups, ethnic groups, and acquisition protocols. A clinically useful myopia model needs evidence beyond internal splits.

## Evidence To Track

- External validation across hospitals.
- External validation across imaging devices.
- Temporal validation.
- Pediatric vs adult subgroup performance.
- High-myopia subgroup performance.
- Missing-modality robustness.
- Calibration and decision curve analysis.

## Current Evidence

- [[papers/2026-05-12-caruso-vision-tabular-missingness]] provides a transferable method for robustness under missing modalities, but it is not an ophthalmology or myopia validation study.

## Gaps

- No direct external validation papers for myopia detection in the current library.
- No summary of datasets, devices, or geographic coverage.

## Next Reading Targets

- Multi-center myopia screening papers.
- High-myopia AI papers with independent test sets.
- Ophthalmic foundation model papers reporting cross-device or cross-site validation.

## Linked Concepts

- [[concepts/modality-missingness]]

