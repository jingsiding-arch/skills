---
name: bilibili-video-summary
description: >
  Summarize Bilibili videos when the user provides a b23.tv or bilibili.com link.
  Use for title/description extraction, metadata lookup, comment/danmaku-based
  reconstruction, and fallback workflows when official subtitles are unavailable.
---

# Bilibili Video Summary

Use this when a user asks to summarize a Bilibili video. Bilibili often exposes enough page metadata to identify the video, but subtitles may be gated or absent. This skill focuses on robust fallback methods.

## When to use

- User shares a `b23.tv` short link or a `bilibili.com/video/...` URL
- User asks for a summary, recap, or timeline of a Bilibili video
- User asks a practical question grounded in a Bilibili video/product (e.g. “这个一般怎么吃/怎么用/靠谱吗”) rather than requesting a full summary
- Official subtitles are missing, empty, or login-gated

## Core workflow

1. **Resolve the URL**
   - Open the shared URL in the browser to confirm the title and landing page.
   - Also resolve redirects with a live HTTP request if needed.
   - `b23.tv` usually redirects to a canonical `www.bilibili.com/video/BV...` URL.

2. **Extract metadata from page HTML**
   - Fetch the canonical video page HTML with a browser-like user agent.
   - Bilibili serves this HTML gzip-compressed: plain `curl` returns binary gzip bytes (mojibake starting `\x1f\x8b`). Always add `--compressed`, e.g. `curl -s --compressed -A 'Mozilla/5.0 ...' '<url>' -o page.html`. Without it you get ~46 KB of gibberish instead of the full ~150 KB page.
   - Parse `window.__INITIAL_STATE__` to get:
     - `bvid`
     - `aid`
     - `cid`
     - title
     - description
     - duration
     - owner/uploader
     - stats
   - The assignment is usually `window.__INITIAL_STATE__={...};` with **no** `(function` suffix — do NOT anchor the regex to `;(function` or `;</script>`. Match leniently (`window\.__INITIAL_STATE__\s*=\s*(\{.*?\});`) and, if `json.loads` fails on the truncated object, regex-extract individual fields (`"bvid"`, `"aid"`, `"cid"`, `"title"`, `"desc"`).
   - This is often more reliable than trying to inspect page JS state via browser console tooling.

3. **Check for subtitle availability**
   - Call:
     - `https://api.bilibili.com/x/player/v2?cid=CID&bvid=BVID`
   - Inspect `data.subtitle.subtitles`.
   - Important finding: some videos return `need_login_subtitle: true` and an empty subtitle list even though the page itself is viewable.
   - If subtitles are available, fetch and use them first.

4. **Extract playinfo only if needed**
   - Parse `window.__playinfo__` from page HTML to get audio/video URLs.
   - Use this only when you need media URLs for downstream transcription.

5. **Fallback A: local ASR transcription**
   - If no subtitle is available, download the audio stream and transcribe.
   - Ready-to-run helper: `scripts/transcribe_audio.py <audio> [model_size] [out.txt]` (faster-whisper, zh, VAD filter). Validated end-to-end: `yt-dlp -f "ba[ext=m4a]/ba"` → `ffmpeg -y -i in.m4a -ar 16000 -ac 1 -c:a pcm_s16le out.wav` → script. On an Apple Silicon Mac `medium`/`int8`/CPU runs roughly realtime (13.5 min audio ≈ 10.5 min transcribe + 2.5 min model load), so run it as a background process and poll rather than blocking.
   - For Bilibili pages where `yt-dlp` hits HTTP 412, use `x/player/playurl` directly with a BiliApp/iPhone-style `User-Agent` and the canonical video as `Referer`; pick the highest-bandwidth item from `data.dash.audio` and download its `baseUrl`/`base_url`.
   - Convert with ffmpeg to mono 16k WAV before ASR.
   - If using `faster_whisper`, be aware it may try to download model weights from Hugging Face at runtime.
   - Important finding: this can fail with connection resets or missing local snapshots. Do not assume the model is cached.
   - For debate/interview videos, merge ASR segments into speaker/time blocks after transcription, then quote only the relevant source-speaker blocks; keep uploader intro/outro commentary separate.

6. **Fallback B: OCR text-only / screenshot-scroll videos**
   - Some Bilibili “video” posts are really scrolling article screenshots with background music. In this case official subtitles are empty and ASR may produce irrelevant song lyrics rather than the visible text.
   - Download DASH video/audio via `x/player/playurl` if `yt-dlp` is blocked; use an iPhone/BiliApp-like User-Agent plus Bilibili Referer if the plain PC request gets HTTP 412.
   - Extract frames at 1 fps or every 2–5 seconds depending on scroll speed:
     ```bash
     ffmpeg -y -i video.mp4 -vf "fps=1,scale=1278:-1" -q:v 2 frames/f_%04d.jpg
     ```
   - On macOS, when no vision LLM provider/tesseract/paddleocr is available, use the bundled Swift helper:
     ```bash
     swift scripts/macos_vision_ocr.swift frames/*.jpg > ocr_all.txt
     ```
     It calls Apple Vision.framework locally and works well for Chinese screenshot text.
   - If the Swift helper cannot run because the Xcode license has not been accepted, do **not** block on `sudo xcodebuild -license`. Use the PyObjC fallback instead:
     ```bash
     python3 -m pip install --user pyobjc-framework-Vision pyobjc-framework-Quartz pyobjc-core
     python3 scripts/macos_vision_ocr_pyobjc.py frames/*.jpg > ocr_all.txt
     ```
     This also calls Apple Vision.framework, but avoids the Swift compiler/Xcode-license path.
   - For short clips with spoken audio plus hardcoded Chinese subtitles, combine ASR with frame OCR: ASR gives timing and spoken continuity; OCR fixes medication names, dosages, warnings, and on-screen captions.
   - For food/travel/listicle videos, ASR often mangles POI/shop names. Use frame OCR on map/list/menu shots to recover names, then grep the OCR text for category keywords (e.g. `肉夹`, `葫芦头`, `摆汤面`, `夜市`, `烤肉`) to verify store names and route stops before summarizing.
   - Reconstruct the article or transcript by reading overlapping OCR windows, deduplicating repeated lines, and fixing obvious OCR errors from context. Tell the user it is an OCR/ASR整理版, not a guaranteed verbatim transcript.

