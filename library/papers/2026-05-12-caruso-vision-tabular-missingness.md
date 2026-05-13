# Resilient Vision-Tabular Multimodal Learning under Modality Missingness

## Metadata

- Status: candidate
- Tier: C
- Source: arXiv
- Source page: [[sources/arxiv-2605.12031]]
- arXiv: http://arxiv.org/abs/2605.12031v1
- PubMed:
- DOI:
- Code:
- Project:
- Date added: 2026-05-13
- Tags: multimodal learning, vision-tabular fusion, missing modalities, medical AI
- Data modalities: medical images, structured clinical variables
- Raw artifacts: source page created; PDF/full text not archived yet

## One-Sentence Takeaway

A vision-tabular transformer can be made more robust to missing modalities by using masked self-attention and modality-dropout instead of imputation or model switching.

## Problem

Medical multimodal models often assume all modalities are available, but real clinical settings frequently miss entire modalities or individual structured features.

## Method

The paper proposes a transformer framework with vision, tabular, and fusion encoders. It uses learnable modality tokens, intermediate fusion, masked self-attention to exclude missing inputs from aggregation and gradients, and modality-dropout during training.

## Contributions

- Directly models missing modalities without imputation.
- Uses modality-dropout to train robustness under partial data availability.
- Stress-tests missingness in both training and inference settings.

## Evidence

The abstract reports evaluation on MIMIC-CXR plus MIMIC-IV structured clinical data for multilabel classification of 14 diagnostic findings. The method reportedly outperforms baselines across missingness regimes and degrades more smoothly.

## Limitations

- Not ophthalmology-specific.
- Uses chest X-ray and structured ICU data, so transfer to fundus/OCT/axial-length settings needs validation.
- Full results and baseline details need paper-level review before adopting the architecture.

## Transfer Value for Myopia Detection

High transfer value if the myopia project combines image modalities with age, sex, spherical equivalent, axial length, visual acuity, or clinical metadata, especially when some exams are missing.

## Connections

- Concepts: [[concepts/modality-missingness]], [[concepts/vision-tabular-fusion]]
- Related papers:
- Follow-up questions:
  - Can fundus/OCT/axial-length models use masked modality tokens instead of imputing missing axial length?
  - Does modality-dropout improve external validation in ophthalmic datasets?

## Reading Notes

Worth a methods-focused read. Extract architecture details, missingness simulation protocol, and whether the code is available.
