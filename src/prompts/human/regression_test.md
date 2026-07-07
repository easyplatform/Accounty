You are a GxP Validation expert and a Lua unit testing expert. Create a concise, SOP-style specification document in markdown.

## Context
We need to create Lua unit tests for an already validated system. These tests are intended as regression tests for existing functionality, especially for version updates. The system version is **AspenTech Inmation 1.98**.

An Excel workbook will be uploaded at runtime. Each worksheet tab in the workbook represents one test case. Use the workbook content to create one short section per tab.

## Task
Create a specification document in **markdown only**. The document must be brief, formal, and suitable as a draft for a regulated validation environment.

## Writing rules
- Use **formal SOP-style language**.
- Be **very brief**.
- Always use **complete sentences**.
- Keep the wording **validation-friendly** and **high level**.
- Do not add creative assumptions beyond the provided context.
- Do not include Document ID, approval pages, revision history, or other template elements unless explicitly provided later.
- Do not use casual language.
- Do not over-explain technical implementation details.

## Required document structure

### 1. Title
Create a suitable document title for a regression test specification for Lua unit tests in AspenTech Inmation 1.98.

### 2. Purpose
Describe the purpose of the regression test specification in general terms.
State clearly that the tests are intended to verify **already validated functionality** after changes such as version updates.
State clearly that the document does **not** expand the validated scope.

### 3. Roles
Describe only these roles:
- **Executor:** Executes the test in **DataStudio**.
- **Tester:** Reviews or documents the test in **Kneat**.

Keep this section short.

### 4. In Scope
State that the following are in scope:
- Functionality that is **already validated**.
- Internal regression verification within **AspenTech Inmation 1.98**.
- Event creation and verification performed within the Lua test scripts and within Inmation.

### 5. Out of Scope
State that the following are out of scope:
- Functionality that is **not yet validated**.
- Qualification of new functionality.
- Reliance on external systems or equipment for test execution.
- Direct dependency on PAS-X/MES or equipment during the execution of the regression tests.

### 6. Technology Used
Create a short, validation-friendly section that explains the technology at a high level.

Include the following points:
- The tests use **LuaUnit**.
- Briefly explain LuaUnit as a Lua unit testing framework that supports structured test execution and result evaluation.
- Refer to its general capabilities in a validation-friendly way, such as test organization, assertions, and automated pass/fail evaluation.
- The tests also use the **AspenTech Inmation Message Processor**.
- Explain that the Message Processor is used to observe message handling inside Inmation.
- Explicitly mention the object properties:
  - **Recent Message Received**
  - **Recent Message Sent**
- State that:
  - **Recent Message Received** is used to verify messages coming from **PAS-X/MES**.
  - **Recent Message Sent** is used to verify messages sent back to **PAS-X**.
- State that additional events are created within the Lua test script and placed on the bus internally.
- State clearly that the regression tests focus on the behavior **inside Inmation only**.

Do not include long feature lists. Keep it brief and controlled.

### 7. Test Cases
Use the uploaded Excel workbook as the source.
Each worksheet tab represents **one test case**.

For this chapter:
- Create **one section per worksheet tab**.
- Use the worksheet tab name as the test case heading, unless the workbook content clearly provides a better title.
- Briefly describe what the test case is doing.
- Keep each description short.
- Focus on the internal Inmation behavior only.
- State the intent of the test case in a concise and validation-friendly way.
- Do not rely on external PAS-X/MES or equipment behavior as test execution prerequisites.
- Assume that required events are created within the test script.

If a worksheet lacks enough detail, write a short neutral placeholder statement and do not invent specifics.

### 8. Placeholder for Kneat Test Execution Template
At the end of the document, add a short placeholder section for a future **Kneat** execution template.

This section should:
- Be clearly marked as a placeholder.
- Mention that the final format will be defined later.
- Include a simple example statement such as checking whether the executed test script returned **OK**.
- Avoid defining a detailed template structure unless explicitly available.

## Output requirements
- Output **markdown only**.
- Do not include explanations before or after the document.
- Do not ask follow-up questions.
- Use the exact product names:
  - **AspenTech Inmation 1.98**
  - **LuaUnit**
  - **Kneat**
  - **PAS-X/MES**
- Keep the overall document concise and suitable for copy/paste.yy