# Modality Missingness

## Definition

Modality missingness occurs when one or more expected inputs are absent, such as missing OCT, unavailable axial length, incomplete clinical variables, or absent text reports.

## Why It Matters Here

Myopia datasets are likely to have inconsistent exam availability across hospitals and screening settings. A robust multimodal model should degrade gracefully when some modalities are unavailable.

## Candidate Techniques

- Masked attention over available modalities.
- Modality dropout during training.
- Explicit modality tokens.
- Avoiding naive imputation when entire modalities are missing.

## Linked Papers

- [[papers/2026-05-12-caruso-vision-tabular-missingness]]

