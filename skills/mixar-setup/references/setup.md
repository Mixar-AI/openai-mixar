# Setup and recovery

Install Mixar with the per-operation generation connector from https://www.mixar.app and open it once.
Sign in inside Mixar, then open profile menu > **Connect MCP** > **Turn on**.
The app writes its MCP launcher for the current OS user. Restart the plugin's
MCP connection or start a new local conversation after installation.

The default package runs on macOS (and POSIX systems with a compatible desktop
host). Windows needs the Windows package built by the maintainer. A web-only,
remote or container session cannot reach Mixar on a different computer.

| Reported state | Next action |
| --- | --- |
| No Mixar tools; launcher missing | Open the installed app, sign in and enable Connect MCP. Check the client's MCP startup error; restart the connection. |
| Sign in required | User signs in inside Mixar. |
| MCP is off | User enables Connect MCP in Mixar. |
| Starting/unavailable on first call | The call may have opened Mixar. Allow roughly 30 seconds, then check once; if still unavailable, ask the user to open the app. |
| Previously connected app closed | Ask the user to reopen Mixar; the pinned connection may not reopen it automatically. |
| Reply names a replacement instance | Select that instance with `mixar_ui_context`, list scene tabs and inspect the chosen scene before editing. |
| Several instances | Ask which instance to use; never guess which project to edit. |
| Backend connecting | Allow a short interval and check again. |
| Credits/entitlement failure | Explain the unavailable operation; do not enqueue it again or initiate a purchase. |

Stop retrying after two unsuccessful readiness checks and report the actionable
step. Never use an unrelated scene edit as a connectivity probe.

The launcher lives at `~/.mixar/connector/mixar-mcp` on macOS/Linux or
`%USERPROFILE%\.mixar\connector\mixar-mcp.cmd` on Windows. These are application
files, not credentials. Development sessions may set `MIXAR_MCP_LAUNCHER` to a
different installed launcher and `MIXAR_MCP_DISCOVERY_DIR` to isolated app
discovery. Set these in the launching client's environment; the package does
not expand arbitrary environment placeholders in its manifest.
