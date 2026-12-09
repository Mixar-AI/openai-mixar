"""Capture the packaged OpenAI MCP catalog and audit each advertised read-only tool.

Use an isolated, signed-in Mixar QA desktop and the disposable MCP backend fixture.
The independent probes require the QA harness and asyncpg. Output contains hashes,
tool names and outcomes. Account data, tool payloads and credentials stay local.
"""
import argparse
import asyncio
import hashlib
import importlib.util
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

import asyncpg

ABSENT_CALL = "2f34c904-1540-487d-b57b-6d0c7c74b305"
ARGS = {
    **{name: {"object_name": "Cube"} for name in (
        "ancestors", "children", "descendants", "describe_object", "operations_for_object",
        "get_paint_channels", "get_paint_layer_stack", "find_animation_presets")},
    "get_object_details": {"object_names": ["Cube"]}, "get_operation": {"seq": 1},
    "inspect_assembly": {"name": "Cube"},
    "inspect_geometry": {"checks": [{"source": "Cube", "target": "Review Support", "relationship": "clearance"}]},
    "inspect_spatial_constraints": {"constraints": [{"id": "review", "relationship": "clearance_from",
        "source": {"object_name": "Cube"}, "target": {"object_name": "Review Support"}, "distance_m": 0.01}]},
    "mixar_call_status": {"call_id": ABSENT_CALL}, "mixar_ui_call_status": {"call_id": ABSENT_CALL},
    "mixar_guide": {"topic": "generate"}, "mixar_tool_catalog": {"domain": "generation"},
    "mixar_tool_quote": {"tool": "queue_tripo_rig"}, "poll_generation": {"job_type": "image_gen"},
    "read_agent_history": {"role": "user"}, "mixar_ui_observe": {"image": False, "limit": 2},
    "mixar_ui_wait": {"query": {"area_type": "VIEW_3D"}, "timeout": 1},
    "search_asset_library": {"queries": ["wooden crate"]},
    "search_documentation": {"query": "How do I inspect a mesh?", "k": 1},
}

SCENE = """
result = {
  'scenes': [(s.name, s.mixie_session_id, s.mixie_chat_state, s.frame_current,
              getattr(s, 'mixar_op_history_id', ''), sorted(o.name for o in s.objects),
              s.camera.name if s.camera else None) for s in bpy.data.scenes],
  'rules': [__import__('mixar.modules.space_mixie_chat.core.rules',fromlist=['rules_snapshot']).rules_snapshot(s)
            for s in bpy.data.scenes],
  'turn_modes': [getattr(s,'mixie_chat_active_turn_mode','') for s in bpy.data.scenes],
  'objects': [(o.name, o.type, o.parent.name if o.parent else None, list(o.location),
               list(o.rotation_euler), list(o.scale), o.hide_render,
               [(m.name,m.type) for m in o.modifiers]) for o in bpy.data.objects],
  'meshes': [(m.name,[list(v.co) for v in m.vertices],[list(p.vertices) for p in m.polygons],
              [x.name if x else None for x in m.materials]) for m in bpy.data.meshes],
  'materials': [(m.name, list(m.diffuse_color)) for m in bpy.data.materials],
  'images': [i.name for i in bpy.data.images],
  'shown': drv.main_window().scene.name, 'selected': sorted(o.name for o in bpy.context.selected_objects),
  'dirty': bpy.data.is_dirty,
}
"""


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


async def db_state(db, tables):
    # Table names originate from pg_catalog. Read under one snapshot per observation.
    async with db.transaction(isolation="repeatable_read", readonly=True):
        union = " UNION ALL ".join(
            "SELECT '{}' AS name, count(*) AS rows, md5(coalesce(string_agg(h,'' ORDER BY h),'')) AS hash "
            'FROM (SELECT md5(to_jsonb(t)::text) AS h FROM "{}"."{}" t) r'.format(
                schema + "." + name, schema, name) for schema, name in tables)
        return {r['name']: (r['rows'], r['hash']) for r in await db.fetch(union)}


def history_digest(fixture):
    root = fixture / "ophistory"
    files = [(p.relative_to(root).as_posix(), hashlib.sha256(p.read_bytes()).hexdigest())
             for p in sorted(root.rglob("*")) if p.is_file()]
    return digest(files)


