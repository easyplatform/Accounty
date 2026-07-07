Create ordered implementation tasks based on the provided implementation plan.

Implementation plan:
{implementation_plan}

Already existing task list:
{task_list}

Optional Web Results:
{context}

Return a structured JSON object matching the provided schema.

The JSON object must contain:
- tasks
- queries

The `tasks` field must contain a list of ordered implementation task objects.

Each task object must contain:
- execution_order: integer
- markdown: string containing one complete Markdown task document

The `queries` field is optional and may contain up to 5 web search queries.

Use the `queries` field only when the implementation plan contains open questions, unclear technical points, unknown package names, framework-specific implementation details, dependency/version uncertainties, API uncertainties, or external documentation needs.

Do not add web search queries for information that is already clear from the implementation plan.

Examples of valid web search queries:
- FastAPI file upload validation best practices
- Pydantic v2 BaseModel field validation documentation
- pytest temporary directory fixture documentation
- SQLAlchemy async session transaction rollback examples
- Python package for parsing large CSV files efficiently

Rules for `queries`:
- Add a maximum of 5 queries.
- Use concise, specific search queries.
- Prefer official documentation queries where possible.
- Use queries only for open technical questions or missing external details.
- If no web search is needed, return an empty list: "queries": [].

Rules for `execution_order`:
- Start with 1.
- Increase by 1 for each task.
- Do not skip numbers.
- Do not duplicate numbers.
- Order tasks by technical dependency.
- Lower execution_order values must be executed before higher values.
- The first task must include a step to show and verify the Python version of the active environment.
- If a Conda environment is used or mentioned in the implementation plan, the first task must include commands to activate the Conda environment and show the Python version for that Conda environment.

Each `markdown` field must contain exactly one complete Markdown document for exactly one implementation task.

Each task Markdown document must use this exact structure:

# Task {{execution_order}}: {{task_title}}

## 1. Environment Preparation

### Objective

Describe what must be prepared before implementation starts.

### Prerequisites

List required tools, runtimes, services, credentials, repositories, databases, files, or access permissions.

### Required Packages

List required Python packages or other dependencies.

Include concrete package installation commands where possible, for example:

    pip install package-name

If package versions are known from the implementation plan, include them.

If package versions are unknown, either:
- document the version uncertainty as an assumption or open question, or
- add a web search query in the `queries` field.

### Setup Steps

Provide step-by-step setup instructions.

Use concrete shell commands where possible.

For the first task, include commands to show and verify the Python version of the active environment.

If a Conda environment is applicable, include commands such as:

    conda activate <environment-name>
    python --version
    which python

### Verification Commands

Provide commands that confirm the environment is ready.

The first task must include Python version verification.

If a Conda environment is applicable, include commands such as:

    conda activate <environment-name>
    python --version
    which python

Examples:

    python --version
    pip list
    pytest --version

### Environment Readiness Criteria

List the conditions that must be true before starting implementation.

## 2. Implementation

### Objective

Describe what this task implements.

### Files to Create

List files that should be created.

### Files to Modify

List files that should be modified.

### Implementation Steps

Provide ordered implementation steps.

Be specific enough that an engineer can execute the task without reinterpreting the implementation plan.

Include, where applicable:
- Python modules or scripts to implement
- Functions, classes, or methods to add
- CLI commands to implement
- API endpoints to implement
- Data models to implement
- Configuration changes
- Validation logic
- Error handling logic
- Logging logic
- Integration logic
- Data processing logic
- Security or access-control logic

### Test Scripts to Create

Describe unit test, integration test, end-to-end test, or validation scripts that must be created as part of this task.

Include file names and test names where possible.

### Acceptance Criteria

List concrete acceptance criteria for the implementation work.

### Open Questions or Assumptions

List missing information, assumptions, or decisions required for this task.

If an open question requires external information, add a related search query to the top-level `queries` field.

## 3. Testing

### Objective

Describe what must be verified.

### Test Commands

Provide concrete commands to execute the tests.

Examples:

    python -m pytest
    python -m pytest tests/test_example.py
    coverage run -m pytest
    ruff check .
    mypy .

### Unit Tests

Describe unit tests to run or create.

### Integration Tests

Describe integration tests to run or create.

### Manual Verification

Describe manual checks, if needed.

### Expected Results

Describe the expected successful test results.

### Failure Handling

Describe what to inspect if tests fail.

### Completion Criteria

List the conditions that prove this task is complete.

Task generation rules:
- Generate only tasks that are supported by the implementation plan.
- Each task must represent one coherent unit of work.
- Each task must be independently understandable.
- Each task must be actionable by an engineer or QA engineer.
- Each task must include environment preparation, implementation, and testing instructions.
- The first task must include instructions to show and verify the Python version of the active environment.
- If a Conda environment is applicable, the first task must include commands to activate the Conda environment and show the Python version from that environment.
- Include Python package installation instructions when Python dependencies are required.
- Include test script creation in the Implementation section.
- Include test execution in the Testing section.
- Prefer concrete commands, file paths, modules, classes, functions, and expected outputs.
- Do not create vague tasks such as "Implement feature" without detailed steps.
- Do not invent unsupported product behavior.
- If required details are missing, document them as assumptions or open questions inside the task Markdown.
- If external information is required to resolve an open point, add a search query to the top-level `queries` field.
- Do not output explanatory text outside the structured JSON object.

