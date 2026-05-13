# Which modality combinations are most useful for myopia detection?

## Status

- State: open
- Priority: high
- Date opened: 2026-05-13
- Last updated: 2026-05-13

## Short Answer

Unknown. The current library has one A-tier mechanistic OCTA paper and method references for multimodal fusion, but no direct evidence yet comparing modality combinations for myopia detection.

## Why It Matters

The practical model design depends on whether performance mainly comes from fundus images, OCT/OCTA biomarkers, axial length, refraction, or clinical metadata. The answer affects data collection cost, deployability, and screening workflow.

## Candidate Modalities

- Fundus photography
- OCT
- OCTA
- Axial length
- Spherical equivalent / refraction
- Visual acuity
- Age and demographic variables
- Clinical text or structured exam records

## Current Evidence

- [[papers/2026-05-12-zhou-near-work-wide-field-octa]] suggests OCTA-derived retinal/choroidal vascular responses may be relevant to myopia mechanisms, but it does not compare multimodal detection models.
- [[papers/2026-05-12-caruso-vision-tabular-missingness]] is a C-tier method reference for combining imaging and structured clinical variables under missingness.

## Gaps

- No direct A-tier paper yet comparing fundus-only vs OCT-only vs OCTA-only vs multimodal fusion for myopia detection.
- No evidence yet on whether dynamic OCTA response adds value beyond static imaging and axial length.
- No external validation evidence in this library.

## Next Reading Targets

- Myopia detection or progression prediction studies using fundus + axial length.
- High myopia or pathological myopia classification using fundus + OCT/OCTA.
- Ophthalmic multimodal studies with explicit ablations by modality.

## Linked Concepts

- [[concepts/wide-field-octa]]
- [[concepts/vision-tabular-fusion]]
- [[concepts/modality-missingness]]

