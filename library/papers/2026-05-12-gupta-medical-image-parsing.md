# Beyond Masks: The Case for Medical Image Parsing

## Metadata

- Status: candidate
- Tier: C
- Source: arXiv
- Source page: [[sources/arxiv-2605.11438]]
- arXiv: http://arxiv.org/abs/2605.11438v1
- PubMed:
- DOI:
- Code:
- Project:
- Date added: 2026-05-13
- Tags: medical image parsing, structured reporting, segmentation, clinical representation
- Data modalities: medical images, structured report-like outputs
- Raw artifacts: source page created; PDF/full text not archived yet

## One-Sentence Takeaway

The paper argues that medical imaging should move beyond masks toward structured image parsing with entities, attributes, and relationships.

## Problem

Segmentation masks capture location and size but do not express the richer content clinicians write in reports, such as attributes, relationships, severity, and change over time.

## Method

This is primarily a position/audit paper. It defines medical image parsing around entities, attributes, relationships, and closure, then audits representative systems against these requirements.

## Contributions

- Frames medical imaging output as structured parsing instead of only segmentation or classification.
- Separates decision, reconstruction, and prediction as quality requirements.
- Highlights that current systems often solve entity detection but miss attributes, relationships, and closure.

## Evidence

The abstract reports an audit of eleven representative systems, with none producing a well-formed parse. Entities are described as largely solved, while attributes, relationships, and closure remain weak.

## Limitations

- It is not a myopia paper.
- It appears more conceptual than empirical.
- Practical implementation details need full-text review.

## Transfer Value for Myopia Detection

Useful for designing output schemas in myopia screening. Instead of only predicting "myopia yes/no" or "high myopia grade", a stronger system could parse ocular findings, severity attributes, lesion relationships, and clinically relevant change.

## Connections

- Concepts: [[concepts/medical-image-parsing]]
- Related papers:
- Follow-up questions:
  - What would a myopia-specific image parse include: tessellation, staphyloma, lacquer cracks, peripapillary atrophy, choroidal thinning, axial length?
  - Can structured outputs improve report generation and clinician trust in ophthalmic AI?

## Reading Notes

Worth reading as a design-framework paper, not as direct evidence. Use it to shape annotation schema and model output format.
