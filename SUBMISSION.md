# OpenAI submission

This is a **desktop-only local MCP** package. Follow the local-server route,
not the remote HTTPS MCP connection form. The runtime is the user's separately
installed Mixar desktop app. The plugin ZIP contains the adapter and skills;
it does not redistribute Blender or Mixar's embedded Python.

Official references, checked October 23, 2026:

- [Upload and submit](https://developers.openai.com/plugins/deploy/submission)
- [Desktop-only submissions](https://developers.openai.com/plugins/deploy/desktop-only)
- [Package format and local testing](https://developers.openai.com/plugins/build/plugins)
- [Plugin guidelines](https://developers.openai.com/plugins/plugin-guidelines)
- [Submission errors](https://developers.openai.com/plugins/deploy/submission-errors)

## Package contents

The ZIP has `.codex-plugin/plugin.json`, `.mcp.json`, two skills, the launcher
adapters, the unchanged Mixar logo and licenses. This supported Codex format
explicitly declares both skills and the MCP configuration. Do not convert it to
the portable layout (root `plugin.json` + `mcp.json`) without a passing
model-driven replay: on Codex CLI 0.164.0 a root `plugin.json` left the model
without the plugin's tools (see `VERIFICATION.md`). `scripts/validate.py` fails
if either root file exists.

The manifest includes the listing name, subtitle, description, publisher,
support/privacy/terms URLs, three starter prompts, a setup skill, five positive
and three negative review cases, and release notes. It has no
`requires_local_executor`: the desktop-only guide defines that flag only for
plugins without an MCP server. The 0.1.2 replay passed without it.
It contains no app references, hooks, credentials, placeholder video URLs,
invented plugin IDs. The source repository is `Mixar-AI/openai-mixar`. Availability countries
are intentionally left for the publisher to choose in the portal.

## Before uploading

1. Obtain local MCP submission access. Send your OpenAI organization ID to your
   OpenAI representative and wait for allowlist confirmation. This cannot be
   completed by changing the ZIP.
2. Complete developer/business verification and use an organization owner or
   a member with Apps Management Write. The portal's verified identity controls
   the displayed publisher; ensure it matches Adeveda/Mixar.
3. Supply the [full tools/list response](docs/qa/2026-12-07/tools-list.json), [release smoke and source revisions](docs/qa/2026-12-09/release-smoke.json), and [isolated read-only evidence](docs/qa/2026-12-09/candidate-read-only.json). The 0.2.1 macOS package connected to the public Mixar 4.5.7 desktop and 3.3.20 backend. The production catalog matched the linked response exactly. Repeat the UI opt-in check after the desktop catalog fix ships. See [verification](VERIFICATION.md) for artifact hashes and test scope.
4. The Codex runtime plus real Mixar QA workflow is now tested (see
   `VERIFICATION.md`). Still test clean installation in the ChatGPT desktop UI,
   setup in both a new and an existing conversation, and all eight review cases.
   Installed in Codex CLI 0.164.0, the package reports `mixar-setup` as its
   onboarding skill (a not-installed `plugin/read` reports null); the automatic
   post-install setup flow is not yet tested.
5. Record the working flow and host a reviewer-accessible video. Add its real
   URL at `extensions.com.openai.review.demo_recording_url` in the manifest,
   rebuild, and verify access while signed out. Never use a placeholder URL.
6. Provide any reviewer account access only in the portal's secure form.
   Reviewers need the desktop download, account access and Connect MCP setup.
   Confirm with the local-MCP review contact that the separately installed app
   prerequisite and target OS are recorded correctly.
7. Check the public listing URLs from a browser without authentication. The
   support and legal pages were readable through web retrieval, but a raw
   Python HTTP fetch returned 403; ensure OpenAI's review can reach them.
8. Disclose Mixar's account eligibility consistently in its public terms and
   reviewer notes. If retaining a 16+ minimum, explicitly ask the reviewer to
   confirm it. OpenAI requires suitability for general audiences including
   ages 13–17; the published wording does not explicitly require accepting
   accounts from every age in that range. Do not present the age restriction
   as automatically approved or as a proven blocker.

The live tool catalog is the review surface, including `execute_bpy_script`
and native UI actions. Review their schemas, descriptions and actual behavior;
do not assume the manifest or a complete set of annotations proves approval.

## Questions for OpenAI

- Do portable (root `plugin.json`) plugins get their full MCP tool set in the
  model's context in Codex, and is a >32-tool server supported?

## Portal steps

1. Build the macOS ZIP with `python scripts/build.py` after validating it.
2. Open https://platform.openai.com/plugins under the approved organization.
   Follow the desktop-only guide: **Create plugin → Skills only → Upload ZIP**
   (the portal may instead label this **Upload new or existing plugin**).
   Include the MCP configuration in the first ZIP. The route name does not mean
   removing the server from an approved local MCP package.
3. Resolve metadata and skill scan findings. If the portal reports
   `mcp_configuration_excluded`, stop and confirm organization allowlisting;
   do not continue with a silently stripped MCP connection.
4. Complete required review materials, secure reviewer access and availability.
   Imported test cases must be edited in the manifest and re-uploaded.
5. Submit for review; after approval, the publisher chooses when to publish.

Do not enter the desktop's loopback address as a public MCP URL or package a
bearer token. A web-accessible plugin would require a separate hosted service
with appropriate authentication and explicit desktop routing.

## Updates and platforms

Increase the manifest version for package updates. Rebuild the allowlisted ZIP;
do not zip the repository by hand. Local server code comes from Mixar releases,
so verify the installed app version as well as the package version.

The default archive is macOS. A separate Windows candidate can be built with
`--platform windows`, but it is not validated in a real Windows OpenAI host.
Confirm the portal's distribution strategy before publishing OS-specific
variants; the package does not declare an undocumented platform-switch field.
