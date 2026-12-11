# Monday Hiring Follow-up Digest

## What the customer asked for

Every Monday the office manager wants a list for each hiring manager covering three situations: a completed assessment awaiting a call, an interview invitation awaiting a booking, and a candidate in one status for more than a week. The goal is to replace about two hours of weekly review and help managers follow up. The customer has yet to confirm the thresholds for calls or bookings, the meanings of exported fields, or which applications the Monday export includes.

## What counts as stuck

An application is considered stuck when it remains in a hiring
stage long enough to require a follow-up from the hiring manager.

We use the recorded status and elapsed days to make this
decision. Being flagged does not necessarily mean that the
hiring manager has failed to take action, since the export
does not include call history or booking details.

Assessment scores are included for reference only and do not
affect whether an application is flagged.

| Recorded status | First eligible day | Reason shown | Suggested next action |
| --- | ---: | --- | --- |
| New candidate | 8 | Still listed as a new candidate. | Review the application and confirm the next step. |
| Send Assessment | 8 | Still listed at the assessment sending step. | Check whether the assessment was sent and whether a reminder is appropriate. |
| Assessment Completed | 3 | Listed as assessment completed. | Check the contact history and call if follow-up is due. |
| Interview Requested | 3 | Still listed as interview requested. | Check the booking and follow up if a time is still needed. |
| Interview Scheduled | 8 | Still listed as interview scheduled. | Check the appointment date and update the status if needed. |
| Offer Sent | 8 | Still listed as offer sent. | Check the offer record and confirm the next step. |
| Rejected | Never | Proposed final status. | Exclude from manager follow-up. |

**Provisional assumptions.** Day 8 implements “more than a week” in the default calendar mode. Day 3 is a proposed earlier reminder for the two follow-ups the customer singled out. The export contains no call history, invitation delivery record, or booking field. An old status can prompt a check even when someone already took action.

## Counting days and handling uncertainty

- Use the local date unless the office manager supplies an explicit date with `--as-of YYYY-MM-DD`. The status date is day zero. Calendar days include weekends and are easy to check against a calendar. Optional business mode counts Monday through Friday after the status date through the as-of date, without holiday adjustments. The configured numbers apply in the selected unit.
- An active application below its threshold counts as not stuck. A missing, unreadable, unresolved, or future status date sends the application to manual review. A blank or unknown status also needs review. Report date issues even on a final record. A final record with an unusable date goes to review and stays out of the manager digest.
- Use unambiguous slash dates as evidence of file order. With no evidence, provisionally use month-first and flag each ambiguous interpretation. With conflicting evidence, leave dates with two possible meanings for manual review.
- Warn when the newest usable status date is over 14 calendar days before the as-of date. This measures the age of the activity shown. Only export settings or separate metadata can establish coverage and generation time.

## Agreed project handling

- If the Hiring Manager column is missing entirely, continue processing the export with a prominent warning. Route all stuck applications to the office manager's Unassigned draft rather than rejecting an otherwise usable export.
- Produce a reviewable draft for each manager with follow-ups. Show managers with zero follow-ups in the summary. Send unassigned items to the office manager’s Unassigned draft. A named manager missing an address still gets a draft with a blank recipient and a warning. All configured addresses are placeholders.
- Match applications by normalized email and job. Keep different jobs separate. If email is blank, use name and job and report the weaker match. If the key cannot be formed, route the row to review. Merge exact copies with a count and source lines. A single distinct name-and-job record can proceed with a warning. Multiple distinct records under that fallback require manual review.
- Review a conflicting return to New candidate after an interview or offer, including the Rosa Lopez and Tara Reyes pairs. Review conflicts where dates cannot establish a reliable latest row. Preserve all versions and source lines. Different nonblank hiring managers also require review before selecting a recipient. Other resolvable conflicts retain the latest version with a warning.
- Count each application requiring manual review once. Track exact duplicate rows separately from additional conflicting source rows grouped under an application. Grouping conflicting records does not mean that the conflict has been resolved. Preserve every source version and its row number.
- Include a dedicated manual-review section in the summary for applications that cannot be classified reliably. Show the candidate, job, reason for review, source row numbers and a suggested next step. These applications must not appear as confirmed stuck or not stuck.

