#!/usr/bin/env python3
"""Place each employer's address on the map, once, and cache the answer.

A walk time is only worth showing if the point it is measured from is the
employer's own address. So every lookup is bounded to a box around the station
the row already belongs to, and a result that lands more than 2.5 km from that
station is thrown away rather than used: a wrong pin produces a confident wrong
walk time, which is worse than no time at all.

Two geocoders, both OpenStreetMap based: Nominatim first (it has the buildings),
Photon second (it is fuzzier and catches names Nominatim does not index). The
result records which one answered and how far it landed from the station, so
the app can show the time on the rows that are measured and say nothing on the
rows that are not.

Usage: geocode.py [--count N]
Cache: /tmp/geo.json, keyed by address.
"""
import json, math, sys, time, urllib.parse, urllib.request

CACHE = "/tmp/geo.json"
UA = "Bullseye-employers-map/1.0 (https://github.com/harshucheri/academies)"
ROOT = "/workspace/academies"
MAX_KM = 2.5


def load(p, d=None):
    try:
        with open(p) as f:
            return json.load(f)
    except Exception:
        return {} if d is None else d


def save(p, o):
    with open(p, "w") as f:
        json.dump(o, f, ensure_ascii=False, indent=1)


def hav(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def nom(q, lat, lon):
    box = f"{lon - 0.045},{lat + 0.045},{lon + 0.045},{lat - 0.045}"
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(
        {"q": q, "format": "jsonv2", "limit": 1, "bounded": 1, "viewbox": box})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=20) as r:
            d = json.loads(r.read().decode())
    except Exception:
        return None
    if not d:
        return None
    return {"lat": float(d[0]["lat"]), "lon": float(d[0]["lon"]),
            "type": d[0].get("addresstype") or d[0].get("type"), "src": "nominatim"}


def photon(q, lat, lon):
    url = "https://photon.komoot.io/api/?" + urllib.parse.urlencode(
        {"q": q, "limit": 1, "lang": "en", "lat": lat, "lon": lon})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=20) as r:
            d = json.loads(r.read().decode())
    except Exception:
        return None
    f = d.get("features") or []
    if not f:
        return None
    c = f[0]["geometry"]["coordinates"]
    return {"lat": c[1], "lon": c[0], "type": f[0]["properties"].get("osm_value"), "src": "photon"}


def queries(addr):
    a = addr.replace("New Delhi 110", "New Delhi").replace("Delhi 110", "Delhi").strip().rstrip(".")
    parts = [p.strip() for p in a.split(",") if p.strip()]
    out = []
    if parts:
        out.append(parts[0] + " New Delhi" if len(parts) == 1 else ", ".join(parts))
    if len(parts) > 1:
        out.append(parts[0] + ", New Delhi")
    seen = []
    for q in out:
        if q not in seen:
            seen.append(q)
    return seen[:2]


def main(argv):
    count = 10 ** 6
    if "--count" in argv:
        count = int(argv[argv.index("--count") + 1])

    emp = json.load(open(f"{ROOT}/employers.json"))
    st = {s["name"]: s for s in json.load(open(f"{ROOT}/stations.json"))}
    cache = load(CACHE)
    rows = [(s["name"], e) for s in emp["stations"] for e in s["employers"]]
    todo = [(k, e) for k, e in rows if e["a"] not in cache]
    print("rows", len(rows), "cached", len(cache), "todo", len(todo))

    done = 0
    for station, e in todo:
        if done >= count:
            break
        s = st.get(station)
        if not s:
            print("NO STATION", station)
            continue
        rec = {"ok": False}
        for q in queries(e["a"]):
            for fn in (nom, photon):
                hit = fn(q, s["lat"], s["lon"])
                time.sleep(0.55)
                if not hit:
                    continue
                km = hav(s["lat"], s["lon"], hit["lat"], hit["lon"])
                if km <= MAX_KM:
                    rec = {**hit, "q": q, "km": round(km, 2), "ok": True}
                    break
                rec = {**hit, "q": q, "km": round(km, 2), "ok": False}
            if rec.get("ok"):
                break
        cache[e["a"]] = rec
        save(CACHE, cache)
        done += 1
        print(("OK   " if rec.get("ok") else "MISS "), rec.get("src", "-"), rec.get("km", "-"), "|", e["a"][:58], flush=True)

    ok = sum(1 for v in cache.values() if v.get("ok"))
    print("cached", len(cache), "measured", ok)


main(sys.argv[1:])
