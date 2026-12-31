#!/usr/bin/env python3
"""Refuse a build.py that would silently revert the photo state.

The photo state of record lives in build.py's PHOTOS table, and build.py used to be
delivered by the lane on every batch. That meant a batch could arrive with an older
PHOTOS table and undo frames that were already live, with nothing failing: the build
would simply produce the previous pictures.

From 31 December the publisher owns build.py. This checker is the mechanical half of
that rule. Run it before any build:

  - build.py must carry the photo-state loader (the marker below), so the state is
    also read from tools/photo-state.json;
  - the PHOTOS and DROPPED_PHOTOS tables parsed out of build.py must match
    tools/photo-state.json exactly.

Exit 0 when both hold, 3 when either does not, with the first disagreement named.
A build.py from the lane fails the first test, which is the point.

Usage:
  tools/check_build_owner.py            # check build.py in the repo root
"""
import ast
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BUILD = os.path.join(ROOT, 'build.py')
STATE = os.path.join(HERE, 'photo-state.json')
MARKER = '_PHOTO_STATE = os.path.join('


def tables(src):
    vals = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in ('PHOTOS', 'DROPPED_PHOTOS'):
                vals[name] = ast.literal_eval(node.value)
    return vals


def main():
    src = open(BUILD, encoding='utf-8').read()
    if MARKER not in src:
        print('REFUSING: build.py carries no photo-state loader - it is not the publisher\'s copy, '
              'and building it could revert frames that are live', file=sys.stderr)
        return 3
    if not os.path.exists(STATE):
        print('REFUSING: %s is missing; the photo state has no second copy' % STATE, file=sys.stderr)
        return 3
    want = json.load(open(STATE, encoding='utf-8'))
    got = tables(src)
    if not got.get('PHOTOS'):
        print('REFUSING: no PHOTOS table found in build.py', file=sys.stderr)
        return 3
    for key, label in (('photos', 'PHOTOS'), ('dropped', 'DROPPED_PHOTOS')):
        a = {k: list(v) for k, v in (want.get(key) or {}).items()}
        b = {k: list(v) for k, v in (got.get(label) or {}).items()}
        if a != b:
            only_state = sorted(set(a) - set(b))
            only_build = sorted(set(b) - set(a))
            changed = sorted(k for k in set(a) & set(b) if a[k] != b[k])
            print('REFUSING: %s in build.py disagrees with tools/photo-state.json - '
                  'only in the state file: %s; only in build.py: %s; different frames: %s'
                  % (label, only_state[:5], only_build[:5], changed[:5]), file=sys.stderr)
            return 3
    print('build.py is the publisher\'s copy: loader present, %d PHOTOS rows and %d drop entries match '
          'tools/photo-state.json' % (len(want.get('photos') or {}), len(want.get('dropped') or {})))
    return 0


if __name__ == '__main__':
    sys.exit(main())
