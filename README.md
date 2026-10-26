# Mixar for ChatGPT and Codex

Source repository: [Mixar-AI/openai-mixar](https://github.com/Mixar-AI/openai-mixar).

Create and edit 3D scenes through the [Mixar](https://www.mixar.app) desktop
app's MCP server. This package includes a local launcher, a 3D workflow skill,
an onboarding skill, listing assets and OpenAI review cases. It uses the
portable Agent Plugins layout: root `plugin.json` carries the package identity
and, under `extensions.com.openai`, the listing, onboarding and review metadata;
root `mcp.json` declares the local stdio server. Hosts discover `skills/` and
`mcp.json` from their fixed paths.

## Requirements

- Mixar 4.2.1 or newer on the same computer, signed in with profile menu >
  **Connect MCP** enabled. Open Mixar once so it writes its launcher.
- A ChatGPT/Codex client supporting local plugins and a locally running thread.
  This integration cannot connect a browser-only or remote session to your Mac.
- Internet connectivity for Mixar's backend tools. Generation uses the current
  Mixar account's existing credits.

No separate Mixar API key, Node runtime or Python installation is needed to
**use** the plugin: Mixar supplies its own MCP server and embedded Python.
The package does not install, bundle or update the Mixar desktop application.
The source `mcp.json` targets macOS/POSIX; see platform notes below.

## Test locally

From this checkout, add the included development marketplace:

```sh
codex plugin marketplace add .
codex plugin add mixar@mixar-local
```

Restart the desktop client or start a fresh local conversation, run the plugin's
setup, and try: “Check whether Mixar is connected and summarize my scene without
changing it.” The `mixar` workflow skill covers subsequent scene work.

The repository's `.agents/plugins/marketplace.json` points to `./`, relative to
this checkout. It is a local testing catalog and is excluded from the submission
ZIP. Registering it changes your client configuration; packaging does not.
Avoid enabling this package alongside another manual Mixar MCP connection when
testing, so results come from the intended server.

## What it connects

The MCP server is named `mixar_plugin` so an existing manual `mixar` server
does not override it. `mcp.json` runs `sh ${PLUGIN_ROOT}/bin/mixar-mcp` with
`cwd` `${PLUGIN_ROOT}`; the host substitutes the installed plugin root. The
command is the bare name `sh`, not `/bin/sh`: Codex 0.164.0 silently drops a
portable stdio server whose command is an absolute path.

`mcp.json` → `bin/mixar-mcp` → the app-installed
`~/.mixar/connector/mixar-mcp` → Mixar's bundled MCP server → the local desktop
relay → Mixar's backend and the selected scene tab.

The launcher can start the installed app on a tool call. Listing tools can use
cached metadata and does not prove readiness. Setup checks a live response.
See [connection recovery](skills/mixar-setup/references/setup.md).

## Data, permissions and credits

- Scene tools can execute Python in Mixar and modify the selected scene. Local
  execution is not an OS security sandbox. Interface-control tools additionally
  require the opt-in in Mixar's Connect MCP dialog.
- The adapter runs the current user's app-installed launcher and reads no login
  secrets. Mixar handles account authentication and its loopback bearer token;
  the plugin never asks for credentials in chat or stores them in its package.
- Tool arguments, relevant scene data and results travel through Mixar's backend;
  generation providers receive inputs needed for a requested generation.
- AI generation and layered-material generation use existing account credits.
  The plugin provides no checkout, subscription upgrade or credit purchase.
- The adapter adds no telemetry. Mixar's own collection follows its
  [privacy policy](https://www.mixar.app/legal/privacy-policy) and Share Usage Data
  setting. Support: https://www.mixar.app/contact.

## Build and validate

Python 3.12 or newer is needed only for development tooling:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python scripts/validate.py
.venv/bin/python scripts/test_launcher.py
.venv/bin/python scripts/check_codex.py
.venv/bin/python scripts/build.py
```

The build creates `dist/mixar-openai-0.1.2-macos.zip` and a SHA-256 sidecar.
An explicit allowlist excludes developer scripts, tests, evidence, schemas,
Git metadata and local configuration. No credentials or lifecycle hooks ship.
Each archive has one plugin at its root and preserved Unix file permissions.

With Mixar ready, replay the actual packaged connection:

```sh
.venv/bin/python scripts/live_smoke.py
.venv/bin/python scripts/live_smoke.py --scene
```

The first command is read-only. `--scene` creates, inspects and renders a
disposable scene tab, then removes only that tab. Inspect the saved image as
well as the assertions. Evidence is written under ignored `evidence/` and must
not be published blindly; it can contain local scene information.

`MIXAR_MCP_LAUNCHER` and `MIXAR_MCP_DISCOVERY_DIR` support development builds
when explicitly passed to the MCP process. Codex filters inherited variables;
use the temporary QA installer for an isolated host test. The package
intentionally has no Hermes-specific availability gates, environment values or
timeout extensions; `${PLUGIN_ROOT}` is its only placeholder. The live smoke client uses a 610-second call timeout; the actual
OpenAI host controls its own timeout.

For the actual Codex host plus Mixar QA harness replay, see
[scenarios/README.md](scenarios/README.md). It includes model-driven creation,
export, independent state checks, screenshots and MCP-off write rejection.

## Platforms

The default source package and ZIP use `sh` on macOS. Linux can use the same
POSIX adapter if a compatible local host is available; a Linux desktop install
has not been validated. `scripts/build.py --platform windows` produces a separate
Windows candidate using `cmd.exe` and `bin/mixar-mcp.cmd`; it needs real Windows
ChatGPT/Codex validation. Do not submit the macOS archive as a Windows package
or claim one archive automatically switches launch commands across platforms.

## Submit

Read [SUBMISSION.md](SUBMISSION.md) in the source checkout for the exact portal
path and remaining reviewer materials. Local MCP submissions require an
allowlisted OpenAI organization. The generated ZIP is a submission candidate,
not evidence of directory approval. See [VERIFICATION.md](VERIFICATION.md) for
what has actually been tested.

## License

Adapter, skills and tooling: MIT, adapted from `hermes-mixar` by Adeveda
Enterprises Private Limited. The unchanged Mixar logo is separately licensed
under `licenses/LicenseRef-Mixar-Brand.txt`; the MIT license does not grant brand
rights. Mixar desktop and its dependencies remain separately distributed.
