# Monday launcher feedback

**My first Windows walkthrough took about nine minutes from download to an open Outlook draft.** I downloaded and extracted the ZIP, configured the tool, placed the CSV in `exports` and double-clicked `run.bat`. The summary opened in my browser. Clicking Dana Wu’s link opened her file in the browser too. Opening the generated `.eml` with Outlook worked. [Windows walkthrough and seven screenshots](evidence/README.md#windows-walkthrough)

## What changed and how we checked it

| Feedback | Action and result | Revision and evidence |
| --- | --- | --- |
| The launchers were missing from the received copy. | Both original GitHub downloads contained `run.bat`, `run.command`, `run.sh` and the exports folder. We could not identify which copy reached the reviewer. We added a check for these files in the downloaded ZIP. | [Original launchers](https://github.com/atharvtem/DiscoverAI/commit/92d455a) · [F1 checks](https://github.com/atharvtem/DiscoverAI/commit/681ab9162c467b397e9b6212e16f5e26ab2778a0) |
| A Windows first run could fail. | We clarified extraction, how to identify the batch file with hidden extensions and which Python installer to choose. The Windows runner executed the batch file without arguments from a folder with spaces. It checked the empty-folder error and selected the newer of two CSVs. | [F1 Windows output](evidence/windows-f1.txt) · [F2A instructions and tests](https://github.com/atharvtem/DiscoverAI/commit/0f2a09cd739d10a51a8b47f2dfb36b407720fa1d) |
| A user should reach opened drafts using only the README. | I updated the Monday steps to explain the browser behavior and how to open the manager’s file in Outlook from the same run folder. The guide also covers blank recipients and read-only messages. | [Monday steps](README.md#every-monday) · [Browser summary](evidence/windows-manual/first_run.jpeg) · [Outlook draft](evidence/windows-manual/draft_success.jpeg) |

## What the evidence covers

The [F1 Windows job](https://github.com/atharvtem/DiscoverAI/actions/runs/49447366987/job/152211899633) passed one download case. The [F2A Windows job](https://github.com/atharvtem/DiscoverAI/actions/runs/49449255903/job/152218307704) passed both expanded cases. Each read 47 rows. The ZIP tested at `0f2a09c` had SHA-256 `b2aab6158c29ebcdbf9190a3930f5a8ab28cbf7f47908cd64043190ab0e4c729`. The [full Mac suite](evidence/pytest.txt) passed all 153 tests.

In the automated runs, Python extracted the [commit ZIP](https://github.com/atharvtem/DiscoverAI/archive/0f2a09cd739d10a51a8b47f2dfb36b407720fa1d.zip), Windows ran the launcher through `cmd.exe`, and a stand-in recorded the summary URL. The [expanded checks](evidence/windows-f2a.txt) covered all three drafts with default and edited fictional addresses, including each recipient, subject, link, unsent header and matching table.

The separate hands-on run confirms that I could reach an Outlook draft on this machine. The nine minutes are my estimate. A fresh Python installation, an independent customer following only the README, the full copy-and-paste fallback and email sending remain unverified.

## Original downloads checked on December 14, 2026

All 66 files in each ZIP matched commit `683666072169ff28eac7de467305de4df46a4e92`. The main branch has since moved.

| Download | Extracted folder | SHA-256 at capture |
| --- | --- | --- |
| [v1](https://github.com/atharvtem/DiscoverAI/archive/refs/tags/v1.zip) | DiscoverAI-1 | `76c8cd60b1493b77f7e5d88b4ea7356db98196126f739326b7e9fe35aa21f8d1` |
| Historical main ZIP | DiscoverAI-main | `a386cfeac1a05d5491c07e0eedce92a240766201e7513e739f9c28de723dbe08` |

The [evidence index](evidence/README.md) and [final audit](docs/final_audit.md) document the results and limitations. Commit `d5b012b` captured the automated evidence. Commit `49095b4` added the [feedback-round logs](logs/feedback-round/) through that review. This walkthrough update followed that log export.
