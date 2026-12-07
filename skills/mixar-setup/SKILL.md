---
name: mixar-setup
description: Set up or troubleshoot this plugin's local connection to the Mixar desktop app, including a missing launcher, disabled MCP, sign-in or a restarted app.
---

# Connect Mixar

Use this workflow for plugin setup or a connection problem. Do not create or
edit scene content as a setup test.

1. Explain that Mixar with the per-operation generation connector and the ChatGPT/Codex desktop client must run
   on the same computer, in a local thread. The plugin does not install Mixar.
2. Discover this plugin's `mixar_status` tool and call it. If it is absent, try
   `mixar_ui_context`. If neither exists, troubleshoot the launcher using
   [setup and recovery](references/setup.md).
3. Interpret the result: the user signs in inside Mixar and enables the profile
   menu's **Connect MCP** option when needed. Never request passwords, tokens,
   API keys or MFA codes in chat, and never read credential files.
4. Recheck after setup. Report the actual desktop/scene connection, or the
   specific unresolved step. Optional interface control is separate from MCP
   and is not needed for ordinary scene tools.
5. Once ready, offer examples such as inspecting the current scene or creating
   a model in a new tab. Wait for the user's task before changing the scene.

Installation and a cached tool list are not proof that Mixar is signed in or
ready. Preserve an existing conversation's task while resolving its connection.
