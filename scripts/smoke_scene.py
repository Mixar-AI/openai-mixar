"""Disposable scene replay. Runs only when live_smoke.py receives --scene."""
import base64
import json
import uuid


def payload(result):
    if result.get('structuredContent'):
        value = result['structuredContent']
        return value.get('result', value)
    for content in result['content']:
        if content['type'] == 'text':
            try:
                value = json.JSONDecoder().raw_decode(content['text'])[0]
                return value.get('result', value)
            except (ValueError, json.JSONDecodeError):
                continue
    raise AssertionError('Expected structured result')


async def run_scene(call, out):
    before = payload(await call('mixar_scenes'))
    before_ids = {scene['session'] for scene in before['scenes']}
    original = next((s['session'] for s in before['scenes'] if s.get('shown')), None)
    name = 'OpenAI Plugin QA ' + uuid.uuid4().hex[:8]
    prefix = 'OPENAI_PLUGIN_QA_' + uuid.uuid4().hex[:8]
    cube_name, ground_name = prefix + '_CUBE', prefix + '_GROUND'
    created = payload(await call('mixar_scene_new', {'name': name}))
    session = created['session']
    assert session not in before_ids
    try:
        await call('mixar_guide', {'topic': 'build'})
        script = '''import bpy, json
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.5))
cube = bpy.context.object
cube.name = "OPENAI_PLUGIN_QA_CUBE"
material = bpy.data.materials.new("OPENAI_PLUGIN_QA_GREEN")
material.use_nodes = True
material.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.08, 0.55, 0.25, 1)
cube.data.materials.append(material)
bevel = cube.modifiers.new("QA soft edges", "BEVEL")
bevel.width = 0.04
bevel.segments = 3
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0))
bpy.context.object.name = "OPENAI_PLUGIN_QA_GROUND"
print(json.dumps({"cube": cube.name, "dimensions": list(cube.dimensions)}))
'''
        await call('execute_bpy_script', {'code': script.replace('OPENAI_PLUGIN_QA', prefix)})
        overview = payload(await call('scene_overview'))
        roots = {obj['name']: obj for obj in overview['roots']}
        assert cube_name in roots, roots
        assert all(abs(value - 1) < 0.01 for value in roots[cube_name]['bbox_size'])
        geometry = await call('inspect_geometry', {'checks': [{
            'source': cube_name, 'target': ground_name,
            'relationship': 'rests_on', 'tolerance_m': 0.005}]})
        (out / 'geometry.json').write_text(json.dumps(geometry, indent=2))
        assert payload(geometry)['passed'], payload(geometry)
        render = await call('render_viewport', {'width': 768, 'height': 768,
                                               'view': 'hero',
                                               'focus_objects': [cube_name],
                                               'engine': 'eevee', 'quality': 'fast'})
        images = [c for c in render['content'] if c['type'] == 'image']
        assert images, 'Render returned no image; do not claim visual verification'
        mime = images[0]['mimeType']
        suffix = '.png' if mime == 'image/png' else '.jpg'
        image_path = out / ('scene-preview' + suffix)
        image_path.write_bytes(base64.b64decode(images[0]['data']))
        (out / 'created-scene.json').write_text(json.dumps(overview, indent=2))
    finally:
        await call('mixar_scene_close', {'session': session, 'contents': 'discard'})
        if original:
            await call('mixar_scene_switch', {'session': original})
    after = payload(await call('mixar_scenes'))
    assert {s['session'] for s in after['scenes']} == before_ids, 'Tab set changed'
    return {'geometry_checked': True, 'dimensions_passed': True,
            'image': image_path.name, 'original_tabs_preserved': True,
            'vision_review': 'Open the saved image; this script cannot judge appearance.'}
