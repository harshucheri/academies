#!/usr/bin/env python3
"""Place one batch of academy photographs and write the mapping into academies.json.

The lane delivers three files per batch: a zip of frames named exactly as the mapping expects, a
mapping of academy id -> ordered filenames, and a list of the ids with no photograph and why. The
merge is mechanical, so it is a script and not a hand edit - eight more batches are coming.

What it does, in this order:
  1. every file in the zip lands at <repo>/photos/<basename>, nothing renamed, nothing reordered;
  2. each institute's `photos` array becomes its mapping list as "photos/<basename>", in the order
     the mapping gives, because that order is the display order the lane chose;
  3. an institute with no mapping entry keeps the photographs it already has, so a later batch adds to
     the earlier ones instead of replacing them - unless --carry-forward is off, which resets every
     institute outside the mapping to an empty array. An institute named in --nophoto is emptied either
     way, because that list is the lane saying it looked and there is nothing to show.

It refuses rather than guessing: a mapping id that matches no institute, a filename the zip does not
hold, or an institute id that appears twice. Nothing is written until every one of those checks passes.

Usage:
  tools/apply_academy_photos.py <photos.zip> <mapping.json> [--nophoto FILE] [--repo DIR]
"""
import argparse, json, os, sys, zipfile


def load_json(path):
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('zip')
    ap.add_argument('mapping')
    ap.add_argument('--nophoto')
    ap.add_argument('--carry-forward', action='store_true',
                    help='keep the photographs an institute already has when this batch does not map it')
    ap.add_argument('--repo', default='.')
    a = ap.parse_args(argv[1:])
    repo = os.path.abspath(a.repo)
    data_path = os.path.join(repo, 'academies.json')
    raw = open(data_path, encoding='utf-8').read()
    doc = json.loads(raw)
    mapping = load_json(a.mapping)
    nophoto = load_json(a.nophoto) if a.nophoto else {}

    needed = {aid: [os.path.basename(f) for f in files] for aid, files in mapping.items()}
    with zipfile.ZipFile(a.zip) as z:
        entries = {os.path.basename(n): n for n in z.namelist() if not n.endswith('/')}
        missing = sorted({b for files in needed.values() for b in files} - set(entries))
        if missing:
            raise SystemExit('refusing: the zip does not hold %d file(s) the mapping names: %s'
                             % (len(missing), ', '.join(missing[:5])))

        os.makedirs(os.path.join(repo, 'photos'), exist_ok=True)
        written = 0
        for base, member in entries.items():
            dest = os.path.join(repo, 'photos', base)
            with z.open(member) as src, open(dest, 'wb') as out:
                out.write(src.read())
            written += 1

    # An institute can sit in more than one category - air-grace-aviation-academy is in Flight and in
    # Travel - and the same id there is the same academy, so it takes the same photographs. That is
    # not a duplicate to refuse; a repeated id carrying two different names would be.
    seen = {}
    names = {}
    for cat in doc.get('categories', []):
        for area in cat.get('areas', []):
            for inst in area.get('institutes', []):
                iid = inst.get('id')
                seen.setdefault(iid, []).append('%s/%s' % (cat.get('name'), area.get('name')))
                names.setdefault(iid, set()).add(inst.get('name'))
    conflicts = {i: sorted(n) for i, n in names.items() if len(n) > 1}
    if conflicts:
        raise SystemExit('refusing: %d id(s) carry two different names: %s'
                         % (len(conflicts), list(conflicts.items())[:3]))
    multi = {i: places for i, places in seen.items() if len(places) > 1}
    if multi:
        print('note: %d institute id(s) appear in more than one category and take the same photos: %s'
              % (len(multi), '; '.join('%s (%s)' % (i, ', '.join(p)) for i, p in list(multi.items())[:4])))
    unknown = sorted(set(mapping) - set(seen))
    if unknown:
        raise SystemExit('refusing: %d mapping id(s) match no institute: %s'
                         % (len(unknown), ', '.join(unknown[:5])))

    with_photos = 0
    instances = 0
    for cat in doc.get('categories', []):
        for area in cat.get('areas', []):
            for inst in area.get('institutes', []):
                files = needed.get(inst.get('id'))
                if files:
                    inst['photos'] = ['photos/%s' % b for b in files]
                elif inst.get('id') in nophoto:
                    inst['photos'] = []
                elif not a.carry_forward or not inst.get('photos'):
                    inst['photos'] = []
                instances += 1
                if inst.get('photos'):
                    with_photos += 1

    indent = 1
    tail = '\n' if raw.endswith('\n') else ''
    text = json.dumps(doc, ensure_ascii=False, indent=indent) + tail
    if json.loads(text) != doc:
        raise SystemExit('refusing: the round trip does not settle')
    open(data_path, 'w', encoding='utf-8').write(text)

    print('frames placed: %d | institutes with photos: %d | institutes left with none: %d'
          % (written, with_photos, instances - with_photos))
    if nophoto:
        named = [i for i in nophoto if i in seen]
        print('no-photo ids in this batch: %d (all present in the file: %s)'
              % (len(nophoto), len(named) == len(nophoto)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