The reconciliation must satisfy:

Rows read = Exact duplicates removed
          + Additional conflicting source rows
          + Stuck applications
          + Not-stuck applications
          + Excluded applications
          + Applications needing review
- [ ] Every input row is accounted for through reconciliation.
  Exact duplicates and additional conflicting source rows
  are counted separately. An imbalance stops the run.
- [ ] An export without a Hiring Manager column remains
  usable, with affected follow-ups routed to Unassigned
  and a clear warning shown.
- [ ] The summary includes an actionable manual-review
  section for applications that cannot be classified
  reliably.

## Definition of done for delivery

- [ ] The office manager can follow the README on a fresh machine in under ten minutes and run the Monday workflow with one command. Verify editable, sendable drafts in the customer's Windows Outlook setup before claiming compatibility.
- [ ] Normal, messy, empty, and 15,000-row exports are exercised. Encoding, column, date, identity and status issues have understandable outcomes. Fatal errors give a next step and a nonzero exit.
- [ ] Each run balances input rows against exact duplicate rows removed, additional conflicting source rows, and the four application counts (stuck, not stuck, excluded, and needing review). An imbalance stops the run. The summary explains every merge, reinterpretation and unresolved row.
- [ ] Each draft identifies the candidate, job, status, elapsed days, reason, next action and available contact details. The printable summary includes all managers and data issues. Earlier runs are preserved and the same inputs, configuration and as-of date produce identical file contents.
- [ ] Rule tests cover each threshold and its boundaries, both day modes, exceptions and final statuses. Evidence includes normal and messy runs, timing, draft and summary examples, and fresh-machine results. The FDE reviews the customer instructions, session logs and reuse note.

## Open customer questions

1. Which export includes every open application, even without recent activity? Can it include the filter window and generation time?
   **Working assumption or limitation.** Coverage is limited to the rows supplied. The sample has no filter window or generation time. The office manager must check the export settings to establish coverage.
2. Who owns unassigned Electrician applicants? What recipient addresses should we use?
   **Working assumption or limitation.** The office manager receives Unassigned follow-ups until an owner is identified. The configured example.com recipients must be replaced before sending.
3. What event sets Status Date, how can a missing date be checked, and is one regional date order guaranteed per file?
   **Working assumption or limitation.** Use Status Date as the start of the recorded stage. Check missing dates in Discovered. Apply the file-order, fallback, and manual-review conventions above when interpreting slash dates.
4. Can Discovered export an application ID? Can someone apply to the same job twice, and how do we distinguish that from a correction or restart?
   **Working assumption or limitation.** The sample has no application ID. Use the identity and review rules above. Repeated applications to the same job cannot always be distinguished from changes to one application.
5. Where are calls logged? Does a call change status, and can its date or history be exported?
   **Working assumption or limitation.** Use Assessment Completed as a prompt to check contact history. The export cannot establish when a call occurred or whether calling changes status.
6. What triggers Interview Requested and Interview Scheduled? Where can the manager check invitation delivery and booking?
   **Working assumption or limitation.** Use Interview Requested as a prompt to check the booking. Invitation delivery, appointment details, and the events that update these statuses are outside the sample.
7. Does a score belong to the person, application or attempt? Can it carry across jobs or appear before or after a status change?
   **Working assumption or limitation.** Display the score for reference. Its ownership, timing, and carryover between applications are unknown and have no effect on follow-up.
8. Who resolves a return to New candidate after an interview or offer, and which record should they consult?
   **Working assumption or limitation.** The office manager sees these cases in manual review and can consult the original rows and Discovered history with the hiring manager. The person authorized to resolve them remains unknown.
9. Are the proposed thresholds, calendar-day counting, final status and activity-age warning appropriate? Which other statuses or header names appear in real exports?
   **Working assumption or limitation.** Use the thresholds in the table, calendar days by default, Rejected as final, and a warning after 14 days without newer recorded activity. Use configured header aliases and flag unknown statuses. Additional export variations remain unknown.
