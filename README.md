# New Music for SolidPixels

A SolidPixels app that shows new releases from the past week by artists in
your Apple Music library. Each release shows its album art, release date,
artist, and album name, and the display cycles through them.

Music data comes from Deezer's public API, which doesn't need a key.

## How it works

SolidPixels gives an app 20 seconds to run and doesn't keep anything between
runs, which isn't enough time to check 200+ artists. So the work is split in
two:

1. **A daily GitHub job** (`.github/workflows/update-releases.yml`) checks
   every artist in `artists.json` on Deezer and saves the past week's
   releases to `releases.json` in this repo.
2. **The SolidPixels app** (`app.star`) downloads `releases.json` from GitHub
   and draws the slides. The comments at the top of `app.star` explain it in
   more detail.

This repo needs to be public so SolidPixels can download `releases.json`.
Never put a key or password in a file here. Keys go in the repo's secrets
(Settings > Secrets and variables > Actions), which stay private.

## Add the app to SolidPixels

1. In the SolidPixels cloud editor, create a Starlark app and paste in
   `app.star`.
2. Run a preview, test it on your device, and submit it for review.

## Run the job now

The job runs every day at 6:17 AM Eastern. To run it now, go to the
**Actions** tab, choose **Update releases**, then **Run workflow**. Check
"Also save a preview image" to get a downloadable picture of the display on
the run's page.

## Settings

Edit `settings.json`. Changes take effect at the next run.

- `days_back` - how many days count as new (default 7)
- `include_singles` - also show singles (default false)
- `show_picks` - show Deezer's current editor picks when your artists have
  nothing new (default true). Picks can be older than a week, since they're
  recommendations.
- `max_picks` - most Deezer picks to show (default 4, newest first)
- `max_releases` - most releases to show at once (default 8)

## Update the artist list

1. In the Music app on your Mac, choose File > Library > Export Library.
2. Run:

   ```bash
   python3 tools/build_artist_list.py ~/Desktop/Library.xml --min-plays 10
   ```

This rewrites `artists.json`. Artists that don't match a Deezer artist
exactly are listed in `tools/unmatched.txt`. To fix one, add it to
`tools/overrides.json` as `{"Name In Your Library": deezer_artist_id}` and
run the script again.

## Stop or remove it

- Remove the app from your device in the SolidPixels app, like any other app.
- To stop the daily job, open the **Update releases** page on the Actions
  tab, use the "..." menu, and choose **Disable workflow**.

## Clean up the old pushed image

An earlier version pushed an image straight to the device. If it's still in
your rotation, run the workflow with "remove the old pushed image" checked.
This needs a `SOLIDPIXELS_API_KEY` secret, and a `SOLIDPIXELS_API_URL`
variable if the API isn't at `https://api.solidpixels.io`.

## Preview on your own computer

Install [Tetra](https://docs.solidpixels.io/app-development/local/), then:

```bash
python3 tools/update_releases.py --preview
```

This checks Deezer, updates `releases.json`, and saves `preview.webp`.