class Wire:
    def __init__(self, process):
        self.process = process
        self.seq = 0

    async def send(self, method, params, *, notification=False):
        self.seq += 1
        req = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notification:
            req["id"] = self.seq
        self.process.stdin.write(json.dumps(req).encode() + b'\n')
        await self.process.stdin.drain()
        if not notification:
            while True:
                line = await asyncio.wait_for(self.process.stdout.readline(), timeout=90)
                if not line:
                    raise RuntimeError("Connector closed before responding to " + method)
                response = json.loads(line)
                if response.get("id") == self.seq:
                    return response


async def replay(options):
    fixture = options.fixture.resolve()
    dsn = json.loads((fixture / "backend-env.json").read_text())["DATABASE_URL"]
    target = urlsplit(dsn)
    assert target.hostname in {"localhost", "127.0.0.1"} and target.path.startswith("/mixar_mcp_qa_")
    backend_url = json.loads((fixture / "fixture.json").read_text())["backend_url"]
    module = importlib.util.spec_from_file_location("review_qa", options.harness / "scenarios/lib.py")
    harness = importlib.util.module_from_spec(module)
    module.loader.exec_module(harness)
    qa = harness.QA(port=options.port)
    assert qa.eval("import os\nfrom mixar.config.config import get_server_url\n"
                   "result=[os.environ.get('MIXAR_QA'),get_server_url()]") == ["1", backend_url]
    qa.wait("__import__('mixar.modules.mcp_bridge.core.runtime',fromlist=['snapshot']).snapshot().get('connected')", timeout=90)
    qa.eval("scene=drv.main_window().scene\n"
            "if not bpy.data.objects.get('Review Support'):\n"
            "    o=bpy.data.objects['Cube'].copy(); o.name='Review Support'; o.location.x+=4\n"
            "    scene.collection.objects.link(o)\nresult=True")
    # Stay in one GUI tick to observe a new tab before the normal identity timer.
    missing_id = qa.eval("from mixar.modules.mcp_bridge.core.scene_tabs import list_scenes\n"
        "s=bpy.data.scenes.new('Review transient tab')\n"
        "try:\n"
        "    first=s.mixie_session_id\n"
        "    listed=[next(t['session'] for t in list_scenes()['scenes'] if t['name']==s.name) for _ in range(2)]\n"
        "    result=[first,*listed,s.mixie_session_id]\n"
        "finally:\n    bpy.data.scenes.remove(s)")
    assert missing_id == ["", "", "", ""]
    # The desktop records setup edits on a timer. Keep their history writes
    # outside the first tool's measurement, including on an empty QA profile.
    qa.eval("bpy.context.view_layer.update()\nresult=True")
    qa.wait("(lambda c: not c._dirty_scene_names and not c._dirty_context_scene)"
            "(__import__('mixar.modules.operation_history.core.capture_service', fromlist=['_capture_tick']))",
            timeout=15)
    # Establish a saved/clean baseline so even an empty undo push is observable.
    baseline = fixture / "review-scene.blend"
    qa.eval(f"bpy.ops.wm.save_as_mainfile(filepath={str(baseline)!r},check_existing=False)\nresult=True")
    assert not qa.eval("result=bpy.data.is_dirty")
    file_hash = hashlib.sha256(baseline.read_bytes()).hexdigest()
    options.out.mkdir(parents=True, exist_ok=True)
    config = json.loads((options.package / ".mcp.json").read_text())["mcpServers"]["mixar_plugin"]
    proc = await asyncio.create_subprocess_exec(
        config["command"], *config["args"], cwd=options.package / config["cwd"],
        env=dict(os.environ, MIXAR_MCP_DISCOVERY_DIR=str(fixture / "discovery"),
                 MIXAR_MCP_LAUNCHER=str(fixture / "connector/mixar-mcp")),
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, limit=8*1024*1024)
    db = await asyncpg.connect(dsn)
    try:
        tables = await db.fetch("SELECT schemaname, tablename FROM pg_tables WHERE schemaname IN "
                                "('public','config') ORDER BY 1,2")
        wire = Wire(proc)
        init = await wire.send("initialize", {"protocolVersion": "2025-11-25", "capabilities": {},
            "clientInfo": {"name": "codex-mcp-client", "version": "review"}})
        assert "result" in init
        await wire.send("notifications/initialized", {}, notification=True)
        catalog = await wire.send("tools/list", {})
        assert not catalog["result"].get("nextCursor")
        (options.out / "tools-list.json").write_text(json.dumps(catalog, indent=2, ensure_ascii=False)+'\n')
        tools = {t["name"]: t for t in catalog["result"]["tools"]}
        assert tools["mixar_ui_act"]["annotations"]["destructiveHint"]
        assert tools["mixar_scenes"]["annotations"]["readOnlyHint"]
        assert not {"enqueue_generation", "get_generation_params"}.intersection(tools)
        assert len([n for n in tools if n.startswith("queue_")]) == 20
        records = []
        for name, tool in tools.items():
            if not tool["annotations"]["readOnlyHint"]:
                continue
            args = ARGS.get(name, {})
            assert not set(tool["inputSchema"].get("required", [])) - args.keys(), name
            before = qa.eval(SCENE)
            old_history = history_digest(fixture)
            old = await db_state(db, tables)
            response = await wire.send("tools/call", {"name": name, "arguments": args})
            new = await db_state(db, tables)
            after = qa.eval(SCENE)
            returned = response.get("result", {})
            nested = (returned.get("structuredContent") or {}).get("result")
            message = json.dumps(nested, default=str)
            error = bool("error" in response or returned.get("isError"))
            result = {"tool": name, "tool_error": error, "scene_before": digest(before),
                      "scene_after": digest(after), "database_before": digest(old), "database_after": digest(new),
                      "changed_scene_fields": [k for k in before if before[k] != after[k]],
                      "changed_tables": [k for k in old if old[k] != new[k]]}
            result["history_before"] = old_history
            result["history_after"] = history_digest(fixture)
            if name.startswith("get_") and name.endswith("_params"):
                assert nested["job_type"] == name[4:-7], name
            if name == "mixar_tool_quote":
                assert nested["generation_billing"] == "existing_job_queue" and nested["total_credits"] is None
            if name == "inspect_spatial_constraints":
                assert nested.get("passed"), nested
            if name == "search_documentation":
                assert "Review fixture: inspect the mesh" in message, name
            if name == "mixar_credit_balance":
                assert nested["available_credits"] == 2
            records.append(result)
            print(name, "error" if error else "returned", result["changed_scene_fields"], result["changed_tables"],
                  flush=True)
            if options.diagnostics:
                with options.diagnostics.open("a") as f:
                    f.write(json.dumps({"tool":name, "error":error, "summary":message[:900],
                                        "text":str(returned.get("content", []))[:350]})+'\n')
        # Check the public write boundaries without starting a provider job.
        refused = []
        for name, args in [("enqueue_generation", {"job_type": "image_gen", "params": {}}),
                           ("get_generation_params", {"job_type": "tripo_rig"}),
                           ("queue_video_gen", {"prompt": "Review"}),
                           ("queue_tripo_rig", {"object_name": "Cube", "job_type": "video_gen"})]:
            reply = await wire.send("tools/call", {"name": name, "arguments": args})
            assert "error" in reply or reply["result"]["isError"], name
            refused.append(name)
        assert await db_state(db, tables) == new
        assert qa.eval(SCENE) == after and history_digest(fixture) == records[-1]["history_after"]
        evidence = {"missing_session_id_before_and_after_two_listings": missing_id, "refused_calls": refused,
                    "protocol_version": init["result"]["protocolVersion"], "tool_count": len(tools),
                    "project_file_before": file_hash,
                    "project_file_after": hashlib.sha256(baseline.read_bytes()).hexdigest(),
                    "tables": [f"{s}.{n}" for s,n in tables], "calls": records}
        (options.out / "read-only.json").write_text(json.dumps(evidence, indent=2)+'\n')
        qa.snap(str(options.out / "review-desktop.png"))
        assert file_hash == evidence["project_file_after"]
        assert all(not r["tool_error"] and not r["changed_scene_fields"] and not r["changed_tables"]
                   and r["history_before"] == r["history_after"] for r in records)
    finally:
        proc.stdin.close()
        await proc.wait()
        await db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("fixture", "harness", "package", "out"):
        parser.add_argument("--"+flag, type=Path, required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--diagnostics", type=Path, help="Optional local-only result excerpts")
    asyncio.run(replay(parser.parse_args()))
