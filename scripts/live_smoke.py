#!/usr/bin/env python3
"""Replay the packaged stdio connection. Default is read-only; --scene is opt-in."""
import argparse
import asyncio
import json
import os
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import PaginatedRequestParams

ROOT = Path(__file__).resolve().parents[1]


def texts(result):
    return '\n'.join(c['text'] for c in result['content'] if c['type'] == 'text')


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--scene', action='store_true', help='Create, verify, render and remove one disposable tab')
    parser.add_argument('--out', type=Path, default=ROOT / 'evidence')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    root = args.root.resolve()
    config = json.loads((root / 'mcp.json').read_text())['mcpServers']['mixar_plugin']
    expand = lambda value: value.replace('${PLUGIN_ROOT}', str(root))
    params = StdioServerParameters(command=config['command'],
                                  args=[expand(arg) for arg in config.get('args', [])],
                                  env={key: os.environ[key] for key in
                                       ('MIXAR_MCP_LAUNCHER', 'MIXAR_MCP_DISCOVERY_DIR')
                                       if key in os.environ},
                                  cwd=expand(config['cwd']))
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write, read_timeout_seconds=610) as session:
            init = (await session.initialize()).model_dump(mode='json', by_alias=True, exclude_none=True)
            catalog = []
            cursor = None
            while True:
                page = await session.list_tools(params=PaginatedRequestParams(cursor=cursor) if cursor else None)
                page = page.model_dump(mode='json', by_alias=True, exclude_none=True)
                catalog.extend(page['tools'])
                cursor = page.get('nextCursor')
                if not cursor:
                    break
            names = {tool['name'] for tool in catalog}
            assert len(names) == len(catalog), 'Duplicate tools'
            assert {'mixar_ui_context', 'mixar_scene_new', 'mixar_scene_close'} <= names
            missing_annotations = []
            for tool in catalog:
                assert tool['inputSchema'].get('type') == 'object', tool['name']
                annotations = tool.get('annotations', {})
                missing = [k for k in ('readOnlyHint', 'destructiveHint', 'openWorldHint')
                           if not isinstance(annotations.get(k), bool)]
                if missing:
                    missing_annotations.append({'tool': tool['name'], 'missing': missing})
            (args.out / 'tool-catalog.json').write_text(json.dumps(catalog, indent=2))

            async def call(name, arguments=None):
                result = await session.call_tool(name, arguments or {})
                result = result.model_dump(mode='json', by_alias=True, exclude_none=True)
                assert not result.get('isError'), f'{name}: {texts(result)}'
                return result

            if 'mixar_guide' in names:
                await call('mixar_guide')
            status = await call('mixar_status' if 'mixar_status' in names else 'mixar_ui_context')
            (args.out / 'status.txt').write_text(texts(status))
            assert 'scene_overview' in names, 'Only cached/local tools; complete app setup'
            overview = await call('scene_overview')
            (args.out / 'scene-overview.txt').write_text(texts(overview))
            report = {'server': init['serverInfo'], 'tool_count': len(catalog),
                      'ready_call_passed': True, 'scene_read_passed': True,
                      'missing_required_annotations': missing_annotations,
                      'scene_test': 'not requested'}
            if args.scene:
                # A retained replay is separate so metadata inspection never mutates a scene.
                from smoke_scene import run_scene
                report['scene_test'] = await run_scene(call, args.out)
            (args.out / 'smoke.json').write_text(json.dumps(report, indent=2) + '\n')
            print(json.dumps(report, indent=2))


if __name__ == '__main__':
    asyncio.run(main())
