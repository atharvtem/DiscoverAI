# Monday hiring follow-ups

Turn a Discovered CSV export into a short follow-up list for each hiring manager.
Each entry gives the candidate’s contact details, days in the recorded status, and a suggested next action.
You review and send the emails yourself. Applications with uncertain information go on a separate list for you to check.

Already set up? Go straight to [Every Monday](#every-monday).

## One-time setup

1. **Get the tool.** Download the tool ZIP supplied by your team. If you were given a GitHub project link, open it and select **Code → Download ZIP**. On Windows, right-click the ZIP, choose **Extract All**, and open the extracted folder. On a Mac, double-click the ZIP and open the resulting folder. Find the folder containing **exports**, **config.toml**, and **run.bat** together. Keep those files together in a place you can find on Monday.
2. **Install Python once.** Python is the program that runs the digest. If Python 3.11 or newer is already installed, skip this step. On Windows, choose a stable release’s **Windows installer** for your computer (usually 64-bit). Open the installer, select **Add python.exe to PATH** if offered, then **Install Now**. On a Mac, download the **macOS installer**, open it, and follow the prompts. [Windows downloads](https://www.python.org/downloads/windows/) · [Mac downloads](https://www.python.org/downloads/macos/)
3. **Set the email addresses.** Open `config.toml` with Notepad on Windows or TextEdit on Mac. Under `[office_manager]`, replace the example name and email with yours. Under `[manager_emails]`, enter each hiring manager’s name as it appears in Discovered and their verified email address. Use **Save** to keep the existing filename. Adding .txt would prevent the tool from reading your changes. See [settings examples](#changing-settings).

## Every Monday

1. Export applicants from Discovered as a **CSV**. Include older open applications that still need attention. The digest can only check the applications in your file.
2. Put that file directly in the tool’s **exports** folder. The tool picks the most recently modified CSV and displays its name. To avoid mixing up exports, keep only this week’s CSV in that folder.
3. Double-click **run.bat** on Windows or **run.command** on Mac. If Windows hides file endings, look for **run** with type **Windows Batch File**. The tool counts days through today, shows progress, and asks your browser to open the summary. If the page doesn’t appear, open **output**, then today’s date, then the highest-numbered **run-** folder, and double-click **summary.html**.
4. Under **Review and send drafts**, select **Open draft for** the manager. Check the **To** address, candidate list and next actions, then send from your email app. **Unassigned** goes to you so you can identify the right owner. If you see an `example.com` warning, correct the addresses in the settings and run the tool again before sending.
5. Open **Applications to check** in the summary. Use its source row numbers and suggested next steps to resolve missing information or conflicting records in Discovered.

**If a draft won’t open, keeps opening, or can’t be edited:** close the draft and return to `summary.html`. Find the intended manager under **Review and send drafts**. Select and copy **only that manager’s follow-up table**. Create a new email, enter the manager’s verified address and a subject such as “Hiring follow-ups for Monday,” paste the table, review it, and send. Keep the office-wide summary and manual-review list with you.

## Reading the summary

- **Follow-up due** means the recorded status has reached its reminder day. For example, “Assessment Completed” prompts a check of call history. The export alone cannot establish whether someone already called.
- **Not stuck** means the reminder day hasn’t arrived. **Excluded** covers final statuses such as Rejected. **Applications to check** need a decision before they can be classified reliably.
- **Export checks** explains missing fields, interpreted dates, and duplicates. An identical extra row counts once as a duplicate. Different versions grouped under one application keep their source rows for inspection. One person can have applications for different jobs. A warning about old status dates is a prompt to check the export settings.
- If you correct an export, run the tool again. The new numbered folder holds the revised drafts. Use that folder for sending.

## Changing settings

Open `config.toml` as in setup. Replace the quoted text on existing lines. For example, under `[manager_emails]`, a line looks like `"Dana Wu" = "dana.wu@example.com"`. Put Dana’s verified address inside the second pair of quotes. Add a manager by copying that line and changing both the name and address.

Under `[rules]`, the `assessment_completed` line contains `days = 3`. If your team agrees to first check on day four, change just that part to `days = 4`. The day the status was recorded is day zero. The default counts calendar days. Save and rerun to use the new settings.

## If something goes wrong

| What you see | What to do |
| --- | --- |
| “Install Python 3.11 or newer” | Complete setup step 2 and open the launcher again. |
| “No CSV export found” | Open the **exports** folder beside the launcher. Put the CSV directly inside it. If your file ends in .xlsx, export it again as CSV. |
| “Couldn’t find required columns” | Check the headings listed in the message. Export the Discovered report with Candidate Name, Email, Job Title, Status and Status Date, or the alternate headings your team has configured. |
| “Couldn’t read settings” or “Check the settings file” | Open **config.toml** in the tool folder. Check the named setting, quotes and brackets, and confirm the filename still ends in .toml. |
| “Couldn’t save the drafts” | Check available disk space and move the whole tool folder to a location where you can save files. Run again. |

**What has been tested.** Automated runs on Mac have checked CSV selection, application counts, draft contents and recipients, and the summary file passed to the browser. In a separate fresh-copy check on Mac, the reviewer changed the recipients, copied the sample, and double-clicked run.command in Finder. The summary opened in the browser. Total onboarding time was not measured. Windows installation and double-click operation still need a test on a Windows PC. A Mac email app repeatedly opened drafts during a manual check. Opening, editing and sending a draft in your email app, including Outlook, remains unverified.

## For developers

From the project folder with Python 3.11+ active, install the test tools with `python -m pip install -e ".[dev]"` and run `python -m pytest -q`. The office workflow uses only the Python standard library.

To reproduce the reference run, use `python -m stuck_candidates data/sample_export.csv --as-of 2026-11-30`. Code lives in `stuck_candidates/`, tests and synthetic inputs in `tests/`, and generated files in `output/`. See [DONE.md](DONE.md) for the rules and [docs/DECISIONS.md](docs/DECISIONS.md) for assumptions and open questions.
