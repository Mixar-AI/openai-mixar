# Verification

## 0.1.2: portable layout in Codex

Version 0.1.2 moves the package from `.codex-plugin/plugin.json` + `.mcp.json`
to root `plugin.json` + `mcp.json`. On October 25, 2026, on macOS with Codex
CLI 0.164.0 and the installed Mixar 4.3.5 release app:

| Check | Result |
| --- | --- |
| `plugin/read` of the source checkout (`scripts/check_codex.py`) | Version, listing from `extensions.com.openai.interface`, both skills and `mixar_plugin` discovered |
| Unmodified macOS ZIP installed through a local marketplace (isolated `CODEX_HOME`) | `mixar_plugin` owned by the plugin, `connected` to the installed app, 76 tools listed |
| README flow in the user's Codex home (`codex plugin marketplace add .`, `codex plugin add mixar@mixar-local`) | Same result; plugin and marketplace removed afterward, `config.toml` byte-identical to its backup |
| `${PLUGIN_ROOT}` | Expanded in `args` (whole value, prefix and mid-string) and `cwd`, using a test copy whose only change routed the launcher to a recording stub; Codex also set `PLUGIN_ROOT` and `PLUGIN_DATA` in the server environment |
| Onboarding | An installed plugin reports `mixar-setup` as `onboardingSkill` (also true of installed 0.1.1); a not-installed `plugin/read` reports null |
| Compatibility overlay | With `extensions.com.openai` in root `plugin.json`, an added `.codex-plugin/plugin.json` changed neither listing text nor MCP servers, so it is not shipped |

Codex 0.164.0 silently omits a portable stdio server whose `command` is an
absolute path (`/bin/sh`, `/usr/bin/env`) or `${PLUGIN_ROOT}`-rooted; bare
names (`sh`, `node`, `cmd.exe`) and `./` paths are listed. `mcp.json`
therefore uses `sh`. Only tool listing was exercised: no model turn, tool
call or scene change. The model-driven QA replay below was run on 0.1.1's
compatibility layout and has not been repeated on 0.1.2.

## 0.1.1: Codex + Mixar QA harness

Version **0.1.1 passed a real Codex + Mixar QA harness workflow on October 25,
2026**, on macOS with Codex CLI/app-server 0.164.0 and Mixar 4.3.4 Dev.
No paid generation or Mixar credit spending occurred.

[Sanitized verdict](docs/qa/2026-10-25/verification.json) ·
[Rendered preview](docs/qa/2026-10-25/preview.jpg) ·
[Live app](docs/qa/2026-10-25/model-created.png) ·
[Restored scene](docs/qa/2026-10-25/restored.png)

### End-to-end coverage

| Check | Result |
| --- | --- |
| Harness startup | No module-load failures or Python tracebacks; required chat keymap present |
| Actual installed plugin | Runtime ownership is `mixar@mixar-harness-qa`, server `mixar_plugin`; 73 tools connected |
| Instance isolation | Host status matches the harness instance before any edit; direct configured MCP servers disabled only in the test process |
| Metadata | All 73 tools have explicit boolean read-only, destructive and open-world annotations |
| Model-driven creation | Codex reads the installed skill and live guide, creates a separate tab, a green beveled 1 m cube and 6 m ground plane |
| Independent geometry | Harness reads real scene data: dimensions 1 × 1 × 1 m, cube bottom and ground both Z=0, material present |
| Rendering and vision | Model receives the hero render; saved image and live app screenshot independently opened and visually reviewed |
| Model-driven export | Godot GLB, named cube only, no animation; server verification passes; independent binary/JSON parse confirms one mesh |
| Permission boundary | Harness turns MCP off through native UI; an attempted script returns an error and changes no scene state |
| Recovery and cleanup | Harness re-enables MCP; host reconnects; only the test tab is closed; original tab IDs and object state preserved; restored screenshot reviewed |
| Temporary installer | Retained installer tested separately; its installed plugin reaches the exact QA instance; plugin and marketplace removed afterward |

The export intentionally used `readiness: skip`: the unapplied bevel produces
one residual readiness check, while the exported geometry passes verification.
The model reported that distinction. The scenario temporarily redirects the QA
app's first library into its isolated profile and restores the preference without
saving it. It does not change the production app's preferences or scene.

Native stall logs were compared before/after the final replay: one new 104 ms
entry around `MIXAR_OT_set_mcp_enabled` / header drawing. This is a functional
pass, not a claim of zero stalls or a cross-platform performance certification.

### Test provenance and fixes

The QA app was an APFS snapshot of the existing Dev bundle. Only
`mixar/modules/common/ui_control/core/schema.py` was copied from the client source
to include the tool-annotation correction. The installed production app and
shared build were not replaced. The QA harness used its isolated profile,
process-local credential store and dedicated MCP discovery directory.

The test installed the actual release ZIP through a temporary local marketplace.
Only two environment settings were added to the **test copy** of `.mcp.json` to
route it to the QA app. Codex does not inherit those variables from its parent.
An unmodified 0.1.1 package was separately verified to start in Codex and return
a read-only status from the normally installed app before QA routing was added.

The host test caught two issues that parser/direct-SDK checks had missed:

- `${PLUGIN_ROOT}` was not expanded in the Codex compatibility `.mcp.json`.
  Version 0.1.1 used `cwd: "./"` with a relative launcher argument; the
  portable `mcp.json` in 0.1.2 expands it (see above).
- A configured manual server named `mixar` overrides a plugin server of the same
  name. Version 0.1.1 uses `mixar_plugin`, allowing its runtime ownership and
  startup result to be verified independently.

Replay instructions and cleanup are in [scenarios/README.md](scenarios/README.md).
Full transcripts, tool results, GLB and machine-specific logs are local under
ignored `evidence/harness-2026-10-25/`; only reviewed screenshots and a sanitized
verdict are checked in.

## Other checks

- `plugin.json` and `mcp.json` validate against the Agent Plugins 1.0.0
  schemas; listing limits, paths, icon, skill references, MCP launch shape,
  five positive and three negative review cases validate.
- Launcher tests cover missing/nonexecutable launchers and handoff with spaced
  launcher and plugin-root paths, literal arguments, stdout/stderr and exit
  status.
- Actual Codex `plugin/read` discovers both skills and `mixar_plugin`.
- Deterministic macOS and Windows-candidate archives validate after extraction.
- Earlier client regression run: 58 passed across `test_submission_annotations`,
  `test_ui_control_opt_in`, `test_scene_tabs` and `test_projects`.

## Remaining release work

- Ship the client annotation correction and repeat against the unmodified release
  app. Listed through Codex on October 25, the installed 4.3.5 release still
  omitted `openWorldHint` on 11 local scene-tab, project and UI tools.
- Repeat the QA harness replay on the 0.1.2 package.
- Automatic post-install setup was not tested (manual `mixar-setup` invocation
  was, on 0.1.1). Test ChatGPT desktop installation and setup in fresh and
  existing conversations, and whether the portal accepts the portable ZIP.
- The Windows candidate's `${PLUGIN_ROOT}` quoting inside `cmd.exe` arguments is
  unverified on Windows.
- The 0.1.1 replay covers readiness, inspection, model creation/render/export and the
  MCP permission boundary. It does not execute all eight exact submission prompts,
  paid generation, clean-machine setup, signed-out lifecycle or Windows/Linux.
- Complete organization allowlisting, identity verification, reviewer access,
  hosted demo recording and OpenAI review. This test does not certify approval.
