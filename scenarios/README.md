# Codex + Mixar QA replay

`openai_plugin_e2e.py` uses the installed Codex plugin for actual model-driven
scene creation, image rendering and Godot GLB export. Mixar's QA harness
independently checks scene data, captures the app, toggles MCP through native
UI, proves a disabled connection cannot write, and checks recovery and cleanup.
It spends no Mixar credits. Codex model usage is separate.

Use Python 3.12+ and Codex CLI 0.164.0 or newer. Start a separate Dev Mixar with
`mixar-qa-harness/run_qa_app_parallel.sh`, a unique port and a private discovery
directory. Follow the harness's `SHIP_LOOP.md` and `UX_CHECKLIST.md`. The harness
sets an isolated profile and an in-memory credential store. Keep its launch
session alive until the replay finishes. Do not point this at your normal app.

Example, from the Mixar client checkout (macOS):

```sh
mkdir -p /private/tmp/mixar-openai-replay
cp -c -R build/Dev/bin/Mixar.app /private/tmp/mixar-openai-replay/Mixar.app
BUILD=/private/tmp/mixar-openai-replay/Mixar.app \
  MIXAR_QA_PORT=4961 \
  MIXAR_MCP_DISCOVERY_DIR=/private/tmp/mixar-openai-replay/mcp \
  ../mixar-qa-harness/run_qa_app_parallel.sh start
python3 ../mixar-qa-harness/driver/qa_client.py --port 4961 agent-access mcp
```

Use Mixar 4.3.6 or newer (the first release with the tool-annotation and
response-minimization fixes). If testing a Python overlay in a snapshot, record exactly
which files were copied; do not call it an unmodified release-app test.

From this plugin checkout, build the archive and install a temporary copy:

```sh
python scripts/build.py
python scripts/install_qa_plugin.py \
  --archive dist/mixar-openai-0.1.3-macos.zip \
  --out /private/tmp/mixar-openai-replay/marketplace \
  --name mixar-harness-replay \
  --launcher /private/tmp/mixar-openai-replay/connector/mixar-mcp \
  --discovery /private/tmp/mixar-openai-replay/mcp
python scenarios/openai_plugin_e2e.py \
  --harness ../mixar-qa-harness --port 4961 \
  --plugin-id mixar@mixar-harness-replay \
  --out /private/tmp/mixar-openai-replay/evidence
```

The installer refuses an existing output directory or marketplace. It extracts
the release ZIP and adds only two environment values to the **test copy** of
`.mcp.json`, routing the launcher and discovery to QA. Codex filters inherited
environment variables, so setting them on the parent process alone is not
sufficient. The source archive and installed production Mixar stay unchanged.
`qa-install.json` records the archive digest and exact routing overrides.

The replay disables other configured MCP connections/plugins only in its own
Codex process. It checks the runtime's plugin ownership and exact Mixar instance
before edits. After MCP is re-enabled it waits, bounded, for scene-tab tools to
leave `not_ready` (the app's UI controller re-registers after `mixar_status`
answers). A temporary in-memory library preference routes exports inside
the QA profile, and is restored afterward without saving preferences. The test
closes only its uniquely named scene and asserts that original tab IDs and
object state are preserved. A GLB copy remains with the evidence.

Read `verdict.json`, the returned preview images, `model-created.png` and
`restored.png`. The script deliberately leaves `visual_review: pending`:
assertions cannot replace actually viewing the images. Keep raw host events,
account responses and machine paths private; publish only reviewed evidence.

Remove the test installation and stop only the QA instance you started:

```sh
codex plugin remove mixar@mixar-harness-replay
codex plugin marketplace remove mixar-harness-replay
MIXAR_QA_PORT=4961 ../mixar-qa-harness/run_qa_app_parallel.sh stop
```

This tests the Codex runtime and real Mixar app, including a model conversation.
It does not certify ChatGPT desktop's installation UI, automatic onboarding,
Windows, clean-machine setup, or OpenAI directory approval.
