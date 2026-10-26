#!/usr/bin/env python3
"""Build a deterministic submission ZIP from an explicit runtime allowlist."""
import argparse
import hashlib
import json
import stat
import tempfile
import zipfile
from pathlib import Path

from validate import LAUNCH, ROOT, SERVER, validate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--platform', choices=('macos', 'linux', 'windows'), default='macos')
    args = parser.parse_args()
    validate()
    version = json.loads((ROOT / 'plugin.json').read_text())['version']
    dest = ROOT / 'dist' / f'mixar-openai-{version}-{args.platform}.zip'
    dest.parent.mkdir(exist_ok=True)
    files = [ROOT / p for p in ('plugin.json', 'mcp.json', 'LICENSE')]
    for directory in ('bin', 'skills', 'assets', 'licenses'):
        files += [p for p in (ROOT / directory).rglob('*') if p.is_file()]
    with zipfile.ZipFile(dest, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(files):
            assert not path.is_symlink(), f'Symlink refused: {path}'
            data = path.read_bytes()
            relative = path.relative_to(ROOT).as_posix()
            if relative == 'mcp.json' and args.platform == 'windows':
                # Separate candidate: one mcp.json cannot select a launcher per OS.
                config = json.loads(data)
                server = config['mcpServers'][SERVER]
                server['command'] = 'cmd.exe'
                server['args'] = LAUNCH['cmd.exe']
                data = (json.dumps(config, indent=2) + '\n').encode()
            info = zipfile.ZipInfo(relative, date_time=(2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            mode = 0o755 if relative == 'bin/mixar-mcp' else 0o644
            info.external_attr = (stat.S_IFREG | mode) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
    with tempfile.TemporaryDirectory(prefix='mixar archive check ') as folder:
        with zipfile.ZipFile(dest) as archive:
            assert archive.testzip() is None
            archive.extractall(folder)
        validate(Path(folder))
    digest = hashlib.sha256(dest.read_bytes()).hexdigest()
    dest.with_suffix('.zip.sha256').write_text(f'{digest}  {dest.name}\n')
    print(f'{dest}\nSHA256 {digest}')


if __name__ == '__main__':
    main()
