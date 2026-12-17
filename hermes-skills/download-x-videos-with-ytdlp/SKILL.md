---
name: download-x-videos-with-ytdlp
description: Download video posts from X/Twitter using yt-dlp, including a reliable fallback when the default HLS merge fails.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos]
prerequisites:
  commands: [uv]
metadata:
  hermes:
    tags: [x, twitter, yt-dlp, video-download]
---

# Download X videos with yt-dlp

Use this when the user wants a local copy of a video from an X/Twitter status URL.

## Install

If `yt-dlp` is missing:

```bash
uv tool install yt-dlp
```

Common executable path after `uv` install:

```bash
~/.local/bin/yt-dlp
```

## Destination directory

Honor the user's preferred download folder when known. Otherwise, use `$HOME/Downloads`. Create the directory before downloading.

```bash
mkdir -p "$HOME/Downloads"
```

## Default attempt

Start with a normal download into the target directory:

```bash
OUT_DIR="$HOME/Downloads"
mkdir -p "$OUT_DIR"
~/.local/bin/yt-dlp \
  --socket-timeout 60 \
  --retries 10 \
  --fragment-retries 10 \
  --concurrent-fragments 16 \
  --merge-output-format mp4 \
  -f "bv*+ba/b" \
  -o "$OUT_DIR/%(uploader)s_%(id)s.%(ext)s" \
  "https://x.com/<user>/status/<id>"
```

For long X/Twitter HLS videos with thousands of fragments, `--concurrent-fragments 16` can turn an hour-long sequential download into a few minutes. If a previous run timed out, rerunning the same command usually resumes the partial `.part` fragment download.

## Important finding: X video URLs may resolve as a playlist

Some X status URLs extract as a playlist even when there is only one visible video post. `yt-dlp` may show repeated entries for the same underlying media ID.

Before retrying, inspect formats:

```bash
~/.local/bin/yt-dlp -F "https://x.com/<user>/status/<id>"
```

Typical output may include:
- `hls-audio-*` audio-only streams
- `hls-*` video-only streams
- `http-*` progressive MP4 streams with audio already muxed

## Reliable fallback when HLS fails

If the default `bv*+ba/b` or HLS download hits fragment errors / `Connection refused` near the end, prefer the progressive `http-*` format and restrict to the first playlist item. Use `--no-playlist` early when the user supplied a `/video/N` URL: X may expose the post as a multi-item playlist, and omitting it can download or probe more media than requested.

```bash
OUT_DIR="$HOME/Downloads"
mkdir -p "$OUT_DIR"
~/.local/bin/yt-dlp \
  --socket-timeout 60 \
  --retries 10 \
  -f "http-832" \
  --playlist-items 1 \
  -o "$OUT_DIR/%(uploader)s_%(id)s.http-832.%(ext)s" \
  "https://x.com/<user>/status/<id>"
```

Replace `http-832` with whatever `http-*` format is available from `-F` output. Prefer the highest progressive format that fits the user's storage/network constraints; progressive MP4 formats already include audio and avoid HLS merging.

Why this works:
- avoids fragile HLS fragment fetching
- downloads a single MP4 directly
- avoids duplicate playlist-item handling when X exposes the same media twice

## Direct-URL fallback when yt-dlp itself hits TLS errors

If yt-dlp successfully extracts metadata/formats but then fails fetching either X GraphQL metadata or the resolved `video.twimg.com` URL with a transient TLS error, use the resolved direct MP4 URL with `curl` instead of repeatedly re-running the extractor:

```bash
curl -L --fail --retry 20 --retry-all-errors --retry-delay 3 \
  --connect-timeout 60 --max-time 0 -C - \
  -o "$OUT_DIR/<user>_<status_id>.mp4" \
  "https://video.twimg.com/...mp4"
```

`-C -` enables resume after interruption. This is a transport fallback, not a bypass for access controls or takedowns. If the direct URL is unavailable or explicitly DMCA-disabled, stop and report it.


## Fallback when X extraction says Suspended

Sometimes `yt-dlp` fails with `ERROR: [twitter] <status_id>: Suspended` even though third-party metadata mirrors still expose the media URL. Try `api.vxtwitter.com` as a metadata-only fallback:

```bash
python3 - <<'PY'
import json, urllib.request
user = '<user>'
status = '<status_id>'
url = f'https://api.vxtwitter.com/{user}/status/{status}'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req, timeout=30) as r:
    data = json.load(r)
print(json.dumps({
    'text': data.get('text'),
    'mediaURLs': data.get('mediaURLs'),
    'media_extended': data.get('media_extended'),
}, ensure_ascii=False, indent=2))
PY
```

If it returns a `video.twimg.com/...mp4` URL, attempt a normal direct download:

```bash
OUT_DIR="$HOME/Downloads"
~/.local/bin/yt-dlp \
  --no-update \
  --socket-timeout 60 \
  --retries 10 \
  --continue \
  -o "$OUT_DIR/<user>_<status_id>.%(ext)s" \
  "https://video.twimg.com/...mp4"
```

If the direct `video.twimg.com` request returns HTTP 403 with body like `{"error_code":2,"error_response":"Dmcaed"}`, stop and report that the source media has been DMCA-disabled. Do not spend time trying to bypass DMCA takedown blocks; ask the user for another legitimate source link instead.

## Verification

Use `ffprobe` to confirm the file is valid and contains both video and audio:

```bash
ffprobe -v error \
  -show_entries format=duration,size:stream=index,codec_type,codec_name,width,height,bit_rate \
  -of json \
  "$HOME/Downloads/<file>.mp4"
```

## Practical workflow

1. Check/install `yt-dlp`
2. Create the destination and check free space before selecting a large progressive format
3. Try normal merged download, adding `--no-playlist` for `/video/N` URLs when only that media is requested
4. If it fails with HLS fragment/network issues, run `-F --no-playlist`
5. Prefer a progressive `http-*` format if present; select quality deliberately rather than defaulting to a potentially huge HLS stream
6. If yt-dlp has already exposed the direct media URL but encounters TLS errors, use the curl resume/retry fallback (see `references/x-tls-direct-download.md`)
7. Verify with `ffprobe` (including both video and audio streams)
8. Remove incomplete `.part`, fragment, and `.ytdl` temporary files after successful verification
9. Optionally copy/rename the downloaded file to a user-friendly filename in the same target directory

See `references/x-tls-direct-download.md` for the direct-URL fallback and cleanup/verification recipe.

## Pitfalls

- X extraction can be flaky; metadata requests may time out intermittently.
- HLS downloads may partially succeed but miss many fragments, yielding incomplete output.
- `hls-*` video-only formats may need separate audio merging; `http-*` often avoids that.
- The extracted media ID may differ from the original tweet/status ID.
- `yt-dlp -F` may list the same formats twice because the status resolves as a 2-item playlist.

## Output naming tip

If the user cares about the original status ID more than the internal media ID, copy the finished file to a friendlier name such as:

```bash
cp -f "$HOME/Downloads/<downloaded>.mp4" "$HOME/Downloads/x_<user>_<status_id>.mp4"
```
