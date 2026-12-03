# Local Evaluation Report · Challenge 07 (`product-arena-03-429cc14d`) · v4.0.0

> Note: All checks below were executed locally against synthetic/simulated evaluation fixtures (`local_eval/run_benchmark.py`). Official platform 3-case Harbor scores come only from asynchronous platform evaluation.

## Verification Scope & Observed Results

1. **v4.0.0 Native-Reading & Reference Library**:
   - `skill/` contains **11 UTF-8 files** (`SKILL.md` v4.0.0 + 8 reference guides including `CITATION_STYLE_RULES.md`, `CLAIM_PLACEMENT_AND_EXCERPTS.md`, `FAILURE_MODES_10.md`, `WORKED_EXAMPLE_FULL.md` + `bib_manager.py` & `docx_citation_patcher.py`), zero `__pycache__`, zero `${SKILL_DIR}`, zero unexpanded `<PLACEHOLDER>` in runnable commands, zero symlinks.
2. **Baseline vs Skill (`bib_sim_01`)**:
   - Simulated baseline passes non-blocking contract audit (`valid: true` with warnings) and fails `--strict` (`error_count == 3`).
   - With Skill (`bib_manager.py`): Formal-First dedup merges `smith2024_preprint -> smith2024_pub`, keeps `smith2024_other` in `non_merge_conflicts`, synchronizes `[1]`, `[2, 3]` and `1..3` in `gbt7714`, `error_count == 0` under `--strict`.
3. **Critical Bug Fixes Verified**:
   - **No multi-file directory crash**: `README.md`/`task.md`/`case.json`/decoys excluded; multi-manuscript directories deterministically select `manuscript.tex` without raising `ValueError`.
   - **No blind `.bib`-order `[N]` guessing**: unmapped `[3], [1], [2]` enters `read_only_diagnostics` preserving body untouched; explicit numbered `## References` matching safely syncs `[1]`, `[2]`, `[3]` and `[1-3]` while protecting the trailing References section.
   - **DOCX + APA + Multi-format + Non-blocking audit**: all extended checks passed.
