# Local Evaluation Report · Challenge 07 (`product-arena-03-429cc14d`) · v4.0.0

> Note: All checks below were executed locally against synthetic/simulated evaluation fixtures (`local_eval/run_benchmark.py` and `.cache/plan_c_stress_test.py`). Official platform 3-case Harbor scores come only from asynchronous platform evaluation.

## Verification Scope & Observed Results

1. **Baseline vs Skill Workflow (`bib_sim_01`)**:
   - Simulated baseline failed `audit_result` (`error_count >= 2`: dangling `[9]`, out-of-order `[3]` before `[1]`, unmerged arXiv/journal duplicate).
   - With Skill (`bib_manager.py`): merged `smith2024_preprint -> smith2024_pub` by DOI, isolated `smith2024_other` in `non_merge_conflicts`, sequentially renumbered citations `[1]`, `[2, 3]` and references `1..3` in `gbt7714`, `error_count == 0`.
2. **v4.0.0 Extended & Regression Suite**:
   - **Decoy `/input` isolation**: `_read_manuscript_text` picks `manuscript.tex` over `aaa_excerpt.md`, and `load_bibliography` skips non-bib `bbb_notes.json`;
   - **Safe `[N]` preservation & `References` protection**: unnumbered bibliographies do not scramble existing `[N]` citations unless `--remap-numbered` is explicitly passed, and trailing `References`/`参考文献` sections remain untouched during body renumbering;
   - **Run-preserving DOCX patching**: `find`/`replace` keeps `<w:vertAlign w:val="superscript"/>`, `<w:b/>`, and `<w:i/>` intact on modified paragraphs;
   - Formal-first dedup promotion, APA 7th `2024a/2024b` disambiguation, EndNote `.enw`/nested BibTeX/RIS parsing, `[0, 1]` math-interval safety, and non-blocking `audit_delivery.py` under custom `output_contract`.
