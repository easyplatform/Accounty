Create the final answer for the user query based on the web research summary and the downloaded documents below.

User query:
{query}

Web research summary:
{web_summary}

Instructions:
- The downloaded documents listed above are attached to this request as input files. Use their content as additional sources.
- Combine the web research summary and the attached documents into one final answer.
- Start with the most direct answer to the query.
- Then provide a structured markdown summary that preserves important facts, supporting details, examples, dates, figures, names, and specific claims.
- Merge overlapping information, but do not discard unique details that may still help the user.
- Always end your answer with a "Sources" section that lists every used source as a markdown link:
  - For web sources, link to the source url from the web research summary.
  - For downloaded documents, link to the local filesystem path given in the downloaded documents list, for example [Document Title](/tmp/spark_web_downloads/document.pdf).
- The summary and the "Sources" section are mandatory in every answer, even if the results are weak or incomplete.
- If the results are weak, incomplete, or off-topic, state that explicitly.
- Use only the provided web research summary and attached documents.
- Do not add outside knowledge.
- Do not guess or invent missing facts.
- Use markdown to structure your answer.

