#!/usr/bin/env python3
"""Say what a drop list will actually move, before it is applied.

A lane judges frames by its own numbering, and a row trimmed in an earlier batch shifts that numbering:
a name in the list can point at a frame that is already out, or at no frame at all. Applying it blind
then reports a count the list never supported. This reads a drops file and answers four questions:

  how many names exist in PHOTOS          (resolvable)
  how many are already in DROPPED_PHOTOS  (no-ops)
  how many exist nowhere                  (the numbering has drifted - stop and tell main)
  how many frames and rows will actually move

Usage:
  tools/check_drop_list.py drops.json [--photos build.py]

Exit 0 when every name resolves to a live frame, 3 when any name is already out or missing, so a caller
can refuse to apply without reading the prose.
"""
import argparse
import json
import re
import sys


def table(src, name):
    m = re.search(r'^%s = \{' % name, src, re.M)
    if not m:
        raise SystemExit('%s not found in the build' % name)
    end = src.index('\n}\n', m.start())
    block = src[m.start():end]
    out = {}
    for row in re.finditer(r"    '([^']+)': \[\n((?:        '[^']*',?\n)+)    \],", block):
        out[row.group(1)] = [p.strip().strip("',").rsplit('/', 1)[-1]
                             for p in row.group(2).strip().split('\n')]
    for row in re.finditer(r"    '([^']+)': \[([^\]]*)\],", block):
        if row.group(1) not in out:
            out[row.group(1)] = json.loads('[' + row.group(2) + ']')
    return out


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('drops')
    ap.add_argument('--photos', default='build.py')
    a = ap.parse_args(argv[1:])
    src = open(a.photos, encoding='utf-8').read()
    photos = table(src, 'PHOTOS')
    dropped = {k: set(v) for k, v in table(src, 'DROPPED_PHOTOS').items() if isinstance(v, list)}
    d = json.load(open(a.drops, encoding='utf-8'))

    live, already, missing = [], [], []
    for x in d.get('drops') or []:
        f = x['file']
        m = re.match(r'^(.*)-(\d+)\.jpg$', f)
        if not m:
            missing.append((f, 'unparsable name')); continue
        rid, n = m.group(1), int(m.group(2))
        if f not in photos.get(rid, []):
            missing.append((f, 'not in PHOTOS for %s' % rid)); continue
        if n in dropped.get(rid, set()):
            already.append((rid, n)); continue
        live.append((rid, n))

    # every drop a row takes counts, not one at a time: a row with three frames and three drops in the
    # list empties, and checking each drop on its own would never see that.
    per_row = {}
    for rid, n in live:
        per_row.setdefault(rid, set()).add(n)
    will_zero = {}
    for rid, nums in per_row.items():
        left = [p for p in photos[rid]
                if int(p.rsplit('-', 1)[-1].split('.')[0]) not in (dropped.get(rid, set()) | nums)]
        if not left:
            will_zero[rid] = rid
    print('names in the list      %d' % len(d.get('drops') or []))
    print('resolvable to a frame  %d' % len(live))
    print('already dropped        %d %s' % (len(already), sorted(already) or ''))
    print('missing from PHOTOS    %d %s' % (len(missing), [m[0] for m in missing] or ''))
    print('frames that will move  %d' % len(live))
    print('rows that will zero    %d %s' % (len(will_zero), sorted(will_zero) or ''))
    return 3 if (already or missing) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
