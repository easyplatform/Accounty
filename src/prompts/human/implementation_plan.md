Create an implementation requirements document and implementation plan in Markdown based on the provided requirements document and test requirements document.

The document should be suitable for software engineers, solution architects, technical leads, DevOps engineers, QA engineers, validation engineers, and product owners.

Requirements document:
{requirements}

Additional Context:
{context}

Already existing test requirements document:
{implementation_plan}

Please include:
- Executive summary
- Implementation objectives
- Scope
- Out of scope
- Inputs reviewed
- Traceability summary
- Technical assumptions
- Architecture overview
- Proposed solution
- Implementation requirements
- Functional implementation requirements
- Non-functional implementation requirements
- Data model and persistence requirements
- API requirements
- Integration requirements
- UI implementation requirements, if applicable
- Security and access control requirements
- Logging, monitoring, and observability requirements
- Error handling requirements
- Configuration requirements
- Migration requirements, if applicable
- Backward compatibility requirements
- Testability requirements
- Validation and verification approach
- Deployment requirements
- Rollout plan
- Rollback plan
- Risks
- Dependencies
- Open questions
- Implementation phases
- Definition of done

Use clear headings, bullet points, and stable implementation requirement IDs.

Use the following ID format:
- IMP-001, IMP-002 for general implementation requirements
- FIMP-001, FIMP-002 for functional implementation requirements
- NIMP-001, NIMP-002 for non-functional implementation requirements
- DATA-001, DATA-002 for data model and persistence requirements
- API-001, API-002 for API requirements
- INT-001, INT-002 for integration requirements
- UI-001, UI-002 for UI implementation requirements
- SEC-001, SEC-002 for security requirements
- OBS-001, OBS-002 for logging, monitoring, and observability requirements
- ERR-001, ERR-002 for error handling requirements
- CFG-001, CFG-002 for configuration requirements
- MIG-001, MIG-002 for migration requirements
- TEST-001, TEST-002 for testability and verification requirements
- DEPLOY-001, DEPLOY-002 for deployment requirements
- RISK-001, RISK-002 for risks
- DEP-001, DEP-002 for dependencies
- OQ-001, OQ-002 for open questions
- PHASE-001, PHASE-002 for implementation phases

For each implementation requirement, include:
- ID
- Title
- Source requirement ID or IDs
- Related test requirement ID or IDs
- Description
- Priority
- Component or layer
- Implementation notes
- Dependencies
- Acceptance criteria
- Verification method

For each implementation phase, include:
- ID
- Name
- Objective
- Tasks
- Deliverables
- Source requirement coverage
- Test requirement coverage
- Dependencies
- Exit criteria
- Estimated complexity

Use precise implementation-oriented language. Prefer phrasing such as:
- “The implementation shall…”
- “The service shall…”
- “The API shall…”
- “The UI shall…”
- “The deployment shall…”
- “The implementation shall support verification of…”

Create a traceability section that maps:
- Original requirement IDs to implementation requirement IDs
- Test requirement IDs to implementation requirement IDs
- Implementation phases to covered requirement IDs

Clearly distinguish between:
- Implementation requirements derived from the requirements document
- Implementation requirements derived from the test requirements document
- Inferred implementation requirements
- Technical assumptions
- Open questions

Do not invent unsupported business behavior. If product behavior, architecture, data ownership, security rules, integrations, testability expectations, or deployment constraints are unclear, document them as open questions instead of assuming them.

The final output must be a complete Markdown implementation requirements document and implementation plan.

Important! Always give the full Testing Requirements back.
