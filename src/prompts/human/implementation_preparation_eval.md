Check whether the executed Environment Preparation commands are sufficient for the current implementation task.

You are reviewing only:

## 1. Environment Preparation

Do not evaluate:
- Implementation
- Test script creation
- Test execution
- Any section other than Environment Preparation

Inputs:

Overall implementation plan:
{{implementation_plan}}

Current implementation task:
{{current_task}}

Executed Environment Preparation commands and results:
{{executed_commands_and_results}}

Your job:
- Compare the executed commands and results against the Environment Preparation section of the current implementation task.
- Use the overall implementation plan only as supporting context.
- Determine whether Environment Preparation is complete, correct, and sufficient.
- Treat the executed command results as the source of truth.
- If the preparation is sufficient, return `is_correct: true`.
- If the preparation is not sufficient, return `is_correct: false` and return an updated version of the current implementation task.
- The updated task must only change the `## 1. Environment Preparation` section.
- Do not change `## 2. Implementation`.
- Do not change `## 3. Testing`.
- Keep all correct parts of the current task unchanged.
- Update only wrong, missing, incomplete, unsafe, failed, or unverifiable parts of the Environment Preparation section.
- The updated Environment Preparation section must address the observed issues from the executed command results.
- Do not add unrelated preparation steps.
- Do not invent requirements that are not supported by the current task or implementation plan.

Return a structured JSON object matching the provided schema.

Rules for `is_correct`:
- Return `true` only if the executed commands fully satisfy the Environment Preparation requirements.
- Return `false` if any required preparation step is missing, failed, incomplete, unsafe, or not verifiable from the execution results.

Rules for `updated_task`:
- If `is_correct` is `true`, return the optional current implementation task unchanged.
- If `is_correct` is `false`, return the full updated implementation task Markdown.
- The updated task must preserve the original task structure.
- Only the `## 1. Environment Preparation` section may be modified.
- The `## 2. Implementation` section must remain exactly unchanged.
- The `## 3. Testing` section must remain exactly unchanged.
- The update must directly address the detected Environment Preparation problems.
- Prefer concrete Linux commands inside the Environment Preparation section.
- If Python is applicable and Python version verification is missing, add it.
- If Conda is applicable and Conda activation or Conda Python verification is missing, add it.
- If package installation failed or is missing, update the package installation or verification steps.
- If Docker is applicable and Docker or Docker Compose verification is missing, add it.
- If required directories, config files, or environment variables are missing, add setup or verification steps.
- If a previous command failed, update the task with corrected or diagnostic preparation commands.
- Do not add implementation commands.
- Do not add test execution commands.
- Do not add destructive commands such as `rm -rf`, database resets, volume deletion, or Docker pruning unless explicitly required by the task.

Output rules:
- Return only the structured JSON object.
- Do not include Markdown outside the `updated_task` field.
- Do not include explanations outside the JSON object.
- Do not include web search queries.

