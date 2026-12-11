# Automatically updated Tumblr archives

Ready-to-upload GitHub Pages project for **@butdaddyilovehim11** and **@napoleonkicksass**, using the dark navy Tumblr-style layout.

## Publish it

1. Create a **public GitHub repository**. Use `main` as the default branch.
2. Upload the contents of this folder to the repository root, including the hidden **`.github/workflows/update.yml`** file. Do not upload the enclosing folder. If the browser file picker hides `.github`, create `.github/workflows/update.yml` using GitHub's **Add file → Create new file**, and paste the workflow file's contents.
3. Open **Settings → Pages → Build and deployment → Source** and choose **GitHub Actions**.
4. Open **Actions → Refresh Tumblr archives → Run workflow** and run it on `main`. The initial push may have failed before Pages was enabled; the manual run fixes that.
5. After the deployment succeeds, find your live URL in **Settings → Pages**, or on the workflow's deployment step. Usually it is `https://YOUR-USERNAME.github.io/YOUR-REPOSITORY/`.

**Nothing has been published by the assistant.** You must complete the steps above. GitHub Actions and Pages must be available and permitted for your account/repository. No Tumblr password, API key, or personal GitHub token is needed by these scripts; Pages deployment uses GitHub's built-in workflow token.

## How updates work

- Checks both blogs hourly, at minute 17 UTC, and supports **Run workflow** for an immediate refresh.
- Fetches **all currently public API posts**, not just the latest one, so text edits and metadata updates are included too. Rebuilds HTML, single-file HTML, raw data, image copies, and downloadable ZIP files.
- Publishes only after both blog builds succeed. A failed fetch or inconsistent post count stops deployment, leaving the previous live deployment intact. Check the Actions log and rerun if posts changed during pagination.
- GitHub schedules can be delayed and are not real-time. Scheduled workflows on inactive public repositories may be disabled after 60 days; re-enable them in Actions if needed.
- Public Tumblr endpoints can change or block requests, including requests from hosted runners. Local tests succeeded, but this cannot guarantee hosted availability. A blocked endpoint will require maintenance; never enter your Tumblr password in this project.
- This is a refreshed snapshot, **not an append-only historical backup**. Posts deleted or made private will disappear on a later successful refresh. Download ZIP snapshots yourself if you need older versions.
- A new deployment replaces the hosted pages; it **does not rewrite copies already downloaded to your computer**. Reopen/refresh the live URL to see updates.

## Privacy and limits

**The site is public.** Anyone with the URL can view/download the posts, raw source fields, media, and ZIPs; search engines may index it. Only publish material you have permission to host. GitHub's content rules, hosting quotas, and Actions limits apply. If hosting is unsuitable for the posts, choose a different host before enabling deployment.

The public Tumblr API may not expose deleted/private posts or the full notes/comment history. Video/audio embeds and external links may still require internet. Avatars in the single-file preview are resized for performance; original downloaded image bytes remain in `media/`. Failed media downloads are listed in each blog's `media-errors.json`; original online URLs remain as fallbacks. Inspect that report if a post image is missing.

This is a Tumblr-style archive, not a pixel-for-pixel copy. Follow/search/action controls are decorative. Post HTML is retained without editorial changes; image sources are localized. Original API responses and checksums are included. Blog descriptions/post HTML originate on Tumblr; this project is intended only for these two trusted accounts, not arbitrary untrusted HTML sources.

## Files

- `.github/workflows/update.yml` — hourly refresh and Pages deployment.
- `update_blog.py` — reusable fetcher and dark blue renderer for the two allowed blogs.
- `template.html` — shared layout/colors only, no previous blog's posts.
- `make_index.py` — home page with both blogs and downloads.
- `requirements.txt` — Python dependencies.

## Optional local test

With Python 3.12+ installed, from this folder:

```sh
pip install -r requirements.txt
python update_blog.py butdaddyilovehim11
python update_blog.py napoleonkicksass
python make_index.py
python -m http.server 8000 --directory public
```

Open `http://localhost:8000` on the same computer. The generated `public/` folder does not need to be committed; Actions rebuilds it each run.
