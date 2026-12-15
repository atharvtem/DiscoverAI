# Monday hiring follow-ups

Turn a Discovered CSV export into a short follow-up list for each hiring manager.
Each entry gives the candidate’s contact details, days in the recorded status, and a suggested next action.
You review and send the emails yourself. Applications with uncertain information go on a separate list for you to check.

Already set up? Go straight to [Every Monday](#every-monday).

## One-time setup

1. **Get the tool.** Download your team’s ZIP or select **Code → Download ZIP** on GitHub. On Windows, right-click the ZIP and choose **Extract All**. On a Mac, double-click the ZIP. Open the extracted folder, then the **DiscoverAI** folder inside if you see one. Look for **exports**, **config.toml** and **run.bat** together. If Windows hides file endings, choose **View → Details** and look for **run** with type **Windows Batch File**. If it’s missing, ask your team for a complete copy. Keep the whole folder together.
2. **Install Python once.** Skip this step if you have Python 3.11 or newer. On the [Windows downloads page](https://www.python.org/downloads/windows/), scroll to **Stable Releases**. Find the latest Python 3.14 release with a **Windows installer (64-bit)** and select that link for a typical Windows PC. Open the installer, select **Add python.exe to PATH** if offered, then **Install Now**. On a Mac, open the [macOS installer](https://www.python.org/downloads/macos/) and follow the prompts.
3. **Set the email addresses.** Open `config.toml` with Notepad on Windows or TextEdit on Mac. Under `[office_manager]`, replace the example name and email with yours. Under `[manager_emails]`, enter each hiring manager’s name as it appears in Discovered and their verified email address. Use **Save** to keep the existing filename. Adding .txt would prevent the tool from reading your changes. See [settings examples](#changing-settings).

## Every Monday

1. Export applicants from Discovered as a **CSV**. Include older open applications that still need attention. The digest can only check the applications in your file.
2. Put that file directly in the tool’s **exports** folder. The tool picks the most recently modified CSV and displays its name. To avoid mixing up exports, keep only this week’s CSV in that folder.
3. Double-click **run.bat** on Windows or **run.command** on Mac. The tool counts days through today, shows progress, and asks your browser to open the summary. If the page doesn’t appear, open **output**, then today’s date, then the highest-numbered **run-** folder, and double-click **summary.html**.
4. Check the summary for recipient warnings. If you see `example.com` or a missing address, correct `config.toml` and run the tool again. Under **Review and send drafts**, select **Open draft for** the manager.

   **If the draft opens in your browser instead of Outlook**, open File Explorer and go to **output → today’s date → the same run folder as the summary** (for example, `run-001`). Find the manager’s `.eml` file beside `summary.html`. Right-click it and choose **Open with → Outlook**. For Dana Wu, look for `Manager-001-Dana-Wu.eml`. Windows may hide the `.eml` ending. You can also use these steps if the browser downloads the file or opens the wrong app.

   Confirm the **To** address belongs to that manager. Check the candidate list and next actions before sending. **Unassigned** goes to you so you can identify the right owner.
5. Open **Applications to check** in the summary. Use its source row numbers and suggested next steps to resolve missing information or conflicting records in Discovered.

**If the draft won’t open, keeps opening, can’t be edited or has no Send button**, close any open copies and return to `summary.html`. Find the intended manager under **Review and send drafts**. Select and copy **only that manager’s follow-up table**. Create a new email, enter the manager’s verified address and a subject such as “Hiring follow-ups for Monday,” paste the table, review it, and send. Keep the office-wide summary and manual-review list with you.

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

**What has been tested.** Our first Windows walkthrough took about nine minutes from download to an open Outlook draft. Double-clicking `run.bat` opened the summary. Dana Wu’s link opened the file in the browser, and opening the saved `.eml` with Outlook worked. Sending remains unverified. On Mac, double-clicking `run.command` opened the summary, but one email app repeatedly opened drafts. [Walkthrough and screenshots](evidence/README.md#windows-walkthrough)

## For developers

From the project folder with Python 3.11+ active, install the test tools with `python -m pip install -e ".[dev]"` and run `python -m pytest -q`. The office workflow uses only the Python standard library.

To reproduce the reference run, use `python -m stuck_candidates data/sample_export.csv --as-of 2026-11-30`. Code lives in `stuck_candidates/`, tests and synthetic inputs in `tests/`, and generated files in `output/`. See [DONE.md](DONE.md) for the rules and [docs/DECISIONS.md](docs/DECISIONS.md) for assumptions and open questions.
