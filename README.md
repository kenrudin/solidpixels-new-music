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
   releases to `releases.json` in an unlisted GitHub gist.
2. **The SolidPixels app** (`app.star`) downloads that file and draws the
   slides. The comments at the top of `app.star` explain it in more detail.

## One-time setup

### 1. Create a GitHub token for the gist

1. Go to https://github.com/settings/personal-access-tokens/new
2. Name it something like "SolidPixels New Music", and pick an expiration.
3. Under **Permissions**, add **Gists** and set it to **Read and write**.
   Nothing else is needed.
4. Generate the token and copy it.

### 2. Save it in this repo

1. In this repo, go to Settings > Secrets and variables > Actions.
2. On the **Secrets** tab, add a repository secret named `GIST_TOKEN` with
   the token as its value.

### 3. Run the job once

1. On the **Actions** tab, choose **Update releases**, then **Run workflow**.
2. When it finishes, open the run's log. The last line shows
   `DATA_URL for app.star: https://gist.githubusercontent.com/...`
3. Put that address in `DATA_URL` near the top of `app.star`.

### 4. Add the app to SolidPixels

1. In the SolidPixels cloud editor, create a Starlark app and paste in
   `app.star`.
2. Run a preview, test it on your device, and submit it for review.

## Settings

Edit `settings.json`. Changes take effect at the next daily run.

- `days_back` - how many days count as new (default 7)
- `include_singles` - also show singles (default false)
- `show_picks` - show Deezer picks when your artists have nothing new
  (default true)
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
python3 tools/update_releases.py --dry-run
```

This checks Deezer and saves `preview.webp` without publishing anything.
