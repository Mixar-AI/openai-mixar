#!/usr/bin/env python3
"""Drive an installed plugin in Codex; independently assert and capture Mixar.

Requires an isolated, running mixar-qa-harness instance and a temporary plugin
installation whose MCP env points to that instance. Never use a normal profile.
No paid generation. Creates one disposable model tab and a GLB in the QA library.
Screenshots and returned render images still require human/agent visual review.
"""
import argparse
import asyncio
import base64
import json
import os
from pathlib import Path
import struct
import sys
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from harness_host import Host


def payload(result):
    value = result.get('structuredContent')
    if value is not None:
        return value.get('result', value)
    for block in result.get('content', []):
        if block.get('type') == 'text':
            try:
                value = json.JSONDecoder().raw_decode(block['text'])[0]
                return value.get('result', value)
            except ValueError:
                pass
    raise AssertionError('No structured MCP result')


def scene_state(qa):
    return qa.eval("""
result = {s.name: sorted([{'name': o.name, 'type': o.type,
    'location': list(o.location), 'dimensions': list(o.dimensions),
    'materials': [m.name for m in o.data.materials] if hasattr(o.data, 'materials') else []}
    for o in s.objects], key=lambda x:x['name']) for s in bpy.data.scenes
    if not s.name.startswith('_mixar')}
""")


def set_mcp(qa, enabled):
    state = qa.eval('from mixar.modules.mcp_bridge.core import runtime\nresult=runtime.enabled()')
    if bool(state) == enabled:
        return
    qa.dismiss_splash()
    account = qa.eval("result = getattr(bpy.context.window_manager, 'mixar_account_name', '')")
    query = {'but_type': 'Popover', 'text': account or 'Guest', 'area_type': 'TOPBAR', 'popup': False}
    if not qa.find(**query):
        query = {'but_type': 'Popover', 'text': '@', 'contains': True, 'popup': False}
    qa.click(**query)
    qa.click(popup=True, op='MIXAR_OT_connect_ai')
    qa.wait("bool(drv.find(popup=True, op='MIXAR_OT_set_mcp_enabled'))", timeout=6)
    qa.click(popup=True, op='MIXAR_OT_set_mcp_enabled')
    qa.wait(f"__import__('mixar.modules.mcp_bridge.core.runtime', fromlist=['enabled']).enabled() == {enabled}", timeout=10)
    qa.press('ESC')


async def scene_tools_ready(host, timeout=20):
    """After MCP is re-enabled, mixar_status answers before Mixar's UI controller
    re-registers; scene-tab tools return not_ready until it does. Wait (bounded)
    for a read-only scene call instead of failing on that documented transient."""
    deadline = asyncio.get_running_loop().time() + timeout
    while True:
        result = await host.call('mixar_scenes', allow_error=True)
        if not result.get('isError'):
            return payload(result)['scenes']
        error = (result.get('structuredContent') or {}).get('result', {})
        assert error.get('error_type') == 'not_ready', result
        assert asyncio.get_running_loop().time() < deadline, 'Scene tools never became ready'
        await asyncio.sleep(0.5)


def save_images(items, out):
    saved = []
    for item in items:
        if item.get('type') != 'mcpToolCall':
            continue
        result = item.get('result') or {}
        for block in result.get('content', []):
            if block.get('type') == 'image':
                suffix = '.png' if block.get('mimeType') == 'image/png' else '.jpg'
                path = out / ('model-preview-' + str(len(saved)) + suffix)
                path.write_bytes(base64.b64decode(block['data']))
                saved.append(path.name)
    return saved


