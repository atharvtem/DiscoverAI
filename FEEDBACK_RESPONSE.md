# Monday launcher feedback

**Windows automation passed on the [tested revision](https://github.com/atharvtem/DiscoverAI/archive/0f2a09cd739d10a51a8b47f2dfb36b407720fa1d.zip). The requested README-only Windows walkthrough through opened drafts is still incomplete.** We had access to a Windows test runner but no interactive Windows desktop.

## What changed and how we checked it

| Feedback | Action and result | Revision and evidence |
| --- | --- | --- |
| The launchers were missing from the received copy. | Both original GitHub downloads contained `run.bat`, `run.command`, `run.sh` and the exports folder. We could not identify which copy reached the reviewer. We added a check for these files in the downloaded ZIP. | [Original launchers](https://github.com/atharvtem/DiscoverAI/commit/92d455a) · [F1 checks](https://github.com/atharvtem/DiscoverAI/commit/681ab9162c467b397e9b6212e16f5e26ab2778a0) |
| A Windows first run could fail. | We clarified extraction, how to identify the batch file with hidden extensions and which Python installer to choose. The Windows runner executed the batch file without arguments from a folder with spaces. It checked the empty-folder error and selected the newer of two CSVs. | [F1 Windows output](evidence/windows-f1.txt) · [F2A instructions and tests](https://github.com/atharvtem/DiscoverAI/commit/0f2a09cd739d10a51a8b47f2dfb36b407720fa1d) |
| A user should reach opened drafts using only the README. | We added steps for blank recipients, downloaded files and read-only messages. With both default and edited fictional addresses, the expanded test checked all three draft links, recipients, subjects, unsent headers and matching manager tables. | [Monday steps](README.md#every-monday) · [F2A Windows output](evidence/windows-f2a.txt) · [Job record](evidence/windows-f2a.json) |

## What the evidence covers

The [F1 Windows job](https://github.com/atharvtem/DiscoverAI/actions/runs/49447366987/job/152211899633) passed one download case. The [F2A Windows job](https://github.com/atharvtem/DiscoverAI/actions/runs/49449255903/job/152218307704) passed both expanded cases. Each read 47 rows. The ZIP tested at `0f2a09c` had SHA-256 `b2aab6158c29ebcdbf9190a3930f5a8ab28cbf7f47908cd64043190ab0e4c729`. The [full Mac suite](evidence/pytest.txt) passed all 153 tests.

Python extracted the ZIP, Windows ran the launcher through `cmd.exe`, and a stand-in recorded the summary URL. First-time installation, Explorer double-click, browser display on Windows, opening and editing drafts in Outlook, sending, and copying the fallback table into an email remain unverified. The ten-minute setup goal still needs a timed user walkthrough.

## Original downloads checked on December 14, 2026

All 66 files in each ZIP matched commit `683666072169ff28eac7de467305de4df46a4e92`. The main branch has since moved.

| Download | Extracted folder | SHA-256 at capture |
| --- | --- | --- |
| [v1](https://github.com/atharvtem/DiscoverAI/archive/refs/tags/v1.zip) | DiscoverAI-1 | `76c8cd60b1493b77f7e5d88b4ea7356db98196126f739326b7e9fe35aa21f8d1` |
| Historical main ZIP | DiscoverAI-main | `a386cfeac1a05d5491c07e0eedce92a240766201e7513e739f9c28de723dbe08` |

The [evidence index](evidence/README.md) explains the captures and the [final audit](docs/final_audit.md) records remaining gaps. Atharv will provide the raw feedback-round agent logs, including parallel reviews, with the submission.
