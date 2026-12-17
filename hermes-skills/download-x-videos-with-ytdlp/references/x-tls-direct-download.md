# X direct MP4 fallback: TLS errors, resume, and verification

Use this recipe when X extraction has already revealed a `video.twimg.com/...mp4` URL, but yt-dlp's subsequent request fails with a transient TLS/SSL EOF or timeout. Do not keep repeating metadata extraction when the media URL is known.

## Procedure

1. Prefer a progressive `http-*` format from `yt-dlp -F --no-playlist`; it normally contains both video and audio.
2. If yt-dlp cannot fetch the direct URL, use curl with retries and resume:

```bash
OUT_DIR="$HOME/Downloads"
OUT="$OUT_DIR/<user>_<status_id>.mp4"
URL="https://video.twimg.com/...mp4"
curl -L --fail --retry 20 --retry-all-errors --retry-delay 3 \
  --connect-timeout 60 --max-time 0 -C - -o "$OUT" "$URL"
```

3. Verify the completed file before presenting it:

```bash
ffprobe -v error \
  -show_entries format=duration,size,format_name:stream=index,codec_type,codec_name,width,height,bit_rate \
  -of json "$OUT"
```

A valid result should identify an MP4 container, one video stream, and one audio stream. Check that the file size is plausible and duration is nonzero.

4. Delete only temporary artifacts from the failed attempt after verification: matching `.part`, `part-Frag*`, and `.ytdl` files. Never delete unrelated videos in the destination directory.

## Why this is preferable

- `-C -` resumes a partial file instead of starting over.
- `--retry-all-errors` handles transient transport failures, including intermittent TLS disconnects.
- A progressive MP4 avoids HLS fragment assembly and post-download audio merging.

## Safety boundary

This fallback only changes the downloader/transport. It must not be used to bypass authentication, private posts, DRM, or a takedown. If the origin explicitly returns a DMCA/takedown response, stop and report that the source media is unavailable.
