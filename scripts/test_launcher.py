#!/usr/bin/env python3
"""Check process handoff, quoting, failure diagnostics and clean MCP stdout."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipIf(sys.platform == 'win32', 'POSIX launcher test; Windows needs its own host validation')
class LauncherTest(unittest.TestCase):
    def invoke(self, launcher, *args, plugin_root=ROOT):
        """Launch as mcp.json declares it, expanding ${PLUGIN_ROOT} like the host."""
        env = dict(os.environ, MIXAR_MCP_LAUNCHER=str(launcher))
        server = json.loads((ROOT / 'mcp.json').read_text())['mcpServers']['mixar_plugin']
        expand = lambda value: value.replace('${PLUGIN_ROOT}', str(plugin_root))
        return subprocess.run([server['command'], *map(expand, server['args']), *args],
                              cwd=expand(server['cwd']), env=env,
                              capture_output=True, text=True, timeout=5)

    def test_missing_launcher_is_actionable(self):
        with tempfile.TemporaryDirectory(prefix='mixar missing ') as folder:
            result = self.invoke(Path(folder) / 'absent')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')
        self.assertIn('Connect MCP', result.stderr)

    def test_arguments_exit_status_and_streams(self):
        with tempfile.TemporaryDirectory(prefix='mixar launcher ') as folder:
            stub = Path(folder) / 'installed launcher'
            stub.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\necho diagnostic >&2\nexit 7\n')
            stub.chmod(0o755)
            result = self.invoke(stub, 'argument with spaces', '$literal', ';literal')
        self.assertEqual(result.returncode, 7)
        self.assertEqual(result.stdout, 'argument with spaces\n$literal\n;literal\n')
        self.assertEqual(result.stderr, 'diagnostic\n')

    def test_plugin_root_with_spaces(self):
        with tempfile.TemporaryDirectory(prefix='mixar plugin root ') as folder:
            root = Path(folder) / 'installed (copy)'
            shutil.copytree(ROOT / 'bin', root / 'bin')
            stub = Path(folder) / 'launcher'
            stub.write_text('#!/bin/sh\npwd -P\n')
            stub.chmod(0o755)
            result = self.invoke(stub, plugin_root=root)
            expected = f'{root.resolve()}\n'
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, expected)

    def test_nonexecutable_launcher(self):
        with tempfile.TemporaryDirectory() as folder:
            stub = Path(folder) / 'launcher'
            stub.write_text('not executable')
            result = self.invoke(stub)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')


if __name__ == '__main__':
    unittest.main()
