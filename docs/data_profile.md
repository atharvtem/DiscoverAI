# Discovered sample export profile

## Findings

The 47 data rows contain 44 distinct email and job pairs. One extra row is an exact copy. Two other pairs each have a second row with different information. Five email addresses appear under multiple jobs. The counts below include every input row before any merging.

All 10 Electrician rows have a blank hiring manager. Every other row names a manager. Five rows lack a status date, including two of the four Interview Requested rows. Scores appear in all seven statuses, including 5 of 9 Send Assessment rows and 4 of 5 New candidate rows. Two of the 9 Assessment Completed rows have a blank score.

The 42 dated rows span November 10 through November 30, 2026. Of nine slash dates, six require month-first order and none require day-first order. Two are 11/11, which reads the same either way. Reading the single 11/12 as November 12 assumes consistent order within this file. The range describes status activity across three weeks. The columns contain neither application dates nor an export timestamp or filter.

## Reproducible evidence

Run `python scripts/profile_csv.py` from the project root. Line numbers include the header on line 1.

```text
Rows: 47
Candidate Name: 0 blank
Email: 0 blank
Job Title: 0 blank
  Customer Service Rep: 8
  Electrician: 10
  HVAC Technician: 11
  Office Assistant: 12
  Plumber: 6
Hiring Manager: 10 blank
  (blank): 10
  Dana Wu: 20
  Mike Torres: 17
Status: 0 blank
  Assessment Completed: 9
  Interview Requested: 4
  Interview Scheduled: 10
  New candidate: 5
  Offer Sent: 6
  Rejected: 4
  Send Assessment: 9
Status Date: 5 blank
Assessment Score: 11 blank
  (blank): 11
  64: 7
  72: 8
  85: 13
  91: 8
Slash dates with first part >12: 0; second part >12: 6
Slash values: [('11/11/2026', 2), ('11/12/2026', 1), ('11/14/2026', 1), ('11/15/2026', 1), ('11/18/2026', 1), ('11/25/2026', 1), ('11/26/2026', 1), ('11/30/2026', 1)]
Date formats: [('%Y-%m-%d', 20), ('%d %b %Y', 13), ('slash', 9)]
Parsed 42 of 42 present dates: 2026-11-10 through 2026-11-30
Distinct names: 38, emails: 38, email/job pairs: 44
Names with multiple emails: 0
Multiple jobs: eli.kim@example.com: Electrician, Office Assistant
Multiple jobs: ivan.santos@example.com: Office Assistant, Plumber
Multiple jobs: lena.lee@example.com: Electrician, HVAC Technician, Plumber
Multiple jobs: pia.lee@example.com: Customer Service Rep, Electrician
Multiple jobs: rosa.lopez@example.com: HVAC Technician, Plumber
Repeated pair ('hana.lee@example.com', 'HVAC Technician'):
  line 5: identical
  line 47: identical
Repeated pair ('rosa.lopez@example.com', 'Plumber'):
  line 6: [('Status', 'Interview Scheduled'), ('Status Date', '2026-11-17'), ('Assessment Score', '85')]
  line 48: [('Status', 'New candidate'), ('Status Date', '2026-11-28'), ('Assessment Score', '')]
Repeated pair ('tara.reyes@example.com', 'HVAC Technician'):
  line 24: [('Status', 'New candidate'), ('Status Date', '30 Nov 2026')]
  line 25: [('Status', 'Offer Sent'), ('Status Date', '24 Nov 2026')]
Job/manager: Customer Service Rep, Dana Wu: 8
Job/manager: Electrician, (blank): 10
Job/manager: HVAC Technician, Mike Torres: 11
Job/manager: Office Assistant, Dana Wu: 12
Job/manager: Plumber, Mike Torres: 6
Score present: Assessment Completed: 7 of 9
Score present: Interview Requested: 3 of 4
Score present: Interview Scheduled: 8 of 10
Score present: New candidate: 4 of 5
Score present: Offer Sent: 6 of 6
Score present: Rejected: 3 of 4
Score present: Send Assessment: 5 of 9
Blank Status Date by status: [('Interview Requested', 2), ('Interview Scheduled', 1), ('Offer Sent', 1), ('Send Assessment', 1)]
```

## Implications for the design

- Email is a practical starting point for identifying a person. Every sample row supplies one, and each name maps to a single address here. Job title distinguishes the separate applications seen under five addresses. Whether one person can apply twice for the same role remains open.
- Both conflicting pairs have a later date labeled New candidate following an interview or offer. The values alone cannot distinguish a correction, restart, or separate application. Send each pair for manual review with both versions and their source lines. A later date alone cannot resolve either conflict. Rosa’s Plumber score changes from 85 to blank, while Tara’s HVAC score stays at 85. Neither score history resolves which application status is current.
- The manager pattern makes Electrician follow-up a routing concern. The blank field gives no evidence of who should receive those candidates. An empty status date prevents measuring time in status.
- A score supplies context only. Its presence cannot establish progress on this application, and a blank score cannot rule out completion. Using it to advance or exclude someone would contradict the recorded status in this sample.
- Assessment Completed is a proxy for possible follow-up. The seven columns and seven observed statuses contain no call record, contact date, or called status. For a manager, “Check whether someone has called” accurately describes the next action. “Never called” claims more than the export shows.
- Interview Requested has the same limitation. The sample includes an Interview Scheduled status, but no invitation delivery record or appointment field. A request prompts a booking check. Two of the four request rows also lack a date, so their waiting time is unknown.

## Questions for the customer

1. Which date or field does the Monday export filter on? How can the office manager include all open applications, including someone who applied earlier and had no activity last week? Is the export time available separately?
2. Who handles Electrician applicants when the manager field is blank?
3. What does Status Date record, and how should the office manager check a blank date? Do slash dates always follow the same regional setting within one export?
4. Can you provide an application ID? How do you distinguish repeat applications to one role from corrections or a return to New candidate?
5. Where is a completed call recorded, and does making one update the status? Can the export include the contact date or call history?
6. What triggers Interview Requested and Interview Scheduled? Where can the manager verify that an invitation was sent and a time booked?
7. Does the assessment score belong to a person, an application, or an assessment attempt? Can it carry over between jobs or appear before or after a status update?
8. Who should resolve a return to New candidate after an interview or offer, and what record can they use to confirm the current application?
