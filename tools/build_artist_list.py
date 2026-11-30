"""Match artists from an Apple Music library export to Deezer artist IDs.

Usage:
    python3 tools/build_artist_list.py Library.xml [--min-plays 10]

Reads the library export (Music app: File > Library > Export Library), picks
artists with at least --min-plays plays, looks each one up on Deezer, and
writes the matches to artists.json. Artists that don't have an exact
name match on Deezer are listed in tools/unmatched.txt so they can be fixed by
hand in tools/overrides.json ({"Library Name": deezer_id}).
"""

import argparse
import collections
import json
import pathlib
import plistlib
import re
import time
import unicodedata
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
ARTISTS_FILE = ROOT / "artists.json"
OVERRIDES = ROOT / "tools" / "overrides.json"
UNMATCHED = ROOT / "tools" / "unmatched.txt"
SKIP = {"various artists", "various", "unknown artist"}


def normalize(name):
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    name = name.lower().replace("&", " and ")
    name = re.sub(r"^the\s+", "", name)
    return re.sub(r"[^a-z0-9]+", "", name)


def library_artists(path, min_plays):
    lib = plistlib.load(open(path, "rb"))
    plays = collections.Counter()
    for t in lib.get("Tracks", {}).values():
        if t.get("Podcast") or t.get("Movie") or t.get("TV Show") or t.get("Music Video"):
            continue
        name = (t.get("Album Artist") or t.get("Artist") or "").strip()
        if name and name.lower() not in SKIP:
            plays[name] += t.get("Play Count", 0)
    return [(n, p) for n, p in plays.most_common() if p >= min_plays]


def deezer_search(name):
    url = "https://api.deezer.com/search/artist?limit=5&q=" + urllib.parse.quote(name)
    with urllib.request.urlopen(url, timeout=20) as r:
        return json.load(r).get("data", [])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("library")
    ap.add_argument("--min-plays", type=int, default=10)
    args = ap.parse_args()

    overrides = json.loads(OVERRIDES.read_text()) if OVERRIDES.exists() else {}
    matched, unmatched, seen = [], [], set()
    for name, plays in library_artists(args.library, args.min_plays):
        if name in overrides:
            artist_id = overrides[name]
        else:
            time.sleep(0.15)  # Deezer allows about 50 requests per 5 seconds
            hits = [a for a in deezer_search(name) if normalize(a["name"]) == normalize(name)]
            if not hits:
                unmatched.append("%s (%d plays)" % (name, plays))
                continue
            artist_id = max(hits, key=lambda a: a.get("nb_fan", 0))["id"]
        if artist_id and artist_id not in seen:
            seen.add(artist_id)
            matched.append((artist_id, name))

    artists = [{"id": i, "name": n} for i, n in matched]
    ARTISTS_FILE.write_text(json.dumps(artists, indent=1, ensure_ascii=False) + "\n")
    UNMATCHED.write_text("\n".join(unmatched) + ("\n" if unmatched else ""))
    print("matched %d artists, %d unmatched (see %s)" % (len(matched), len(unmatched), UNMATCHED.relative_to(ROOT)))


if __name__ == "__main__":
    main()
