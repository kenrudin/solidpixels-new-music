"""Find this week's new releases and save them for the SolidPixels app.

Usage:
    python3 tools/update_releases.py               # check and save releases.json
    python3 tools/update_releases.py --preview     # also render preview.webp
    python3 tools/update_releases.py --remove-old-push

Reads artists.json and settings.json from the repo root, checks every artist
on Deezer, and saves the results to releases.json in the repo root. The daily
GitHub job commits that file, and the SolidPixels app (app.star) downloads it
from GitHub each time it runs.

Environment variables (only for --remove-old-push):
    SOLIDPIXELS_API_KEY   SolidPixels API key.
    SOLIDPIXELS_API_URL   API address (default https://api.solidpixels.io).
    SOLIDPIXELS_DEVICE    Device ID. Defaults to the account's first device.

--preview needs Tetra on the PATH.
"""

import argparse
import datetime
import json
import os
import pathlib
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEEZER = "https://api.deezer.com"
RELEASES_FILE = ROOT / "releases.json"
USER_AGENT = "solidpixels-new-music/1.0"


def request_json(method, url, headers=None, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"User-Agent": USER_AGENT, **(headers or {})})
    with urllib.request.urlopen(req, timeout=60) as r:
        text = r.read().decode()
        return json.loads(text) if text else {}


# --- Deezer ---------------------------------------------------------------

def deezer(path, tries=4):
    """GET from Deezer, waiting and retrying when it says to slow down."""
    for attempt in range(tries):
        try:
            data = request_json("GET", DEEZER + path)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            print("  request failed (%s), retrying: %s" % (e, path), file=sys.stderr)
            time.sleep(2 * (attempt + 1))
            continue
        # Deezer reports errors, like going over its rate limit, with a 200 status.
        if isinstance(data, dict) and "error" in data:
            print("  Deezer error %s, retrying: %s" % (data["error"], path), file=sys.stderr)
            time.sleep(5 * (attempt + 1))
            continue
        return data
    return {}


def library_releases(artists, cutoff, today, include_singles):
    types = {"album", "ep", "single"} if include_singles else {"album", "ep"}
    found = []
    for artist in artists:
        time.sleep(0.12)  # Deezer allows about 50 requests per 5 seconds
        for album in deezer("/artist/%d/albums?limit=15" % artist["id"]).get("data", []):
            released = album.get("release_date", "")
            if cutoff <= released <= today and album.get("record_type") in types:
                found.append({
                    "id": album["id"],
                    "date": released,
                    "artist": artist["name"],
                    "title": album.get("title", ""),
                    "cover": album.get("cover_small", ""),
                })
    return found


def deezer_picks(today):
    """Deezer's current editor picks. These are recommendations, so they're
    used whatever their release date (skipping any not out yet)."""
    found = []
    for album in deezer("/editorial/0/selection").get("data", []):
        released = deezer("/album/%d" % album["id"]).get("release_date", "")
        if released and released <= today:
            found.append({
                "id": album["id"],
                "date": released,
                "artist": album.get("artist", {}).get("name", ""),
                "title": album.get("title", ""),
                "cover": album.get("cover_small", ""),
            })
    return found


def newest_first(releases):
    seen, unique = set(), []
    for r in sorted(releases, key=lambda r: r["date"], reverse=True):
        if r["id"] not in seen:
            seen.add(r["id"])
            unique.append(r)
    return unique


# --- Preview --------------------------------------------------------------

def render_preview(content, out_path):
    subprocess.run(["tetra", "render", str(ROOT / "app.star"), "data=" + content, "-o", str(out_path)],
                   check=True, cwd=ROOT)
    print("Saved a preview to %s (%d KB)" % (out_path, out_path.stat().st_size // 1024))


# --- Cleanup of the earlier pushed image ----------------------------------

def remove_old_push(installation_id):
    base = (os.environ.get("SOLIDPIXELS_API_URL") or "https://api.solidpixels.io").rstrip("/")
    headers = {"Authorization": "Bearer " + os.environ["SOLIDPIXELS_API_KEY"]}
    try:
        device = os.environ.get("SOLIDPIXELS_DEVICE", "").strip()
        if not device:
            devices = request_json("GET", base + "/v1/devices", headers)
            if not devices:
                sys.exit("No devices found on this SolidPixels account.")
            device = devices[0]["id"]
        request_json("DELETE", "%s/v1/devices/%s/installations/%s" % (base, device, installation_id), headers)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            print("The old pushed image isn't on the device, so there's nothing to remove.")
            return
        sys.exit("SolidPixels API request failed: %d %s" % (e.code, e.read().decode()[:300]))
    except urllib.error.URLError as e:
        sys.exit("Could not reach the SolidPixels API at %s (%s). Check SOLIDPIXELS_API_URL." % (base, e.reason))
    print("Removed the old pushed image '%s' from the device." % installation_id)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="also render preview.webp with Tetra")
    ap.add_argument("--remove-old-push", action="store_true", help="remove the earlier pushed image from the device")
    ap.add_argument("--out", default=str(ROOT / "preview.webp"))
    args = ap.parse_args()

    settings = json.loads((ROOT / "settings.json").read_text())
    if args.remove_old_push:
        remove_old_push("new-music")
        return
    artists = json.loads((ROOT / "artists.json").read_text())

    today = datetime.date.today()
    cutoff = (today - datetime.timedelta(days=settings.get("days_back", 7))).isoformat()
    today = today.isoformat()

    print("Checking %d artists for releases from %s to %s" % (len(artists), cutoff, today))
    releases = newest_first(library_releases(artists, cutoff, today, settings.get("include_singles", False)))
    picks = False
    if not releases and settings.get("show_picks", True):
        print("Nothing new from your artists, checking Deezer picks")
        releases = newest_first(deezer_picks(today))[: settings.get("max_picks", 4)]
        picks = bool(releases)

    for r in releases:
        print("  %s  %s - %s" % (r["date"], r["artist"], r["title"]))
    if not releases:
        print("  nothing new")

    content = json.dumps({
        "updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "days_back": settings.get("days_back", 7),
        "picks": picks,
        "releases": releases[: settings.get("max_releases", 8)],
    }, ensure_ascii=False, indent=1)

    RELEASES_FILE.write_text(content + "\n")
    print("Saved %s" % RELEASES_FILE.name)
    if args.preview:
        render_preview(content, pathlib.Path(args.out))


if __name__ == "__main__":
    main()
