"""New Music: draws this week's new releases on a 64x32 SolidPixels display.

This app only draws. tools/update_display.py finds the releases, passes them
in as the "releases" config value (a JSON list), renders this app with Tetra,
and pushes the result to the device.

Each release is {"date": "2026-11-27", "artist": "...", "title": "...",
"cover": "https://..."}. With no releases, it shows a short message.
"""

load("encoding/json.star", "json")
load("http.star", "http")
load("render.star", "render")
load("time.star", "time")

# Display settings (50 ms per frame).
FRAME_MS = 50
MIN_FRAMES = 100  # each release stays up at least 5 seconds

ART_SIZE = 30
TEXT_WIDTH = 64 - ART_SIZE - 3

# Dates show in orange for your artists and green for Deezer picks.
LIBRARY_COLOR = "#f5a524"
PICKS_COLOR = "#4ade80"

def cover_image(url):
    if not url:
        return render.Box(width = ART_SIZE, height = ART_SIZE, color = "#333")
    response = http.get(url, ttl_seconds = 7 * 24 * 3600)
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
    releases = json.decode(config.get("releases") or "[]")
    date_color = PICKS_COLOR if config.bool("picks", False) else LIBRARY_COLOR

    slides = [slide(r, date_color) for r in releases]
    if not slides:
        slides = [message_slide(["No new music", "this week"])]

    return render.Root(
        delay = FRAME_MS,
        show_full_animation = True,
        child = render.Sequence(children = slides),
    )
