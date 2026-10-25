# Verification

Checked October 23, 2026 on macOS, with Codex CLI 0.164.0, the installed Mixar
desktop and its bundled Python 3.13/MCP SDK. No paid generation was run.

## Passed

| Check | Evidence |
| --- | --- |
| Manifest identity, MCP shape, listing limits, paths, SVG dimensions and review cases | `scripts/validate.py`; packaged identity/MCP fields also checked against pinned Agent Plugins 1.0.0 schemas |
| Both skill headers and references | Skill Creator `quick_validate.py`, plus package validator |
| Launcher failure and handoff | Three tests: absent launcher, nonexecutable launcher, arguments/exit code/stdout/stderr with a spaced path |
| Real Codex package parsing | `scripts/check_codex.py`: both skills and the `mixar` MCP server discovered through the compatibility manifest |
| Installed-app connection | `scripts/live_smoke.py`: initialization, 73 tools, live status and scene overview |
| Updated launcher metadata | Same packaged adapter with `MIXAR_MCP_LAUNCHER` pointing to the client source launcher: all 73 visible tools have three explicit required annotations |
| Real scene state and image | `--scene`: new tab, uniquely named green cube, 1 m dimensions, rests-on-ground geometry check, hero preview, close only the created tab, original tab IDs preserved |
| Visual inspection | Saved preview opened and reviewed: green beveled cube clearly visible, resting on the plane without clipping or occlusion |
| Client regression tests | 58 passed across `test_submission_annotations.py`, `test_ui_control_opt_in.py`, `test_scene_tabs.py`, `test_projects.py` |
| Deterministic ZIP and extracted contents | Builder validates source and extracted archive, writes SHA-256, and excludes local evidence and development files |

Local evidence is under ignored `evidence/`. Do not upload it without checking
for user-specific scene or account information. Replay scripts are retained in
`scripts/` and are excluded from the submission ZIP.

## Release dependencies and untested flows

- The installed Mixar launcher omits `openWorldHint` on eight currently visible
  local tools. The companion client change adds explicit values to all local
  tool definitions, with `mixar_ui_act` marked open-world. Tests of the corrected
  metadata ran the **source launcher against the real installed app**; the
  installed application was not rebuilt, replaced or silently patched.
- Codex 0.164.0 recognizes `.codex-plugin/plugin.json` plus `.mcp.json` and both
  skills. Its `plugin/read` result has `onboardingSkill: null` even with the
  currently documented extension. Setup remains a discoverable skill; automatic
  post-install setup must be tested in the target desktop client.
- No persistent plugin installation or marketplace registration was made in the
  user's client. Clean desktop installation, a model-driven conversation,
  fresh/existing-thread onboarding, all eight reviewer prompts and a hosted demo
  recording remain pre-submission work.
- Windows/Linux OpenAI host execution, missing-app setup on a clean computer,
  signed-out lifecycle and multiple installed Mixar instances were not tested.
  The Windows archive is a build option, not a claim of verified support.
- No organization allowlisting, identity verification, portal upload, automated
  review or publication was performed.

## Reproduce the client tests

In the Mixar client checkout, use an environment containing its runtime test
dependencies, including `mcp==2.3.0` and `jsonschema`:

```sh
python -m pytest -q tests/mcp/test_submission_annotations.py \
  tests/mcp/test_ui_control_opt_in.py tests/mcp/test_scene_tabs.py \
  tests/mcp/test_projects.py
```

The checkout's existing virtual environment lacked those two dependencies.
They were installed into a temporary test directory and added only to that
test process's `PYTHONPATH`; the user's environment was not modified.

For public submission, repeat the live smoke against the actual release app
without a development launcher override. `missing_required_annotations` must
be empty, and the saved preview must still be visually checked.
