# Monday launcher feedback

## F1 — Download and automated checks, December 14, 2026

| Feedback | Finding and action | Revision |
| --- | --- | --- |
| Launchers missing from the received copy | Both GitHub ZIPs below contained run.bat, run.command, run.sh and the exports folder. All 66 files in each download matched the Git contents of v1. Which copy reached the reviewer is still open. | Original launchers added in 92d455a. F1 checks pending commit. |
| Windows first run | Added a [download test](tests/test_download.py) and a [Windows job](.github/workflows/windows-download.yml) that downloads the triggering commit. Automated Mac checks passed on both ZIPs. Windows execution is pending. | F1 pending commit and push. |
| README-only walkthrough through opened drafts | Timed Windows setup, Explorer double-click, browser display and email-client checks are pending. | F2 planned. |
| Evidence and raw logs | The Windows job will print its URL, commit, ZIP hash and launcher output. The FDE will include the raw feedback-round logs with the handoff. | Final evidence pending. |

### Downloads checked

Both ZIPs identified commit `683666072169ff28eac7de467305de4df46a4e92`. These SHA-256 values identify the downloads checked on December 14. The main branch can move.

| GitHub ZIP | Extracted folder | SHA-256 |
| --- | --- | --- |
| [v1](https://github.com/atharvtem/DiscoverAI/archive/refs/tags/v1.zip) | DiscoverAI-1 | `76c8cd60b1493b77f7e5d88b4ea7356db98196126f739326b7e9fe35aa21f8d1` |
| [main](https://github.com/atharvtem/DiscoverAI/archive/refs/heads/main.zip) | DiscoverAI-main | `a386cfeac1a05d5491c07e0eedce92a240766201e7513e739f9c28de723dbe08` |

On macOS with Python 3.11.15, each extracted copy ran from a folder named “Monday Hiring Follow Ups”. Running the launcher without arguments gave a helpful error and exit code 1 with an empty exports folder. With two CSVs present, it chose the newer sample, accounted for 47 rows and produced three linked, unsent drafts addressed to the expected fictional recipients. The test captured the summary URL in place of opening a browser.
