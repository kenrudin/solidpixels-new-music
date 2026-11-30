# New Music for SolidPixels

Shows new releases from the past week by artists in your Apple Music library
on a SolidPixels display. Each release shows its album art, release date,
artist, and album name, and the display cycles through them.

Music data comes from Deezer's public API, which doesn't need a key.

## How it works

Once a day, a GitHub Actions job (`.github/workflows/update-display.yml`):

1. Checks every artist in `artists.json` on Deezer for releases from the past
   7 days.
2. Renders the display with Tetra using `app.star`.
3. Pushes the finished animation to your device as a permanent item in its
   rotation. Each run replaces the image from the day before.

If none of your artists have anything new, it shows Deezer's editor picks
from the past week (dates in green). If there's nothing at all, it shows
"No new music this week".

## One-time setup

1. Create an API key in the SolidPixels app under Development Resources >
   API keys.
2. In this GitHub repo, go to Settings > Secrets and variables > Actions.
3. On the **Secrets** tab, add a repository secret named
   `SOLIDPIXELS_API_KEY` with the API key as its value.
4. Optional, on the **Variables** tab:
   - `SOLIDPIXELS_API_URL` if the API isn't at `https://api.solidpixels.io`.
   - `SOLIDPIXELS_DEVICE` with a device ID, serial number, or MAC address,
     if you have more than one device. Otherwise the first device is used.

## Run it now

On the repo's **Actions** tab, choose **Update display**, then **Run
workflow**. Check "Render only" to test without pushing to the device. Each
run saves the rendered image as a downloadable "preview" file on the run's
page.

## Remove it from your device

Pushed images may not show up with your installed apps, so remove it from here:

1. On the **Actions** tab, choose **Update display**, then **Run workflow**.
   Check "Remove it from the device instead" and run it.
2. To stop it from coming back the next day, open the "..." menu on the
   **Update display** page and choose **Disable workflow**. You can enable it
   again later.

## Settings

Edit `settings.json`:

- `days_back` - how many days count as new (default 7)
- `include_singles` - also show singles (default false)
- `show_picks` - show Deezer picks when your artists have nothing new
  (default true)
- `max_releases` - most releases to show at once (default 8)
- `installation_id` - the name of the rotation item on your device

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

## Run it on your own computer

Install [Tetra](https://docs.solidpixels.io/app-development/local/), then:

```bash
python3 tools/update_display.py --dry-run
```

This saves `preview.webp` without pushing to the device.
