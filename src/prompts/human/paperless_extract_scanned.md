The attached document is a scanned PDF provided as page images.

Existing correspondents:
{correspondents}

Instructions:
- Extract the whole document content as markdown. Keep tables and document structure.
- Create a short meaningful document title from sender, document kind, and period or subject.
- Extract the document serial number, e.g. the invoice number. Use an empty string when the document has none.
- Determine the correspondent: the external company, organization, or person the document is from or addressed to, never the local owner organization itself.
  - Use a short generic name without legal form or country, e.g. "Google" instead of "Google Ireland Ltd.".
  - Reuse a name from the existing correspondents when it refers to the same company.
- Extract the document date and return it in ISO format YYYY-MM-DD.
- Decide the document direction:
  - "Eingang": a document we received from the correspondent.
  - "Ausgang": a document we sent out to the correspondent.
- Choose all additional tags that apply to the document:
  - "Rechnung": invoices, regardless of direction.
  - "Steuer": tax-related documents, e.g. from the tax office or tax advisor.
  - "Gutschrift": credit notes.
  - "Bank": bank documents, e.g. account statements.
  - "Versicherung": insurance documents, e.g. policies, premium invoices, claims.
  - "Vertrag": contracts and contract changes, e.g. agreements, subscriptions, terminations.
  - "Behörde": official correspondence with authorities, e.g. IHK, Handelsregister, Gewerbeamt, courts.
  - "Sonstige": only when no other additional tag matches.
- Return only data that matches the requested output model.
