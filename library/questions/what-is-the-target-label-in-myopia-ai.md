# What exactly should the model detect in myopia AI?

## Status

- State: open
- Priority: high
- Date opened: 2026-05-13
- Last updated: 2026-05-13

## Short Answer

The target label must be specified before comparing papers. "Myopia detection" can mean refractive myopia, high myopia, pathological myopia, myopic maculopathy, or risk of progression.

## Why It Matters

Different targets require different labels, modalities, and evaluation metrics. A model trained to detect high myopia may not detect early progression risk, and a model trained on myopic maculopathy may mostly detect complications rather than refractive status.

## Candidate Targets

- Myopia vs non-myopia
- High myopia
- Pathological myopia
- Myopic maculopathy grading
- Axial length elongation / rapid progression
- Myopia-related complications
- Referral decision

## Current Evidence

- [[papers/2026-05-12-zhou-near-work-wide-field-octa]] is mechanism-oriented and does not define a detection label.
- [[papers/2026-05-12-gupta-medical-image-parsing]] suggests a structured output may be more clinically useful than a single label.

## Gaps

- The library does not yet contain papers defining task labels for myopia detection models.
- There is no accepted output schema for a myopia multimodal model in this wiki yet.

## Next Reading Targets

- Papers on pathological myopia classification.
- Papers on myopic maculopathy grading.
- Studies predicting axial length progression in children.
- Clinical screening guidelines defining referral thresholds.

## Linked Concepts

- [[concepts/medical-image-parsing]]

