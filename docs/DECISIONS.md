# Decisions and open questions

| Date | Topic | Decision and rationale | Open question or follow-up |
| --- | --- | --- | --- |
| 2026-12-11 | Export coverage | The digest can find stuck applications only among the rows supplied. The latest status date describes candidate activity and cannot establish when the export was generated. | After profiling the sample, ask the customer whether the weekly export includes older open applications and whether Discovered provides the export window or generation time. |
| 2026-12-11 | Email drafts | Keep `.eml` as the current approach because the office manager reviews and sends the drafts. Verify Windows compatibility before making that claim. | Can the office manager open, edit, and send a draft with the customer’s Outlook setup? |
| 2026-12-11 | Ambiguous dates and duplicates | Prefer manual review when slash dates give conflicting day and month order or when tied or missing status dates prevent a reliable choice between conflicting duplicate rows. This avoids acting on an uncertain status. | After profiling, confirm which cases require review and what the office manager needs to resolve them. |
| 2026-12-11 | Same-day reruns | Preserve earlier runs and keep file contents deterministic so the office manager can rerun a corrected export without losing drafts. | During the output phase, choose how to name and locate separate runs for the same date. |
| 2026-12-11 | Parallel work | Run independent work in parallel when it helps. Wait for prerequisites when correctness depends on them. | In Phase 10, agree on fixture names and expected cases before parallel work. Run the final tests and timing after the fixtures are generated. |
| 2026-12-11 | Sample filename | The tracked export used a longer filename. Copy its bytes to `data/sample_export.csv` so the documented path works and the tracked original is preserved. | None. |
