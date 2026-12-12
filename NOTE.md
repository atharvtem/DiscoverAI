# What I’d build next

Before adding more features, I would spend a Monday morning with the office manager to understand how the tool fits into her actual workflow. My first priority would be confirming whether the weekly export includes older applications that still need attention. Even if every row is accounted for correctly, the tool cannot identify candidates who are missing from the export.

I would also validate the proposed follow-up thresholds, status meanings and manager assignments with the customer. If Discovered can provide a unique application ID, contact history or interview booking information, I would use these to improve classification and reduce unnecessary manual review. I would verify the Windows and Outlook workflow and measure the actual time saved compared with the existing two-hour weekly process.

## Reuse across roughly 200 customers

I intentionally kept customer-specific business rules separate from the core implementation. Column names, status mappings, follow-up thresholds, suggested actions and manager email addresses can be changed through a configuration file without modifying the Python code.

To validate this approach, I tested the same tool against a fictional depot customer's export with different column names, statuses and follow-up requirements. The tool processed these differences using a separate configuration file.

For a broader rollout, I would introduce a standardized onboarding process where each customer provides a representative export, confirms their business rules and reviews a generated digest before deployment. Over time, common configurations could become reusable templates.

My goal would be to maintain one reliable core implementation rather than build and maintain a separate solution for every customer.
