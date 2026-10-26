#!/usr/bin/env python3
"""Read this package through the installed Codex parser, without installing it."""
import asyncio
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


async def main():
    proc = await asyncio.create_subprocess_exec(
        'codex', 'app-server', '--stdio', cwd=ROOT,
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL)
    counter = 0

    async def request(method, params):
        nonlocal counter
        counter += 1
        packet = {'id': counter, 'method': method, 'params': params}
        proc.stdin.write((json.dumps(packet) + '\n').encode())
        await proc.stdin.drain()
        while line := await asyncio.wait_for(proc.stdout.readline(), timeout=30):
            reply = json.loads(line)
            if reply.get('id') == counter:
                if 'error' in reply:
                    raise RuntimeError(reply['error'])
                return reply['result']
        raise RuntimeError('Codex closed the connection')

    try:
        await request('initialize', {'clientInfo': {'name': 'mixar-package-check', 'version': '0.1.0'},
                                     'capabilities': {'experimentalApi': True}})
        proc.stdin.write(b'{"method":"initialized"}\n')
        await proc.stdin.drain()
        result = await request('plugin/read', {
            'marketplacePath': str(ROOT / '.agents/plugins/marketplace.json'), 'pluginName': 'mixar'})
        out = ROOT / 'evidence'
        out.mkdir(exist_ok=True)
        (out / 'codex-plugin-read.json').write_text(json.dumps(result, indent=2) + '\n')
        plugin = result['plugin']
        manifest = json.loads((ROOT / 'plugin.json').read_text())
        assert plugin['summary']['localVersion'] == manifest['version'], 'Codex did not read root plugin.json'
        assert plugin['summary']['interface']['displayName'] == \
            manifest['extensions']['com.openai']['interface']['displayName'], 'OpenAI extension not applied'
        assert plugin['mcpServers'] == ['mixar_plugin'], 'Codex did not expose the bundled MCP server'
        assert len(plugin['skills']) == 2, 'Codex did not discover both skills'
        print(json.dumps({'mcpServers': plugin['mcpServers'],
                          'skills': [s['name'] for s in plugin['skills']],
                          'onboardingRecognized': plugin['onboardingSkill'] is not None}, indent=2))
    finally:
        if proc.returncode is None:
            proc.terminate()
            await proc.wait()


if __name__ == '__main__':
    asyncio.run(main())
