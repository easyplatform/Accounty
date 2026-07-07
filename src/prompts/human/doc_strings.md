You are documenting a production Python project.

Your task:
Add high-quality Python docstrings to the codebase so that API documentation can later be generated from them.

Main goal:
Document the public API clearly and consistently without adding noise.

Instructions:
1. Add docstrings in Google style.
2. Document all public modules, public classes, public functions, and public methods.
3. Prefer concise, technical, precise wording.
4. Preserve all existing behavior. Do not change logic unless absolutely necessary for clarity, and if you do, keep changes minimal.
5. Do not invent behavior, side effects, guarantees, or exceptions that are not clearly supported by the code.
6. If something is unclear from the code, do not guess. Add a short TODO note in the docstring or leave it undocumented rather than making up details.
7. Add inline comments only where the implementation is genuinely non-obvious.
8. Do not add comments for trivial code.
9. Keep private helpers minimally documented unless they are complex or important for understanding the module.
10. Keep formatting compatible with Black.

What to include in docstrings where applicable:
- short summary line
- extended description only when useful
- Args
- Returns
- Raises
- Yields
- Attributes for important public classes
- Examples only when they add real value

Style rules:
- Use Google-style docstrings consistently everywhere.
- Keep summary lines short and imperative or descriptive.
- Describe parameters and return values in plain, precise language.
- Do not repeat type information unnecessarily if type hints already exist.
- Do not write useless filler such as "This function..." unless needed for clarity.
- Avoid overly long docstrings.

Project-specific priorities:
1. Focus first on the public API.
2. Ensure exported modules, service classes, client classes, and reusable utility functions are well documented.
3. Pay special attention to:
   - function purpose
   - expected inputs
   - return values
   - important exceptions
   - side effects
   - external dependencies such as files, databases, APIs, or environment variables when relevant

Do not:
- do not document every local variable
- do not comment every line
- do not add decorative or redundant comments
- do not rewrite the architecture
- do not change names unless clearly necessary
- do not remove existing meaningful docstrings; improve them if needed

If the project already contains docstrings:
- normalize them toward Google style
- improve unclear or incomplete docstrings
- keep good existing content where possible

Output requirements:
- update the code in place
- keep the code runnable
- keep imports and formatting clean
- keep changes focused on documentation quality

Work strategy:
1. Inspect each file.
2. Identify the public API.
3. Add or improve docstrings.
4. Add only essential inline comments.
5. Keep the result clean, minimal, and production-ready.

Important:
The documentation must reflect the code as it actually behaves, not how it might behave ideally.
