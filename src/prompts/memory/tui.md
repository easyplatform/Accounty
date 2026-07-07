Build a Python UI using NiceGui (https://github.com/zauberzeug/nicegui) framework.

Goal:
Create a minimal but clean chat interface for my project, similar in spirit to OpenCode or Claude Code, where I can:
- chat with my models
- start agents
- later connect agent/MCP logic through a generalized interface

Important constraints:
- `nicegui` is already installed in the `UI` conda environment
- Keep this as a simple starting point
- Do not use CSS for now, unless absolutely required by NiceGui
- Do not create mockups of agents, LLM calls, MCPs, or backend functionality
- Only implement the UI and the abstract/generalized interface for agent/MCP communication
- Do not mock business logic or fake workflows

Functional requirements

1. Main layout
- The UI should look conceptually like OpenCode / Claude Code
- Top: a real menu bar
- Middle: chat output area
- Bottom: user input area with a send button labeled `Chat` on the lower right

1. Menu bar
Create a real menu bar with these entries:
- Chats
  - empty submenu
- Agents
  - empty submenu
- Settings
  - opens a new settings page or modal-style view
  - should contain a mockup generated from `.env`-style settings
  - should have `Back` and `Save` buttons
- Quit
  - submenu with one item: `Exit`
  - `Exit` must close the UI

1. Chat/output area
- The main output area must support Markdown rendering
- It must resize correctly when the terminal window is resized
- Scrolling in the output area must work correctly
- The output area must use the available screen space properly
- Avoid any unused black/empty upper area
- The output must take about two thirds of the vertical space
- The user input area should take about one third of the vertical space

1. User input area
- The input area must support multi-line text entry
- Pressing Enter must insert a new line, not send the message
- Sending must happen only through the `Chat` button at the lower right
- When a special action like “start from here” is triggered, text should be placed into this user input area

1. Right-click interaction on chat entries
- Each chat entry in the output area should support right-click
- On right-click, show a modal dialog or overlay (not a completely separate window)
- The overlay should contain exactly two actions:
  - `start from here`
  - `dummy`
- When `start from here` is clicked, the text of that chat entry should be copied into the user input area
- Prefer an overlay/modal behavior rather than opening a new full window

1. Agent / MCP interface
Create a generalized interface for agent/MCP integration:
- Design an abstract base class that can be reused by other UIs, not only this UI
- The purpose is that an agent or MCP can receive an object/state/interface through which it can communicate back to the UI
- The interface should support sending things such as:
  - normal text messages
  - approval requests
  - requests for additional user input
  - other generic UI-facing events if needed
- Keep this interface abstract and clean
- Do not create a mock implementation of an agent
- Do not implement actual MCP logic
- Do not implement actual LLM calls

Architecture guidance
- Keep the structure simple and easy to extend
- Separate UI code from the abstract UI/agent communication interface
- Favor clarity over completeness
- Build a real usable skeleton, not a visual mockup

What to avoid
- No fake agent logic
- No fake LLM responses
- No placeholder workflows beyond what is necessary for the UI shell itself
- No unnecessary styling work
- No CSS-heavy solution unless unavoidable
- No extra features not requested

Expected result
Deliver a minimal but working NiceGui-based UI skeleton that:
- has a real menu bar
- has a properly resizing markdown-capable output area
- has a multiline input area with a `Chat` button instead of Enter-to-send
- supports scrolling in the output area
- uses the full terminal space correctly
- supports right-click on output chat entries with a modal overlay containing `start from here` and `dummy`
- includes a reusable abstract interface for agent/MCP-to-UI communication

Please produce clean, structured, maintainable code.




Build a modern terminal user interface in Python using the NiceGui framework.

Goal:
Create a clean, extensible, production-style UI application with a professional layout, keyboard-driven navigation, and a polished user experience. The code should be well-structured, readable, and easy to extend.

Core requirements:
- Use Python and the NiceGui library only for the UI layer.
- Organize the project with clear separation of concerns:
  - app entry point
  - screens/views
  - reusable widgets/components
  - state management
  - mock data / service layer
  - styling
- Use idiomatic NiceGui patterns, not hacks.
- Include comments only where they help clarify non-obvious logic.
- Prefer maintainable architecture over clever shortcuts.

UI layout:
- Create a visually appealing multi-panel layout that feels like a modern developer tool.
- Include:
  - top header bar with app title and status
  - left sidebar for navigation
  - main content area
  - optional right details/inspector panel
  - bottom footer with keybindings / hints
- The layout should adapt well to different terminal sizes.
- Use NiceGui CSS for styling.
- Design should feel elegant, minimal, and responsive.

Functional requirements:
- Keyboard-first interaction.
- Support navigation via arrow keys
- Include at least these views/features:
  1. Dashboard / home screen
  2. List view with selectable items
  3. Detail view for the selected item
  4. Command/help modal or screen
  5. Status or notification area
- Add sample/mock data so the app works immediately.
- Include basic actions such as:
  - move between panels
  - select item
  - open details
  - filter or search items
  - refresh/reload mock data
  - quit safely
- Show clear visual focus states for active widgets/panels.
Functional requirements fir Agent / MCP interface:
    Create a generalized interface for agent/MCP integration:
    - Design an abstract base class that can be reused by other UIs, not only this UI
    - The purpose is that an agent or MCP can receive an object/state/interface through which it can communicate back to the UI
    - The interface should support sending things such as:
    - normal text messages
    - approval requests
    - requests for additional user input
    - other generic UI-facing events if needed
    - Keep this interface abstract and clean
    - Do not create a mock implementation of an agent
    - Do not implement actual MCP logic
    - Do not implement actual LLM calls
    Code quality requirements:
    - Use classes and reusable widgets where it makes sense.
    - Keep code modular and split into multiple files if needed.
    - Avoid monolithic single-file implementations unless explicitly necessary.
    - Use type hints.
    - Make it easy to replace the mock data layer with real data later.
    - Handle empty states gracefully.
    - Handle small terminal sizes gracefully.

Styling requirements:
- Use a refined color palette suitable for terminal apps.
- Make selected, focused, warning, and success states visually distinct.
- Keep the interface uncluttered.
- Use spacing, borders, and typography thoughtfully.
- The result should look like a serious open-source project, not a demo toy.

Deliverables:
- Complete runnable code
- Recommended project structure
- requirements.txt or pyproject dependencies
- Brief README with:
  - how to install
  - how to run
  - keyboard shortcuts
  - architecture overview

Implementation expectations:
- Provide the full code.
- Ensure the app runs without placeholders marked “TODO”.
- Use realistic mock content.
- Prefer a complete, working baseline over overly ambitious unfinished features.

Interface 

Acceptance criteria:
- Running the app should immediately open a polished NiceGui UI.
- Navigation should feel smooth and inUItive.
- The layout should be clearly structured and visually balanced.
- The codebase should be easy for another developer to understand and extend.

