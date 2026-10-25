"""Real Codex app-server client for the Mixar QA replay (Python 3.12+)."""
import asyncio
import json
import re
import tomllib
from pathlib import Path


class Host:
    def __init__(self, out, plugin_id):
        self.out, self.plugin_id = out, plugin_id
        self.counter = 0

    async def start(self):
        config_path = Path.home() / '.codex/config.toml'
        config = tomllib.loads(config_path.read_text()) if config_path.exists() else {}
        command = ['codex', 'app-server', '--stdio', '-c', 'features.apps=false']
        for name in config.get('mcp_servers', {}):
            assert re.fullmatch(r'[\w-]+', name), 'Unsupported direct MCP config key'
            command += ['-c', f'mcp_servers.{name}.enabled=false']
        for name in set(config.get('plugins', {})) | {self.plugin_id}:
            assert re.fullmatch(r'[\w@-]+', name), 'Unsupported plugin config key'
            command += ['-c', f'plugins.{name}.enabled={str(name == self.plugin_id).lower()}']
        self.log = (self.out / 'codex-events.jsonl').open('w')
        self.stderr = (self.out / 'codex.stderr').open('w')
        self.proc = await asyncio.create_subprocess_exec(
            *command, stdin=-1, stdout=-1, stderr=self.stderr,
            limit=32 * 1024 * 1024, cwd=self.out)
        await self.request('initialize', {
            'clientInfo': {'name': 'mixar-harness-e2e', 'version': '0.1.1'},
            'capabilities': {'experimentalApi': True}})
        self.proc.stdin.write(b'{"method":"initialized"}\n')
        await self.proc.stdin.drain()
        thread = await self.request('thread/start', {
            'cwd': str(self.out), 'sandbox': 'workspace-write', 'ephemeral': True,
            'approvalPolicy': 'on-request', 'approvalsReviewer': 'auto_review'})
        self.thread = thread['thread']['id']
        inventory = await self.request('mcpServerStatus/list', {
            'threadId': self.thread, 'serverName': 'mixar_plugin'})
        server = next(s for s in inventory['data'] if s['name'] == 'mixar_plugin')
        assert server['pluginId'] == self.plugin_id, server
        assert server['runtimeStatus'] == 'connected', server
        self.catalog = server['tools']
        (self.out / 'host-catalog.json').write_text(json.dumps(server, indent=2))
        return server

    async def receive(self):
        line = await asyncio.wait_for(self.proc.stdout.readline(), 610)
        if not line:
            raise RuntimeError('Codex app-server closed unexpectedly')
        self.log.write(line.decode())
        self.log.flush()
        message = json.loads(line)
        if 'id' in message and 'method' in message:
            raise RuntimeError(f"Unexpected host approval request: {message['method']}")
        return message

    async def request(self, method, params):
        self.counter += 1
        self.proc.stdin.write((json.dumps({
            'id': self.counter, 'method': method, 'params': params}) + '\n').encode())
        await self.proc.stdin.drain()
        while True:
            message = await self.receive()
            if message.get('id') == self.counter:
                if 'error' in message:
                    raise RuntimeError(message['error'])
                return message['result']

    async def call(self, name, arguments=None, allow_error=False):
        result = await self.request('mcpServer/tool/call', {
            'threadId': self.thread, 'server': 'mixar_plugin',
            'tool': name, 'arguments': arguments or {}})
        if not allow_error:
            assert not result.get('isError'), result
        return result

    async def turn(self, prompt):
        await self.request('turn/start', {'threadId': self.thread, 'input': [
            {'type': 'mention', 'name': 'mixar', 'path': 'plugin://' + self.plugin_id},
            {'type': 'text', 'text': prompt}]})
        items = []
        while True:
            message = await self.receive()
            if message.get('method') == 'item/completed':
                item = message['params']['item']
                items.append(item)
                if item['type'] == 'mcpToolCall':
                    print('MODEL TOOL:', item.get('server'), item.get('tool'), flush=True)
                elif item['type'] == 'agentMessage':
                    print(item.get('text', '')[:1200], flush=True)
            if message.get('method') == 'turn/completed':
                assert message['params']['turn']['status'] == 'completed', message
                return items

    async def close(self):
        if not hasattr(self, 'proc'):
            return
        self.proc.stdin.close()
        try:
            await asyncio.wait_for(self.proc.wait(), 10)
        except asyncio.TimeoutError:
            self.proc.kill()
            await asyncio.wait_for(self.proc.wait(), 5)
        self.log.close()
        self.stderr.close()
