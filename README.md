# New Music for SolidPixels

A SolidPixels app that shows new releases from the past week by artists in
your Apple Music library. Each release shows its album art, release date,
artist, and album name, and the display cycles through them.

Music data comes from Deezer's public API, which doesn't need a key.

## How it works

- `app.star` holds a list of Deezer artist IDs (the `ARTISTS` block).
- Each time the app runs, it looks up the newest albums for as many artists
  as it can in 10 seconds and remembers the results for 12 hours. SolidPixels
  stops an app after 20 seconds, so a long artist list fills in over a few
  runs. Album art downloads stop at 15 seconds, and any release left after
  that shows a gray square until the next run.
- Releases from the past 7 days are shown, newest first. Singles are off by
  default and can be turned on in the app settings.
- If none of your artists have anything new, it shows Deezer's editor picks
  from the past week (dates in green). If there's nothing at all, the app
  skips its turn in the rotation.

## Update the artist list

1. In the Music app on your Mac, choose File > Library > Export Library.
2. Run:

   ```bash
   python3 tools/build_artist_list.py ~/Desktop/Library.xml --min-plays 10
   ```

This rewrites the `ARTISTS` block in `app.star`. Artists that don't match a
Deezer artist exactly are listed in `tools/unmatched.txt`. To fix one, add it
to `tools/overrides.json` as `{"Name In Your Library": deezer_artist_id}` and
run the script again.

## Preview locally

Install [Tetra](https://docs.solidpixels.io/app-development/local/), then:

```bash
tetra render app.star -o app.webp
```

## Publish

Create an app in the SolidPixels cloud editor (Starlark), paste in the
contents of `app.star`, run a preview, test it on your device, and submit it
for review.
