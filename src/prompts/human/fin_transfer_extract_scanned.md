Analyze the attached scanned invoice PDF and extract the payment details needed for a SEPA transfer.

Invoice PDF path:
{document_path}

Instructions:
- Read the payment details directly from the attached invoice.
- Extract the recipient/payee name from the invoice issuer or payment instructions.
- Extract the recipient IBAN from the invoice payment instructions.
- Extract the BIC when it is present. Leave it null when it is not present.
- Extract the invoice amount still to be paid as a positive EUR amount.
- Extract a concise transfer purpose, preferably the invoice number or customer/reference number.
- Use currency "EUR".
- Do not invent bank details, amounts, names, or references.
- Extract exactly one transfer. When several payment options are present, use the normal bank transfer details.
- Return only data that matches the requested output model.
