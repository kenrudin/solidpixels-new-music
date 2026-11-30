"""Find this week's new releases, render them, and push them to a SolidPixels device.

Usage:
    python3 tools/update_display.py              # check, render, and push
    python3 tools/update_display.py --dry-run    # check and render only
    python3 tools/update_display.py --remove     # take it off the device

Reads artists.json and settings.json from the repo root. Needs Tetra on the
PATH. Pushing needs these environment variables:

    SOLIDPIXELS_API_KEY   API key from Development Resources > API keys
    SOLIDPIXELS_API_URL   API address (default https://api.solidpixels.io)
    SOLIDPIXELS_DEVICE    Optional device ID, serial number, or MAC address.
                          Without it, the account's first device is used.
"""

import argparse
import base64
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
MAX_IMAGE_BYTES = 192 * 1024  # SolidPixels push limit
USER_AGENT = "solidpixels-new-music/1.0"


def get_json(url, headers=None, tries=4):
    """GET a JSON URL, waiting and retrying when Deezer says to slow down."""
    for attempt in range(tries):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.load(r)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            print("  request failed (%s), retrying: %s" % (e, url), file=sys.stderr)
            time.sleep(2 * (attempt + 1))
            continue
        # Deezer reports errors, like going over its rate limit, with a 200 status.
        if isinstance(data, dict) and "error" in data:
            print("  Deezer error %s, retrying: %s" % (data["error"], url), file=sys.stderr)
            time.sleep(5 * (attempt + 1))
            continue
        return data
    return None


def library_releases(artists, cutoff, today, include_singles):
    types = {"album", "ep", "single"} if include_singles else {"album", "ep"}
    found = []
    for artist in artists:
        time.sleep(0.12)  # Deezer allows about 50 requests per 5 seconds
        data = get_json("%s/artist/%d/albums?limit=15" % (DEEZER, artist["id"]))
        for album in (data or {}).get("data", []):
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


def deezer_picks(cutoff, today):
    data = get_json(DEEZER + "/editorial/0/selection") or {}
    found = []
    for album in data.get("data", []):
        details = get_json("%s/album/%d" % (DEEZER, album["id"])) or {}
        released = details.get("release_date", "")
        if cutoff <= released <= today:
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


def render(releases, picks, out_path):
    cmd = ["tetra", "render", str(ROOT / "app.star"),
           "releases=" + json.dumps(releases), "picks=" + str(picks).lower(),
           "-o", str(out_path)]
    subprocess.run(cmd, check=True, cwd=ROOT)
    return out_path.read_bytes()


def api(method, path, body=None):
    base = (os.environ.get("SOLIDPIXELS_API_URL") or "https://api.solidpixels.io").rstrip("/")
    key = os.environ["SOLIDPIXELS_API_KEY"]
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method, headers={
        "Authorization": "Bearer " + key,
        "Content-Type": "application/json",
        "User-Agent": USER_AGENT,
    })
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            text = r.read().decode() or "{}"
            return json.loads(text)
    except urllib.error.HTTPError as e:
        sys.exit("SolidPixels API %s %s failed: %d %s" % (method, path, e.code, e.read().decode()[:300]))
    except urllib.error.URLError as e:
        sys.exit("Could not reach the SolidPixels API at %s (%s). Check SOLIDPIXELS_API_URL." % (base, e.reason))


def device_id():
    device = os.environ.get("SOLIDPIXELS_DEVICE", "").strip()
    if not device:
        devices = api("GET", "/v1/devices")
        if not devices:
            sys.exit("No devices found on this SolidPixels account.")
        device = devices[0]["id"]
        print("Using device %s" % device)
    return device


def remove(installation_id):
    api("DELETE", "/v1/devices/%s/installations/%s" % (device_id(), installation_id))
    print("Removed '%s' from the device's rotation." % installation_id)


def push(image, installation_id):
    device = device_id()
    api("POST", "/v1/devices/%s/push" % device, {
        "image": "data:image/webp;base64," + base64.b64encode(image).decode(),
        "installationId": installation_id,
        "background": True,
    })
    print("Pushed to the device as installation '%s'." % installation_id)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="render only, don't push")
    ap.add_argument("--remove", action="store_true", help="remove it from the device's rotation")
    ap.add_argument("--out", default=str(ROOT / "preview.webp"))
    args = ap.parse_args()

    settings = json.loads((ROOT / "settings.json").read_text())
    if args.remove:
        remove(settings.get("installation_id", "new-music"))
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
        releases = newest_first(deezer_picks(cutoff, today))
        picks = bool(releases)

    for r in releases:
        print("  %s  %s - %s" % (r["date"], r["artist"], r["title"]))
    if not releases:
        print("  nothing new")

    # Render, dropping releases if the image is over SolidPixels' size limit.
    shown = releases[: settings.get("max_releases", 8)]
    out = pathlib.Path(args.out)
    while True:
        image = render(shown, picks, out)
        if len(image) <= MAX_IMAGE_BYTES or len(shown) <= 1:
            break
        shown = shown[:-1]
    print("Rendered %d releases, %d KB, saved to %s" % (len(shown), len(image) // 1024, out))
    if len(image) > MAX_IMAGE_BYTES:
        sys.exit("The image is over SolidPixels' 192 KB limit.")

    if args.dry_run:
        print("Dry run, not pushing.")
        return
    push(image, settings.get("installation_id", "new-music"))


if __name__ == "__main__":
    main()
