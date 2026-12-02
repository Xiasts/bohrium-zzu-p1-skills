# Local Evaluation Report · Challenge 07 (`product-arena-03-429cc14d`) · v4.1.0

> Note: All checks below were executed locally against synthetic/simulated evaluation fixtures (`local_eval/run_benchmark.py`). Official platform 3-case Harbor scores come only from asynchronous platform evaluation.

## Verification Scope & Observed Results

1. **Lean Rollback & Packaging**:
   - Removed `inspect_inputs.py`, `audit_delivery.py`, `CITATION_STYLE_RULES.md`, and `EVIDENCE_AND_PLACEMENT_GUIDE.md`; `skill/` now contains **7 UTF-8 files**, zero `__pycache__`, zero `${SKILL_DIR}`, zero symlinks.
2. **Baseline vs Skill (`bib_sim_01`)**:
   - Simulated baseline passes non-blocking contract audit (`valid: true` with warnings) and fails `--strict` (`error_count == 3`).
   - With Skill (`bib_manager.py`): Formal-First dedup merges `smith2024_preprint -> smith2024_pub`, keeps `smith2024_other` in `non_merge_conflicts`, synchronizes `[1]`, `[2, 3]` and `1..3` in `gbt7714`, `error_count == 0` under `--strict`.
3. **Critical Bug Fixes Verified**:
   - **No blind `cands[0]` directory pick**: decoy `aaa_excerpt.md`/`bbb_notes.json`/`task.md`/`case.json` are excluded, and multi-manuscript directories raise `ValueError` instructing explicit `--manuscript` paths.
   - **No blind `.bib`-order `[N]` guessing**: unmapped `[3], [1], [2]` enters `read_only_diagnostics` preserving body untouched even when BibTeX records carry issue `number`; explicit numbered `## References` matching safely syncs `[1]`, `[2]`, `[3]` and `[1-3]` while protecting the trailing References section.
   - **DOCX + APA + Multi-format + Non-blocking audit**: all extended checks passed.
