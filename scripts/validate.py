#!/usr/bin/env python3
"""Offline package checks. These do not replace OpenAI's server-side review."""
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit

import jsonschema

ROOT = Path(__file__).resolve().parents[1]
SERVER = 'mixar_plugin'
# Proven Codex launch (0.1.1): cwd "./" is the installed plugin root and the
# launcher argument stays relative; ${PLUGIN_ROOT} does not expand in .mcp.json.
LAUNCH = {
    '/bin/sh': ['bin/mixar-mcp'],
    'cmd.exe': ['/d', '/s', '/c', '""bin/mixar-mcp.cmd""'],
}
PORTABLE_REFUSED = (
    'Root plugin.json/mcp.json (portable layout) present. With any root plugin.json, '
    'Codex 0.164.0 starts the MCP server but the model never receives its tools '
    '(QA replay, VERIFICATION.md). Keep .codex-plugin/plugin.json + .mcp.json only.')


def local_file(root, relative):
    assert relative.startswith('./'), f'Expected ./ path: {relative}'
    path = (root / relative).resolve()
    assert path.is_relative_to(root.resolve()), f'Path escapes package: {relative}'
    assert path.is_file(), f'Missing file: {relative}'
    return path


def validate(root=ROOT):
    assert not any((root / name).exists() for name in ('plugin.json', 'mcp.json')), PORTABLE_REFUSED
    for name, filename in (('plugin', '.codex-plugin/plugin.json'), ('mcp', '.mcp.json')):
        data = json.loads((root / filename).read_text())
        schema = json.loads((ROOT / 'schemas' / f'{name}.schema.json').read_text())
        if name == 'plugin':
            data = {k: v for k, v in data.items() if k in schema['properties']}
        data['$schema'] = f'https://agent-plugins.org/schemas/1.0.0/{name}.schema.json'
        jsonschema.Draft202012Validator(schema).validate(data)
    manifest = json.loads((root / '.codex-plugin/plugin.json').read_text())
    assert manifest['skills'] == './skills/' and manifest['mcpServers'] == './.mcp.json'
    assert re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', manifest['name'])
    assert re.fullmatch(r'\d+\.\d+\.\d+', manifest['version'])
    assert 0 < len(manifest['description']) <= 1024
    assert manifest['author']['name'] and urlsplit(manifest['author']['url']).scheme == 'https'
    ext = manifest['extensions']['com.openai']
    # Defined only for desktop-only plugins without an MCP server; this one has one.
    assert 'requires_local_executor' not in manifest and 'requires_local_executor' not in ext
    assert not any((root / name).exists() for name in ('.app.json', 'hooks'))
    assert not any(key in ext for key in ('apps', 'hooks'))
    listing = manifest['interface']
    for field, limit in (('displayName', 30), ('shortDescription', 30),
                         ('longDescription', 4000), ('developerName', 80)):
        assert 0 < len(listing[field]) <= limit, field
    assert listing['category'] and 0 < len(listing['capabilities']) <= 20
    for field in ('websiteURL', 'supportURL', 'privacyPolicyURL', 'termsOfServiceURL'):
        value = listing[field]
        url = urlsplit(value)
        assert len(value) <= 1024 and url.scheme == 'https' and url.hostname, field
        assert not url.username and not url.password, field
    prompts = listing['defaultPrompt']
    assert 1 <= len(prompts) <= 3 and len(prompts) == len(set(prompts))
    assert all(0 < len(p) <= 128 and '@' not in p for p in prompts)
    assert 'screenshots' not in listing, 'Skills-only uploads reject screenshots'
    for field in ('logo', 'composerIcon'):
        path = local_file(root, listing[field])
        assert path.stat().st_size <= 5 * 1024 * 1024
        svg = ET.parse(path).getroot()
        box = [float(v) for v in svg.attrib['viewBox'].split()]
        assert box[2] == box[3] and box[2] >= 48
    setup = local_file(root, ext['onboardingSkill'])
    skills = list((root / 'skills').glob('*/SKILL.md'))
    assert setup in [s.resolve() for s in skills]
    for skill in skills:
        text = skill.read_text()
        assert text.startswith('---\n')
        frontmatter = text.split('---', 2)[1]
        for key in ('name', 'description'):
            assert re.search(rf'^{key}: \S.+$', frontmatter, re.M), skill
        assert len(text.splitlines()) < 500
        for link in re.findall(r'\]\(([^)]+)\)', text):
            if '://' not in link:
                target = (skill.parent / link).resolve()
                assert target.is_relative_to(root.resolve()) and target.is_file(), link
    review = ext['review']
    cases = review['test_cases']
    assert len(cases['positive']) == 5 and len(cases['negative']) == 3
    for kind, items in cases.items():
        for case in items:
            fields = ('description', 'prompt')
            if kind == 'positive':
                fields += ('tools_triggered', 'expected_behavior')
            assert all(isinstance(case[k], str) and case[k].strip() for k in fields)
    assert not any(k in review for k in ('test_credentials', 'reviewer_instructions'))
    assert review['commerce'] is False and review['commerce_description'].strip()
    assert ext['publication']['release_notes'].strip()
    mcp = json.loads((root / '.mcp.json').read_text())['mcpServers']
    assert list(mcp) == [SERVER], 'Plugin-level review cases require exactly one MCP server'
    server = mcp[SERVER]
    assert server['type'] == 'stdio' and server.get('cwd') == './'
    assert not server.get('env'), 'Release packages must not contain environment values'
    assert server['command'] in LAUNCH and server['args'] == LAUNCH[server['command']], server
    launcher = server['args'][-1].strip('"')
    assert (root / launcher).is_file(), f'Missing launcher: {launcher}'
    print(f'PASS: layout, schema, listing, paths, assets, skills, MCP launch and eight review cases ({root.name})')


if __name__ == '__main__':
    validate()
