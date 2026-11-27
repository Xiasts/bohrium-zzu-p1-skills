# Parsed Document: paper_two_col.pdf
- Backend: `fitz` | Total pages: 3

[p.1 | col0 | p1_b000 | body_paragraph]
Preprint: Submitted to ZZU Arena Track 2026

# Layout-Aware Reading Order Reconstruction for Scientific Papers  
`[p.1 | col0 | p1_b001 | title]`

[p.1 | col0 | p1_b002 | authors_affiliations]
Alice Zhang1, Bob Li2 — 1School of Computer Science, ZZU; 2AI Lab

[p.1 | col0 | p1_b003 | abstract]
Abstract: Scientific PDFs frequently place multi-column text alongside full-width banners and running headers. Naive text dumpers interleave left and right columns, breaking semantic coherence.

## 1. Introduction  
`[p.1 | col1 | p1_b004 | section_heading]`

[p.1 | col1 | p1_b005 | body_paragraph] _(continues -> p1_b006)_
Modern literature pipelines require accurate extraction of multi-column prose without interleaving lines across column gutters. In particular, left-column sentences often wrap directly into the top of the right column on the

[p.1 | col2 | p1_b006 | body_paragraph]
same page before continuing across pages.

## 2. Mathematical Formulation  
`[p.1 | col2 | p1_b007 | section_heading]`

## 2.1 Loss Decomposition  
`[p.1 | col2 | p1_b008 | section_heading]`

[p.1 | col2 | p1_b009 | body_paragraph]
We define the reading-order loss over blocks:

[p.1 | col2 | p1_b010 | equation]
L_order = alpha * D_col + beta * D_gap (1)

[p.1 | col2 | p1_b011 | body_paragraph] _(continues -> p2_b000)_
Here alpha = 0.75 and beta = 0.25 balance column fidelity against cross-page flow (2024). Furthermore, cross-page paragraphs begin here and

[p.1 | col0 | p1_b012 | footnote]
* Corresponding author: alice.zhang@zzu.edu.cn

[p.2 | col1 | p2_b000 | body_paragraph]
continue seamlessly onto the top of page two.

## 3. Experimental Protocol  
`[p.2 | col1 | p2_b001 | section_heading]`

[p.2 | col1 | p2_b002 | body_paragraph]
Figure 1 illustrates our layout benchmark.

[p.2 | col2 | p2_b003 | body_paragraph]
Right top block verifies zero column mixing above the spanning figure boundary.

[p.2 | col0 | p2_b004 | figure_caption]
Figure 1: Spanning workflow diagram comparing raw column interleaving versus XY-cut ordering across pages.

## 4. Conclusion  
`[p.2 | col1 | p2_b005 | section_heading]`

[p.2 | col1 | p2_b006 | body_paragraph]
XY-cut preserves exact column boundaries and isolates spanning figures from prose.

## References  
`[p.2 | col2 | p2_b007 | section_heading]`

[p.2 | col2 | p2_b008 | reference_entry]
[1] Smith et al. Layout Analysis. 2024.

[p.2 | col2 | p2_b009 | reference_entry]
[2] Wang et al. Academic PDF Benchmark. 2025.

## Appendix A: Additional Notes  
`[p.3 | col0 | p3_b000 | section_heading]`

[p.3 | col0 | p3_b001 | body_paragraph]
No external pre-extracted layer is provided at evaluation time.
