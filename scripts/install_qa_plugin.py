#!/usr/bin/env python3
"""Install a temporary release copy with only two QA routing env overrides.

Never changes the release ZIP. The output directory must not exist. Remove the
printed plugin and marketplace when finished; retain the directory as evidence.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zipfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--name', default='mixar-harness-qa')
    parser.add_argument('--launcher', type=Path, required=True)
    parser.add_argument('--discovery', type=Path, required=True)
    args = parser.parse_args()
    assert re.fullmatch(r'mixar-harness-[a-z0-9-]+', args.name)
    assert args.launcher.is_file() and args.discovery.is_dir()
    listed = subprocess.run(['codex', 'plugin', 'marketplace', 'list', '--json'],
                            capture_output=True, text=True, check=True)
    assert args.name not in {m['name'] for m in json.loads(listed.stdout)['marketplaces']}, 'Marketplace already exists'
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=False)
    plugin = args.out / 'plugin'
    with zipfile.ZipFile(args.archive) as archive:
        for member in archive.infolist():
            assert (plugin / member.filename).resolve().is_relative_to(plugin)
        archive.extractall(plugin)
    mcp_path = plugin / '.mcp.json'
    config = json.loads(mcp_path.read_text())
    server = config['mcpServers']['mixar_plugin']
    assert not server.get('env'), 'Release package unexpectedly includes environment values'
    server['env'] = {'MIXAR_MCP_LAUNCHER': str(args.launcher.resolve()),
                     'MIXAR_MCP_DISCOVERY_DIR': str(args.discovery.resolve())}
    mcp_path.write_text(json.dumps(config, indent=2) + '\n')
    catalog = args.out / '.agents/plugins/marketplace.json'
    catalog.parent.mkdir(parents=True)
    catalog.write_text(json.dumps({'name': args.name,
        'interface': {'displayName': 'Temporary Mixar harness test'},
        'plugins': [{'name': 'mixar', 'source': {'source': 'local', 'path': './plugin'},
                     'policy': {'installation': 'AVAILABLE', 'authentication': 'ON_INSTALL'},
                     'category': 'Productivity'}]}, indent=2) + '\n')
    receipt = {'plugin_id': 'mixar@' + args.name, 'archive': args.archive.name,
               'sha256': hashlib.sha256(args.archive.read_bytes()).hexdigest(),
               'only_package_change': {'.mcp.json': {'env': server['env']}}}
    (args.out / 'qa-install.json').write_text(json.dumps(receipt, indent=2) + '\n')
    subprocess.run(['codex', 'plugin', 'marketplace', 'add', str(args.out), '--json'], check=True)
    subprocess.run(['codex', 'plugin', 'add', receipt['plugin_id'], '--json'], check=True)
    print('Cleanup: codex plugin remove ' + receipt['plugin_id'])
    print('Cleanup: codex plugin marketplace remove ' + args.name)


if __name__ == '__main__':
    main()
