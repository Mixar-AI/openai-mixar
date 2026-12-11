# Verification

## Plugin 0.2.3 on released Mixar 4.5.10 and backend 3.3.24

Plugin 0.2.3 requires Mixar Desktop 4.5.10. That release and backend 3.3.24 address the three findings from the latest desktop review. The launcher and `.mcp.json` are unchanged from 0.2.2.

The checks ran on December 11 in an isolated Linux QA sandbox. The app was built from the 4.5.10 release, whose connector source is identical to the public [mixar-app v4.5.10](https://github.com/Mixar-AI/mixar-app/tree/v4.5.10) tag (`1819ca2e6355767f57670a9169d2c2a433afe21e`). The backend was a disposable copy of 3.3.24 that forwarded analytics to a local sink. The client identified as `codex-mcp-client`. [Revisions, counts and archive hashes](docs/qa/0.2.3/release-smoke.json)

| Finding | Result on 4.5.10 and 3.3.24 | Evidence |
| --- | --- | --- |
| Read-only tools sent analytics | 59 of the 61 advertised read-only tools were called on the per-operation connection, twice. They produced no `mcp.tool_called` event from the desktop or the backend. Refused calls produced none. With Share Usage Data off, nothing was sent. State-changing tools still sent one event per call. | [Analytics checks](docs/qa/0.2.3/analytics.json) |
| The catalog listed interface tools while interface control was off | With interface control off, `mixar_ui_observe`, `mixar_ui_act` and `mixar_ui_wait` are absent from `tools/list` (112 tools) and from every `mixar_tool_catalog` answer, and a direct call is refused. With it on they are listed (115 tools). | [Requests and responses](docs/qa/0.2.3/review-findings.json) · [tools/list, control off](docs/qa/0.2.3/tools-list-ui-off.json) |
| `read_agent_history` could page a user's chats | The tool is not served over MCP. It is absent from `tools/list` and the catalog, and a direct call is refused as an unknown tool. | [Requests and responses](docs/qa/0.2.3/review-findings.json) |

The [full tools/list response](docs/qa/0.2.3/tools-list.json) was captured with interface control on. It has 115 tools: 21 named generation operations, their 21 parameter tools and the rest of the connected catalog. Image upscale is the operation added since 0.2.2. SHA-256 `48f652b30b5bdbb8fc7833f6b7619728ae59a83726076d8f6be9b59c1259d67d`.

The two read-only tools not called are `search_asset_library` and `search_documentation`, which would have run provider searches on this backend. The database-hash read-only replay from 0.2.2 was not rerun, and no capture was taken through an installed production app. Production reported backend 3.3.24 on December 11. All three platform ZIPs passed archive validation. Native macOS and Windows host runs on 0.2.3 are outstanding.

## Plugin 0.2.2 on released Mixar 4.5.7 and backend 3.3.20

On December 9 the packaged macOS launcher connected to the signed public app and production backend. With native UI control enabled it returned 114 tools, including 20 named generation operations and their 20 parameter tools. The complete response matched the QA capture byte for byte. Both generic names were refused. The live catalog marks `mixar_ui_act` destructive. Two scene listings preserved a missing session ID. [Full production tools/list](docs/qa/2026-12-07/tools-list.json) · [Release SHAs, archive hashes and UI checks](docs/qa/0.2.2/release-smoke.json)

The Mixar QA harness ran the packaged macOS launcher against a disposable project and a backend using the two release tags. All 61 advertised read-only tools returned successfully. Scene and operation-history fingerprints matched around every call, all 69 database tables matched, and the saved file hash matched before and after the replay. With native UI control off the protocol list dropped to 111 tools. Catalog search still suggested an unavailable native tool, and calling it was refused. The packaged skill uses the connected tool list to determine availability. [Per-tool results](docs/qa/0.2.2/read-only.json)

Codex recognized the MCP server and both skills. All three platform ZIPs passed archive validation. This run exercised the macOS host. Clean ChatGPT desktop onboarding, native Windows/Linux host testing on 0.2.2, and directory allowlisting are separate checks.

## Plugin 0.2.1 with public Mixar 4.5.7, December 9, 2026

The macOS ZIP from plugin commit `fa189e22c65241b12319bdfaa813f578528cb7d6` connected through the installed, signature-verified arm64 app to production backend 3.3.20. With native UI control enabled, `mixar_status` reported connected. The [complete 114-tool response](docs/qa/2026-12-07/tools-list.json) matched the published review capture byte for byte (SHA-256 `3ced3f98854a1bb23befcf22943a7123cd31e6a943ac02fd0a2b3542b3c53da6`). It contains 20 operation-specific queue tools and 20 matching parameter tools. [Release smoke and revisions](docs/qa/2026-12-09/release-smoke.json)

The [candidate read-only replay](docs/qa/2026-12-09/candidate-read-only.json) used the same packaged launcher, a disposable Mac QA project and an isolated backend. All 61 advertised reads passed against scene state, saved project, operation history and 69 database tables. This replay used desktop change `6895b60ce` and backend change `75dd68414`. In public 4.5.7, turning native UI control off hides its input tools from `tools/list`, but catalog search can still suggest them. Repeat the opt-in checks when the desktop fix ships.

| 0.2.1 ZIP | SHA-256 |
| --- | --- |
| macOS and Linux | `f8d67a962ea7a101779d975969ee077b9457df3104d0c8a0ef2f5602dac2900c` |
| Windows | `33e3113e55f21e3dc8be55c8bb3cddda1168cf6eb80324c2a8e787b74e2cd8d4` |

Codex recognized the MCP server and both skills. Native Windows/Linux host runs on this version, clean ChatGPT desktop onboarding, the hosted demo and OpenAI allowlisting remain pending.

## 0.2.0 OpenAI desktop review, December 7, 2026

The packaged macOS plugin returned **114 tools** over MCP stdio to a client
identifying as `codex-mcp-client`. Native UI control was enabled. The single
JSON-RPC response below includes every tool, its complete input schema, its
annotations and its metadata. The response has no continuation cursor.

| Reviewer artifact | What it shows |
| --- | --- |
| [Full tools/list response](docs/qa/2026-12-07/tools-list.json) | 20 separate generation submissions, 20 corresponding parameter lookups, and the rest of the connected desktop catalog |
| [Read-only replay](docs/qa/2026-12-07/read-only.json) | Before/after fingerprints for all 61 advertised read-only tools, including 56 served through the backend |
| [Wallet read](docs/qa/2026-12-07/balance-read.json) | PostgreSQL enforced a read-only transaction. A missing wallet returned zero and stayed absent. A funded account returned two credits. |
| [Named submission and retry](docs/qa/2026-12-07/queue-control.json) | Three calls to `queue_image_gen` sharing one request ID left one pending job in Redis and one completed MCP receipt. No provider ran. |

**Tested revisions.** The final package was built from `49566f28f4c03ba9a751b36c1c9b32f212dc5903`.
The desktop connector was `3b563ff7b55377150bd273bf2a6e4eb8ac078196` and the backend was
`6f783e3fac2c6915fcac88c28291b6c3d6975fa8`. All files in the final macOS archive matched the unpacked installation used
in both live replays byte for byte. The final macOS ZIP SHA-256 is
`686e7f1d7368aeaf346e9376205e0fc88710052f0523c7bd4cb4d5110e58ad6d`.
The Windows package SHA-256 is `560877c2f87bfa6909f8a57e33ec823262b04b03912b0505bb7b171def0ac557`.

**Method.** The Mixar QA harness drove a macOS 4.5.5 development app with the
branch's connector and affected Python modules in an isolated app bundle. The
app signed in to a disposable loopback backend with PostgreSQL and Redis. The
test invoked the unpacked macOS ZIP through its own MCP configuration. Process
environment variables selected the fixture's installed launcher and discovery
directory. Codex CLI 0.174.0 also read the package and recognized its MCP server
and two skills.

The harness saved a clean project and inspected live scene tabs, session IDs,
chat state, selected objects, mesh vertices and faces, transforms, material
assignments, rules, the current frame, and the document's dirty flag. An independent
reader compared row counts and hashes of row contents across all 69 tables in
the fixture's public and config schemas before and after each call. Operation
history files were fingerprinted around each call, and the saved project file was
hashed before and after the whole matrix. Every comparison matched. Native UI
observation can create transient handles. Requests also use transport bookkeeping
and diagnostic logs. These are outside the project and account data comparison.

The missing-ID regression was exercised in the live app before its identity
timer could run. Two listings left the new tab's session ID empty. Separate
checks rejected the two former generic tool names, a submission with an
unrelated job selector, and a video submission missing explicit user intent.
The non-dispatching queue control ran separately after all read-only checks.
The six tools that can persist or restore image captures advertise
`readOnlyHint: false`. Native UI input advertises `destructiveHint: true`.

The read matrix includes domain outcomes such as an unrigged mesh, an empty
asset library, and missing prior receipts. Documentation search used a local
test embedding and a seeded document with the actual pgvector retrieval.
The image submission used a local queue fixture with provider dispatch disabled.
The backend suite checked dispatch binding for **all 20** job types. Real provider
delivery, full Windows/Linux Mixar GUI sessions and installation in the ChatGPT desktop
UI remain untested. Native launcher tests and archive validation cover macOS, Windows and Linux.

### Upgrade and rollback

Release the backend first, then the desktop connector. Keep OpenAI plugin 0.1.3
available to users on older desktops. Publish 0.2.0 when its users can install a
desktop that supports `generation_operations_v1`. To roll back, switch affected
users to 0.1.3 before withdrawing either runtime dependency.

| Combination | Result |
| --- | --- |
| OpenAI 0.1.3, previous Mac desktop 4.5.5, upgraded backend | The original catalog listed 73 tools with native UI input off. A generic image parameter lookup and a live scene inspection both succeeded. |
| OpenAI 0.1.3, upgraded desktop and backend | The generic image parameter lookup succeeded. The catalog listed 76 tools with native UI input on. |
| OpenAI 0.2.0, previous 4.5.5 launcher | The launcher rejected the new option before opening a connection. |
| OpenAI 0.2.0, upgraded desktop and backend | All 114 tool definitions matched the original review capture byte for byte. The 61 read-only calls preserved the measured state. Three submissions with the same request ID left one pending local job and one completed receipt. |
| Claude scene plugin, upgraded desktop and backend | The catalog listed 65 tools. Direct and scripted generation attempts in all six tested categories were refused. The approved cube edit and preview succeeded and the account retained both fixture credits. |

The desktop regressions simulate an older backend returning HTTP 404 while
a valid OpenAI catalog is cached. The connector reports that an update is required
and makes no fallback request. Backend tests also verify that scene calls aimed at
an older desktop are refused before creating a receipt or charging credits.

The final focused suites passed 310 backend tests and 476 desktop tests with six
platform-specific skips. Native Windows CI exercised the exact `.mcp.json` command
in the extracted Windows archive from a directory containing spaces and parentheses.
It verified the operation flag, stdout, stderr and exit code. The earlier quoted
Windows command failed this test.

[Mixed-version and Claude results](docs/qa/2026-12-07/rollout.json)

[Replay scenario](scenarios/review_read_only.py) · [OpenAI Plugin Guidelines](https://developers.openai.com/plugins/plugin-guidelines)

## 0.1.3: requires Mixar 4.3.6

Version 0.1.3 changes only the stated minimum Mixar version (4.2.1 → 4.3.6) in
the manifest, README and setup skill, and the release notes. Tools, skills,
layout and launch configuration are unchanged from 0.1.2.

Mixar 4.3.6 (released October 28, 2026) is the first release containing the
explicit `openWorldHint` on every local tool and the response minimization
(billing receipts and request IDs moved out of model-visible results; the
backend half is deployed to production). The installed 4.3.6 release bundle was
inspected and contains both client changes.

On October 28 and again on November 24, 2026 `scripts/validate.py`, `scripts/test_launcher.py`,
`scripts/check_codex.py` and `scripts/build.py` passed. The live annotation audit
and the model-driven replay have not yet been re-run against the 4.3.6 release
app.

## 0.1.2: compatibility layout kept

Version 0.1.2 keeps 0.1.1's `.codex-plugin/plugin.json` + `.mcp.json` and launch
configuration (`/bin/sh bin/mixar-mcp`, `cwd: "./"`, server `mixar_plugin`),
drops `requires_local_executor` and tightens `scripts/validate.py`.

**Why not the portable layout.** A candidate with root `plugin.json` + `mcp.json`
failed the model-driven replay below on Codex CLI 0.164.0 in six runs (the
unmodified ZIP and isolation variants). Codex started `mixar_plugin` and
`mcpServerStatus/list` reported all 73 tools, but the model never received
`mixar_status`, `mixar_guide`, `mixar_scene_new` or `render_viewport` and stopped
with no MCP tool calls. Adding 0.1.1's exact manifests and launch config beside
the root files still failed, while 0.1.1 alone passed on the same Codex and app,
so any root `plugin.json` triggers it. Setting `requires_local_executor` did not
help. Why Codex behaves this way is not known; it is a question for OpenAI in
`SUBMISSION.md`. `scripts/validate.py` now fails if a root `plugin.json` or
`mcp.json` exists.

On October 26, 2026 the 0.1.2 macOS ZIP (without `requires_local_executor`)
passed `scenarios/openai_plugin_e2e.py` on macOS with Codex CLI 0.164.0 and the
same Mixar 4.3.4 Dev QA snapshot as 0.1.1 (below). Runs 4 and 5 used the final
ZIP; runs 1 and 2 used a build differing only in `release_notes` text.

| Check | Run 1 | Run 2 | Run 4 | Run 5 |
| --- | --- | --- | --- | --- |
| Installed plugin, exact QA instance, 73 tools with boolean annotations | Pass | Pass | Pass | Pass |
| Model-driven tab, 1 m green cube on 6 m ground, geometry and render (harness-verified) | Pass (15) | Pass (18) | Pass (21) | Pass (22) |
| Model-driven Godot GLB export, independent GLB parse (one mesh) | Pass (4) | Pass (7) | Pass (6) | Pass (7) |
| MCP off through native UI rejects a script, no scene change; re-enable recovers | Pass | Pass | Pass | Pass |
| Only the test tab closed; original tab IDs and objects preserved | Pass | Pass | Pass | Pass |

Numbers in brackets are the model's MCP tool calls in that turn. Run 3 passed
every model-driven step, then cleanup failed: right after MCP was re-enabled,
`mixar_status` answered but `mixar_scenes` returned `not_ready` ("Mixar UI
controller is starting") because the app's UI controller had not re-registered
yet. This is app-side and unrelated to the package layout. The scenario now waits
(bounded, 20 s) for scene tools to leave `not_ready` and asserts they recover;
runs 4 and 5 include that check.

The returned previews, live-app, MCP-off and restored screenshots of every
passing run were opened and reviewed. Installed, 0.1.2 reports `mixar-setup` as
its onboarding skill. No paid generation occurred.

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

- `${PLUGIN_ROOT}` is not expanded in this Codex compatibility MCP configuration.
  Version 0.1.1 uses `cwd: "./"` with a relative launcher argument.
- A configured manual server named `mixar` overrides a plugin server of the same
  name. Version 0.1.1 uses `mixar_plugin`, allowing its runtime ownership and
  startup result to be verified independently.

Replay instructions and cleanup are in [scenarios/README.md](scenarios/README.md).
Full transcripts, tool results, GLB and machine-specific logs are local under
ignored `evidence/harness-2026-10-25/`; only reviewed screenshots and a sanitized
verdict are checked in.

## Other checks

- Manifest, common schema fields, listing limits, paths, icon, skill references,
  MCP launch shape and launcher file, five positive and three negative review
  cases validate; a root `plugin.json` or `mcp.json` fails validation.
- Launcher tests cover missing/nonexecutable launchers and handoff with spaced
  launcher and plugin-root paths, literal arguments, stdout/stderr and exit
  status.
- Actual Codex `plugin/read` discovers both skills and `mixar_plugin`.
- Deterministic macOS and Windows-candidate archives validate after extraction.
- Earlier client regression run: 58 passed across `test_submission_annotations`,
  `test_ui_control_opt_in`, `test_scene_tabs` and `test_projects`.

## Earlier release checklist (before Mixar 4.5.7)

- Ship the client annotation correction and repeat against the unmodified release
  app. The currently installed app omits `openWorldHint` on eight local tools.
- An installed plugin reports `mixar-setup` as `onboardingSkill` in Codex 0.164.0
  (a not-installed `plugin/read` reports null). Manual setup-skill invocation was
  tested, automatic post-install setup was not. Test ChatGPT desktop installation
  and setup in fresh and existing conversations.
- Ask OpenAI whether portable plugins get their full MCP tool set in Codex and
  whether a >32-tool server is supported before revisiting the portable layout.
- This replay covers readiness, inspection, model creation/render/export and the
  MCP permission boundary. It does not execute all eight exact submission prompts,
  paid generation, clean-machine setup, signed-out lifecycle or Windows/Linux.
- Complete organization allowlisting, identity verification, reviewer access,
  hosted demo recording and OpenAI review. This test does not certify approval.
