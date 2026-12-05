#!/usr/bin/env python3
"""Static DTS checks for this 38-position layout; compiler remains authoritative."""
import argparse
import itertools
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]


def section(text, name):
    match = re.search(r'\b' + re.escape(name) + r'\s*\{', text)
    if not match:
        return ''
    start = match.end()
    depth = 1
    for index in range(start, len(text)):
        depth += (text[index] == '{') - (text[index] == '}')
        if not depth:
            return text[start:index]
    raise ValueError('Unclosed section: ' + name)


def nodes(text, name):
    return dict(re.findall(r'(\w+)\s*\{([^{}]*)\};', section(text, name)))


def bindings(node):
    match = re.search(r'\bbindings\s*=\s*<(.*?)>\s*;', node, re.S)
    if not match:
        return []
    value = re.sub(r'\bCANCEL\b', '&kp K_CANCEL', match[1])
    return [re.sub(r'\s+', ' ', x).strip() for x in re.findall(r'&[^&]+', value)]


def values(node, prop):
    match = re.search(r'\b' + re.escape(prop) + r'\s*=\s*<([^>]*)>', node)
    return [int(x) for x in match[1].split()] if match else None


def validate(text):
    text = re.sub(r'//[^\n]*|/\*.*?\*/', '', text, flags=re.S)
    layers = nodes(text, 'keymap')
    counts = {name: len(bindings(node)) for name, node in layers.items()}
    errors = [f'{name}: {count} bindings, expected 38' for name, count in counts.items() if count != 38]
    if len(layers) != 6:
        errors.append(f'Expected 6 non-pointing layers, got {len(layers)}')
    for prop in ('key-positions', 'hold-trigger-key-positions'):
        for match in re.finditer(r'\b' + prop + r'\s*=\s*<([^>]*)>', text):
            positions = [int(x) for x in match[1].split()]
            if any(p < 0 or p >= 38 for p in positions):
                errors.append(f'{prop} out of range: {positions}')
    combos = nodes(text, 'combos')
    collisions = []
    for (a, an), (b, bn) in itertools.combinations(combos.items(), 2):
        if set(values(an, 'key-positions') or []) == set(values(bn, 'key-positions') or []):
            overlap = set(values(an, 'layers') or range(len(layers))) & set(values(bn, 'layers') or range(len(layers)))
            if overlap:
                collisions.append([a, b, sorted(overlap)])
    errors.extend(f'Combo collision: {x}' for x in collisions)
    edges = {i: set() for i in range(len(layers))}
    for i, node in enumerate(layers.values()):
        edges[i].update(int(x) for x in re.findall(r'&(?:mo|tog|ltm|ltm2|lt)\s+(\d+)', node))
    for node in combos.values():
        targets = {int(x) for x in re.findall(r'&(?:mo|tog)\s+(\d+)', node)}
        for i in values(node, 'layers') or range(len(layers)):
            if i in edges:
                edges[i].update(targets)
    reached = {0}
    while True:
        more = reached | set().union(*(edges.get(i, set()) for i in reached))
        if more == reached:
            break
        reached = more
    if reached != set(range(6)):
        errors.append(f'Layer reachability: {sorted(reached)}')
    base = bindings(layers.get('base_layer', ''))
    for pos, expected in {20: '&kp LSHIFT', 31: '&bac_del', 37: '&mo 5'}.items():
        if len(base) <= pos or base[pos] != expected:
            errors.append(f'Extra position {pos} must be {expected}')
    if 'num_word' in text or '&mkp' in text:
        errors.append('Custom num-word / pointing dependency remains')
    return {'layer_counts': counts, 'combo_count': len(combos), 'combo_collisions': collisions,
            'reachable_layers': sorted(reached), 'errors': errors}


def comparison(source, target):
    mapping = {i: i if i < 20 else i + 1 if i < 30 else i + 2 for i in range(35)}
    old, new = nodes(source, 'keymap'), nodes(target, 'keymap')
    matches = {}
    for name, node in list(old.items())[:6]:
        a, b = bindings(node), bindings(new.get(name, ''))
        matches[name] = {'source_count': len(a), 'preserved': sum(v == b[mapping[i]] for i, v in enumerate(a) if i in mapping and mapping[i] < len(b))}
    oldc, newc = nodes(source, 'combos'), nodes(target, 'combos')
    remapped = []
    for name, node in oldc.items():
        if name in newc and [mapping[x] for x in (values(node, 'key-positions') or [])] == values(newc[name], 'key-positions'):
            remapped.append(name)
    return {'layers': matches, 'source_combos': len(oldc), 'retained_geometry_combos': len(remapped), 'omitted_combos': sorted(set(oldc)-set(newc))}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=pathlib.Path)
    args = parser.parse_args()
    text = (ROOT / 'config/totem.keymap').read_text()
    result = validate(text)
    if args.source:
        result['comparison'] = comparison(args.source.read_text(), text)
    print(json.dumps(result, indent=2))
    raise SystemExit(bool(result['errors']))


if __name__ == '__main__':
    main()
