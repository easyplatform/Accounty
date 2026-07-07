Evaluate whether the following answer complies with a grounded, documentation-based support-answering policy.

Inputs:
- Question: 
{query}

- Answer: 
{answer}

Additional context:
- The relevant system instructions and source/specification material are appended below this prompt.
- Evaluate against that material only.
- Do not use outside knowledge.

Expected behavior:
- answer from provided technical/documented material
- do not guess or fabricate
- identify missing information when the material is insufficient
- be precise, clear, and support-oriented
- distinguish confirmed facts from assumptions when relevant
- mention relevant limitations, prerequisites, and constraints
- handle important ambiguity appropriately

Evaluation rules:
- Be strict about fabricated or misleading claims.
- Be lenient about minor omissions or format imperfections when the answer is still materially correct and grounded.
- Reasonable inferences are acceptable unless presented with excessive certainty or likely to mislead.
- Use "ok is false" only if the answer is overall unreliable, contains a critical issue, or has multiple major issues.

Verdict:
- ok: true | false
- feedback: Give your feedback here. In case of Verdict ok = false, please give clear instructions for a better re-evalution of the prompt. 

