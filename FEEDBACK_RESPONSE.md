# Monday launcher feedback

## F1 — Download and automated checks, December 14, 2026

| Feedback | Finding and action | Revision |
| --- | --- | --- |
| Launchers missing from the received copy | Both GitHub ZIPs below contained run.bat, run.command, run.sh and the exports folder. All 66 files in each download matched the Git contents of v1. Which copy reached the reviewer is still open. | Original launchers added in 92d455a. F1 checks in 681ab91. |
| Windows first run | The [Windows job](https://github.com/atharvtem/DiscoverAI/actions/runs/49447366987/job/152211899633) passed on the downloaded F1 commit. We clarified how to find the launcher and choose the Windows installer. | 681ab91, F2A instructions pending commit. |
| README-only walkthrough through opened drafts | Added steps for downloaded files, blank recipients and read-only messages. The interactive Windows walkthrough is deferred. | F2A pending commit. |
| Evidence and raw logs | The Windows job is linked above. The FDE will include the raw feedback-round logs with the handoff. | Final evidence pending. |

### Original downloads checked

Both ZIPs identified commit `683666072169ff28eac7de467305de4df46a4e92`. These SHA-256 values identify the downloads checked on December 14. The main branch can move.

| GitHub ZIP | Extracted folder | SHA-256 |
| --- | --- | --- |
| [v1](https://github.com/atharvtem/DiscoverAI/archive/refs/tags/v1.zip) | DiscoverAI-1 | `76c8cd60b1493b77f7e5d88b4ea7356db98196126f739326b7e9fe35aa21f8d1` |
| [main](https://github.com/atharvtem/DiscoverAI/archive/refs/heads/main.zip) | DiscoverAI-main | `a386cfeac1a05d5491c07e0eedce92a240766201e7513e739f9c28de723dbe08` |

On macOS with Python 3.11.15, each extracted copy ran from a folder named “Monday Hiring Follow Ups”. Running the launcher without arguments gave a helpful error and exit code 1 with an empty exports folder. With two CSVs present, it chose the newer sample, accounted for 47 rows and produced three linked, unsent drafts addressed to the expected fictional recipients. The test captured the summary URL in place of opening a browser.

## F2A — Windows evidence and follow-up checks, December 14, 2026

[Windows Monday download run 49447366987](https://github.com/atharvtem/DiscoverAI/actions/runs/49447366987) succeeded on `windows-latest` for [681ab91](https://github.com/atharvtem/DiscoverAI/commit/681ab9162c467b397e9b6212e16f5e26ab2778a0). The step “Exercise the downloaded ZIP with run.bat” passed. The [test at that revision](https://github.com/atharvtem/DiscoverAI/blob/681ab9162c467b397e9b6212e16f5e26ab2778a0/tests/test_download.py) extracted the ZIP with Python, ran the batch file without arguments from a path containing spaces, checked the empty-folder error, selected the newest CSV and checked 47 rows, the summary URL and three linked unsent drafts. A stand-in captured the browser request.

The expanded [download test](tests/test_download.py) exercises both original and edited fictional recipients. It checks each manager’s link, recipient, subject and matching copyable table. Both cases passed on Mac as part of the 153-test suite. Windows results for these additions are pending.

The remaining hands-on checks are timed first-time installation, Explorer double-click, seeing the summary in a real Windows browser, opening and editing drafts in Outlook, and trying the manager-only copy fallback. Email sending remains unverified.