7. **Fallback C: reconstruct from danmaku + comments**
   - If ASR and OCR do not yield usable content, fetch danmaku XML:
     - `https://comment.bilibili.com/CID.xml`
   - Parse timestamped danmaku and group them by minute bins.
   - Look for repeated nouns/phrases and topic shifts to reconstruct the event flow.
   - Also fetch top replies from:
     - `https://api.bilibili.com/x/v2/reply?type=1&oid=AID&sort=2&pn=1`
   - Comments often help identify disputed points, user sentiment, and ending outcomes.
   - This is especially effective for dashcam / commentary / incident videos where viewers narrate key beats in realtime.

8. **If the user asks a practical/product question, answer that directly**
   - Do not force a full video recap when the user asks “这种怎么吃/怎么用/是什么”.
   - Use metadata + visible product form + comments/UP replies to identify the item, then combine with general domain knowledge.
   - Quote or paraphrase only what the video/comments actually support (e.g. UP says 茯苓“久煮不烂、不糊化”); label the rest as general guidance.
   - Keep the answer short and actionable: usual method, rough amounts if safe/common, what not to expect, and a brief caution if health/medicine-adjacent.

9. **Write the summary carefully**
   - Be explicit about evidence quality:
     - “Based on page metadata + danmaku/comments” if no transcript was obtained.
   - Separate:
     - the visible event sequence
     - likely interpretation
     - contested audience reactions
   - Avoid overstating exact dialogue if no transcript exists.

## Practical commands / endpoints

### Resolve and inspect page
```python
requests.get(short_url, allow_redirects=True, headers={'User-Agent':'Mozilla/5.0'})
```

### Parse HTML blobs
- `window.__INITIAL_STATE__=(...);(function(`
- `window.__playinfo__=(...)</script>`

### Player metadata
```text
https://api.bilibili.com/x/player/v2?cid=CID&bvid=BVID
```

### Danmaku XML
```text
https://comment.bilibili.com/CID.xml
```

### Replies
```text
https://api.bilibili.com/x/v2/reply?type=1&oid=AID&sort=2&pn=1
```

## Pitfalls

- Browser console evaluation may fail or be unreliable for large nested JS state objects; prefer direct HTML parsing.
- `yt-dlp` may not be installed; don’t assume it exists.
- If `yt-dlp` or Bilibili playurl calls hit HTTP 412, retry with browser/mobile BiliApp-style headers and a Bilibili `Referer`; do not give up after the first request shape.
- `faster_whisper` being importable does **not** mean the model weights are available locally.
- If ASR returns song lyrics or nonsense for a “text article” video, suspect the speech content is only background music and switch to frame OCR.
- ASR systematically mangles Chinese-medicine / TCM formula and herb names on talking-head videos (homophones + rare characters): 肾气丸→“肾气完”, 左归丸/右归丸→“左归完/右归完”, 杜仲→“度众”, 黄精→“黄金”, 张景岳→“张景悦”, 熟地/龟甲胶/鹿角胶. After transcribing, run a domain-aware terminology pass to restore names from context (see `references/zh-asr-tcm-glossary.md`). Do not present the raw ASR spellings as the actual formula names.
- For macOS frame OCR, see `scripts/macos_vision_ocr.swift`; if Swift/Xcode setup blocks it, use `scripts/macos_vision_ocr_pyobjc.py` after installing PyObjC.
- Empty replies do not mean low usefulness — danmaku is often richer than the top comment section for event reconstruction.
- Danmaku text may arrive with encoding issues if parsed incorrectly; use XML parsing on response bytes rather than guessing encodings from plain text snippets.

## Verification checklist

Before answering, verify:
- canonical BVID/AID/CID extracted
- title and description match the shared video
- whether subtitle API was checked
- if ASR was attempted, whether failure reason is noted accurately
- if using danmaku reconstruction, mention that the summary is based on metadata + danmaku/comments rather than a full transcript
- for commentary/remix videos that include source clips plus creator narration, separate the source material from the uploader's commentary; do not present creator commentary as original speaker words
- when the user asks for “原文” but only ASR is available, label excerpts as ASR-cleaned/approximate rather than guaranteed verbatim

## Good output structure

- 1-sentence summary
- event sequence in 4–6 bullets
- what the video is really arguing / emphasizing
- note on uncertainty or evidence basis if transcript was unavailable

## Best use cases

This workflow works especially well for:
- dashcam incident videos
- public dispute videos
- commentary clips with strong realtime danmaku reactions
- cases where users want “what happened” more than verbatim transcript fidelity
