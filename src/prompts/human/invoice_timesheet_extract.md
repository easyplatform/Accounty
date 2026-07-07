Analyze the extracted timesheet markdown and extract only the data needed for invoice generation.

Timesheet PDF path:
{document_path}

Timesheet markdown extracted from the PDF text layer:
{timesheet_markdown}

Instructions:
- Determine the invoice template key for each billable line using these configured hints:
{template_hints}
- Extract consultant keys or names using these configured hints:
{consultant_hints}
- Use the markdown text as the source of truth. Do not use images or page appearance.
- Sum all billable hours for the same consultant and the same invoice template.
- Return exactly one line per consultant per invoice template.
- Do not return separate daily rows, weekly rows, subtotal rows, or duplicate consultant rows.
- If a consultant appears multiple times for the same invoice template, merge those rows and return the total hours.
- Extract the billing month and billing year when they are visible in the timesheet.
- Do not invent consultants, hours, templates, or billing periods.
- Return only data that matches the requested output model.
