# LinkedIn Post Draft

AI agents can help automate company processes — but only if the process itself is clearly designed.

One of my main learnings from building an accounting automation setup:

Don’t just connect one central agent to a random “MCP zoo” and expect it to reliably figure out the workflow every time.

That may work for experiments.  
For real business processes, it quickly becomes fragile.

The core processes need to be clearly implemented:

- invoice creation
- document archiving
- transaction matching
- approval handling
- reporting
- backups and auditability

Each process should be handled by a focused subagent or defined workflow — for example with LangGraph — with clear inputs, outputs, and responsibilities.

The agent harness should then manage the work around these processes:

- selecting the right workflow
- loading the right operational knowledge
- asking for human approval
- coordinating follow-up steps
- handling retries
- logging and scheduling
- keeping the human in control where needed

This separation is important.

The business process should not live only inside a prompt.  
It should be implemented as a controlled workflow, while the agent acts as the orchestration layer around it.

For sensitive data, there is another key point: not every invoice, contract, or bank transaction should be sent to an external model provider.

Local or self-hosted LLMs can play an important role when working with accounting data, internal documents, or company-specific processes.

The pattern I believe is much more realistic for business automation:

**Clearly defined core processes + specialized subagents + an agent harness around them + local models where privacy matters.**

That is a stronger foundation than blindly wiring tools together and hoping the agent improvises correctly every time.

---

Links:

- GitHub repository: https://github.com/easyplatform/Accounty
- Main blog post: https://github.com/easyplatform/Accounty/blob/main/blog/accounty.md
