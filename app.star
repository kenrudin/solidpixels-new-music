# New Music
#
# Shows new album and EP releases from the past week by artists in your
# Apple Music library. Each release gets its own slide with the album art,
# release date, artist, and album name, and the app cycles through them.
#
# HOW IT WORKS
#
# This app has two halves, because SolidPixels gives an app only 20 seconds
# to run and doesn't remember anything between runs. That isn't enough time
# to check 200+ artists.
#
# 1. The daily job (in the GitHub repo kenrudin/solidpixels-new-music)
#    - Runs every morning on GitHub (.github/workflows/update-releases.yml).
#    - Checks every artist in artists.json on Deezer, a music service with a
#      free public API, for releases from the past 7 days.
#    - Saves the results to releases.json in the same repo. DATA_URL below
#      is that file's web address. (The repo is public so SolidPixels can
#      read the file.)
#
# 2. This app
#    - Each time it runs, it downloads releases.json from DATA_URL and the
#      small album covers from Deezer, then draws the slides.
#    - Dates are orange for your artists. If none of them released anything,
#      the job sends Deezer's current editor picks instead, and the dates are
#      green. Picks can be older than a week, since they're recommendations.
#    - With nothing new, it shows "No new music this week". If the daily job
#      hasn't updated the list in 3 days, it says the list is out of date.
#
# CHANGING THINGS
#
# - Artists: re-export your library and run tools/build_artist_list.py.
# - Singles, Deezer picks, how many days count as new: settings.json.
# - The look of the slides: this file. Paste the new version into the
#   SolidPixels cloud editor and submit it for review.
# - To stop it: remove the app from your device in SolidPixels, and disable
#   the "Update releases" workflow on the repo's Actions tab.
#
# See README.md in the repo for setup details.

load("encoding/json.star", "json")
load("http.star", "http")
load("render.star", "render")
load("time.star", "time")

# Web address of the releases file the daily job publishes.
DATA_URL = "https://raw.githubusercontent.com/kenrudin/solidpixels-new-music/main/releases.json"

# How long to reuse a downloaded copy of the releases file and album covers.
DATA_TTL = 3600
COVER_TTL = 7 * 24 * 3600

# Show a warning instead of releases if the daily job hasn't run in this long.
STALE_DAYS = 3

# Display settings (50 ms per frame).
FRAME_MS = 50
MIN_FRAMES = 100  # each release stays up at least 5 seconds
MAX_SLIDES = 8

ART_SIZE = 30
TEXT_WIDTH = 64 - ART_SIZE - 3

LIBRARY_COLOR = "#f5a524"  # orange: your artists
PICKS_COLOR = "#4ade80"  # green: Deezer picks

def load_data(config):
    # Local previews can pass the file's contents in as "data".
    if config.get("data"):
        return json.decode(config.get("data"))
    if not DATA_URL:
        return None
    response = http.get(DATA_URL, ttl_seconds = DATA_TTL)
    if response.status_code != 200:
        return None
    return response.json()

def is_stale(data):
    # The daily job writes "updated". If it hasn't run for STALE_DAYS, say so
    # instead of showing an old list.
    updated = data.get("updated", "")
    if not updated:
        return True
    age = time.now() - time.parse_time(updated)
    return age.hours > 24 * STALE_DAYS

def cover_image(url):
    if not url:
        return render.Box(width = ART_SIZE, height = ART_SIZE, color = "#333")
    response = http.get(url, ttl_seconds = COVER_TTL)
    if response.status_code != 200:
        return render.Box(width = ART_SIZE, height = ART_SIZE, color = "#333")
    return render.Image(src = response.body(), width = ART_SIZE, height = ART_SIZE)

def short_date(date_string):
    return time.parse_time(date_string, format = "2006-01-02").format("Jan 2")

def hold(content):
    # Keep a slide on screen for at least MIN_FRAMES, even when nothing scrolls.
    pad = render.Animation(children = [render.Box(width = 1, height = 1)] * MIN_FRAMES)
    return render.Stack(children = [content, pad])

def slide(release, date_color):
    text = render.Column(
        children = [
            render.Text(short_date(release["date"]), font = "tom-thumb", color = date_color),
            render.Box(width = 1, height = 2),
            render.Marquee(
                width = TEXT_WIDTH,
                delay = 20,
                child = render.Text(release["artist"], color = "#8ab4f8"),
            ),
            render.Marquee(
                width = TEXT_WIDTH,
                delay = 20,
                child = render.Text(release["title"], color = "#ffffff"),
            ),
        ],
    )

    return hold(render.Padding(
        pad = (1, 1, 0, 1),
        child = render.Row(
            cross_align = "center",
            children = [
                cover_image(release.get("cover", "")),
                render.Box(width = 2, height = 1),
                text,
            ],
        ),
    ))

def message_slide(lines):
    return hold(render.Padding(
        pad = (2, 2, 0, 0),
        child = render.Column(
            children = [render.Text(line, font = "tom-thumb", color = "#ffffff") for line in lines],
        ),
    ))

def main(config):
    data = load_data(config)

    if data == None:
        slides = [message_slide(["New Music:", "can't load", "releases"])]
    elif is_stale(data):
        slides = [message_slide(["New Music:", "release list", "is out of date"])]
    else:
        releases = data.get("releases", [])
        date_color = PICKS_COLOR if data.get("picks") else LIBRARY_COLOR
        slides = [slide(r, date_color) for r in releases[:MAX_SLIDES]]
        if not slides:
            slides = [message_slide(["No new music", "this week"])]

    return render.Root(
        delay = FRAME_MS,
        show_full_animation = True,
        child = render.Sequence(children = slides),
    )