async def run(args):
    args.out = args.out.resolve()
    args.harness = args.harness.resolve()
    sys.path.insert(0, str(args.harness / 'scenarios'))
    from lib import QA, ensure_scenes_drawer, ensure_agent_access
    import startup_health
    qa = QA(args.port)
    args.out.mkdir(parents=True, exist_ok=True)
    os.environ['QA_SCENARIO_OUT'] = str(args.out)
    host = Host(args.out, args.plugin_id)
    report = {'passed': False, 'visual_review': 'pending', 'steps': []}
    owned = []
    initial_ids = set()
    original = None
    library_path = None
    prefix = 'OPENAI_QA_' + uuid.uuid4().hex[:8]
    scene_name, cube_name, ground_name = prefix, prefix + '_CUBE', prefix + '_GROUND'
    report['fixture'] = {'scene': scene_name, 'cube': cube_name, 'ground': ground_name}
    try:
        isolation = qa.eval("""
import os
result = {k: os.environ.get(k) for k in
    ('MIXAR_QA', 'MIXAR_QA_OUT', 'MIXAR_USER_RESOURCES', 'MIXAR_MCP_DISCOVERY_DIR')}
result['binary'] = bpy.app.binary_path
""")
        assert isolation['MIXAR_QA'] == '1'
        assert isolation['MIXAR_MCP_DISCOVERY_DIR'], 'Refuse non-isolated MCP discovery'
        profile = Path(isolation['MIXAR_USER_RESOURCES']).resolve()
        assert profile.is_relative_to(Path(isolation['MIXAR_QA_OUT']).resolve())
        report['isolation'] = isolation
        # Fixture setup only: the default User Library can live outside the QA
        # profile. Route exports locally without saving preferences, then restore.
        library_path = qa.eval('result = bpy.context.preferences.filepaths.asset_libraries[0].path')
        qa.eval(f"bpy.context.preferences.filepaths.asset_libraries[0].path = {str(profile / 'qa-export-library')!r}\nresult = True")
        resolved = qa.eval("from mixar.modules.space_mixie_chat.core.agent_export import resolve_export_folder\nresult = resolve_export_folder('library')")
        assert Path(resolved).resolve().is_relative_to(profile)

        report['startup'] = startup_health.run(qa)
        ensure_scenes_drawer(qa)
        access = ensure_agent_access(qa, mode='mcp')
        expected_instance = access['mcp']['instance_id']
        before = scene_state(qa)
        (args.out / 'before-state.json').write_text(json.dumps(before, indent=2))
        qa.snap(str(args.out / 'before.png'))
        stalls_before = qa.eval('from mixar.modules.common.utils import stall_log\nresult=stall_log.read_stalls()')
        server = await host.start()
        report['host'] = {'plugin_id': server['pluginId'], 'tool_count': len(host.catalog)}
        for name, tool in host.catalog.items():
            annotations = tool.get('annotations') or {}
            assert all(isinstance(annotations.get(k), bool) for k in
                       ('readOnlyHint', 'destructiveHint', 'openWorldHint')), (name, annotations)
        status = payload(await host.call('mixar_status'))
        assert status['instance_id'] == expected_instance, 'Wrong Mixar instance; refusing edits'
        tabs = payload(await host.call('mixar_scenes'))['scenes']
        initial_ids = {s['session'] for s in tabs}
        original = next((s['session'] for s in tabs if s.get('shown')), None)
        report['steps'].append('installed plugin and exact QA instance verified')
        prompt = f'''Use this installed Mixar plugin for an end-to-end QA task.
First check readiness and confirm instance {expected_instance}; stop on mismatch.
Read its workflow skill and live guide. In a NEW scene tab named {scene_name},
create a green one-metre cube named {cube_name}, resting on a 6m ground plane
named {ground_name}. Give the cube small beveled edges and a green material.
Inspect its dimensions and resting contact, and render a 512x512 hero preview.
Actually examine the preview. Preserve all pre-existing tabs and objects.
Use only this plugin's tools for scene work. No paid generation, purchases,
credential access, config changes, fallback connection, or delegation.
Leave the new tab open for independent harness verification. Do not export yet.'''
        items = await host.turn(prompt)
        (args.out / 'model-build.json').write_text(json.dumps(items, indent=2))
        called = {i.get('tool') for i in items if i.get('type') == 'mcpToolCall'}
        assert {'mixar_scene_new', 'execute_bpy_script', 'render_viewport'} <= called, called
        tabs = payload(await host.call('mixar_scenes'))['scenes']
        owned = [s['session'] for s in tabs if s['session'] not in initial_ids and s['name'] == scene_name]
        assert len(owned) == 1, tabs
        state = qa.eval(f"""
from mathutils import Vector
scene = bpy.data.scenes[{scene_name!r}]
cube = scene.objects[{cube_name!r}]
ground = scene.objects[{ground_name!r}]
result = {{'dimensions': list(cube.dimensions),
    'bottom_z': min((cube.matrix_world @ Vector(c)).z for c in cube.bound_box),
    'ground_z': ground.location.z, 'materials': len(cube.data.materials),
    'objects': sorted(o.name for o in scene.objects),
    'shown_scene': drv.main_window().scene.name}}
""")
        assert all(abs(v - 1) < .005 for v in state['dimensions']), state
        assert abs(state['bottom_z'] - state['ground_z']) < .005, state
        assert state['materials'] > 0 and state['shown_scene'] == scene_name, state
        current = scene_state(qa)
        assert all(current[k] == v for k, v in before.items()), 'Existing scene changed'
        report['independent_state'] = state
        report['render_images'] = save_images(items, args.out)
        assert report['render_images'], 'Missing render evidence'
        ensure_scenes_drawer(qa)
        qa.snap(str(args.out / 'model-created.png'))
        report['steps'].append('model-driven creation, geometry and render; harness state verified')
        export_items = await host.turn(f'''Export only {cube_name} in {scene_name} as a
Godot GLB named {prefix}, destination library (this is the isolated QA library).
Use export_scene with target_scope named, readiness skip and animations [].
Check verification_passed and report the filename and destination. No generation
or scene changes. Keep the tab open for the QA harness.''')
        (args.out / 'model-export.json').write_text(json.dumps(export_items, indent=2))
        exports = [i for i in export_items if i.get('type') == 'mcpToolCall' and i.get('tool') == 'export_scene']
        assert len(exports) == 1, exports
        verified = payload(exports[0]['result'])
        assert verified['verification_passed'], verified
        files = list(profile.rglob(prefix + '*.glb'))
        assert len(files) == 1, files
        data = files[0].read_bytes()
        magic, version, size = struct.unpack_from('<4sII', data)
        assert magic == b'glTF' and version == 2 and size == len(data)
        length, kind = struct.unpack_from('<II', data, 12)
        assert kind == 0x4E4F534A
        gltf = json.loads(data[20:20 + length])
        assert len(gltf['meshes']) == 1
        report['export'] = {'filename': files[0].name, 'bytes': len(data),
                            'meshes': len(gltf['meshes']), 'verification_passed': True}
        (args.out / files[0].name).write_bytes(data)
        report['steps'].append('model-driven Godot export and independent GLB parse')
        guard_before = scene_state(qa)
        set_mcp(qa, False)
        qa.snap(str(args.out / 'mcp-disabled.png'))
        rejected = await host.call('execute_bpy_script', {
            'code': "import bpy\nbpy.ops.mesh.primitive_cube_add()\nbpy.context.object.name='" + prefix + "_FORBIDDEN'"}, allow_error=True)
        assert rejected.get('isError'), rejected
        assert scene_state(qa) == guard_before, 'MCP-off request changed scene state'
        (args.out / 'mcp-off-rejection.json').write_text(json.dumps(rejected, indent=2))
        ensure_agent_access(qa, mode='mcp')
        status = payload(await host.call('mixar_status'))
        assert status['instance_id'] == expected_instance
        assert {s['session'] for s in await scene_tools_ready(host)} >= initial_ids
        report['steps'].append('MCP disabled via UI rejects write; re-enabled connection recovers')
        report['passed'] = True
        report['stalls_before'] = stalls_before
        report['stalls_after'] = qa.eval('from mixar.modules.common.utils import stall_log\nresult=stall_log.read_stalls()')
    finally:
        if hasattr(host, 'thread') and initial_ids:
            set_mcp(qa, True)
            tabs = await scene_tools_ready(host)
            owned = [s['session'] for s in tabs if s['session'] not in initial_ids and s['name'] == scene_name]
            for session in owned:
                await host.call('mixar_scene_close', {'session': session, 'contents': 'discard'})
            if original:
                await host.call('mixar_scene_switch', {'session': original})
            remaining = payload(await host.call('mixar_scenes'))['scenes']
            assert {s['session'] for s in remaining} == initial_ids
            assert all(scene_state(qa)[k] == v for k, v in before.items())
            ensure_scenes_drawer(qa)
            qa.snap(str(args.out / 'restored.png'))
            report['original_tabs_and_objects_preserved'] = True
        if library_path is not None:
            qa.eval(f"bpy.context.preferences.filepaths.asset_libraries[0].path = {library_path!r}\nresult = True")
        await host.close()
        (args.out / 'verdict.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k:v for k,v in report.items() if not k.startswith('stalls')}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--harness', type=Path, required=True)
    parser.add_argument('--port', type=int, required=True)
    parser.add_argument('--plugin-id', default='mixar@mixar-harness-qa')
    parser.add_argument('--out', type=Path, required=True)
    asyncio.run(run(parser.parse_args()))
