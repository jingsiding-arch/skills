# Long-form X post retrieval and linked-artifact audit

Use this when an X URL contains an X Article, a long thread, or a link whose technical claims need verification.

## Retrieval fallback

1. Extract the numeric status ID from the URL.
2. Try the official `x-cli tweet get <url-or-id>` first when credentials are available.
3. If browser navigation or the official client is unavailable, request:
   - `https://api.fxtwitter.com/status/<id>` — often exposes `tweet.article.content.blocks` for X Articles.
   - `https://x.com/<user>/status/<id>` — HTML metadata can confirm title, description, publication time, and image.
   - `https://cdn.syndication.twimg.com/tweet-result?id=<id>&lang=en` — useful fallback, but it may return an empty object.
4. For Articles, preserve the ordered block list and include block types; do not rely only on the short preview text.
5. Extract every URL from article blocks, including URLs hidden behind t.co facets.

## Linked-code and configuration audit

When the post recommends a module, script, shortcut, proxy, certificate, or remote endpoint:

1. Fetch the exact referenced revision and record HTTP status, final URL, and content type.
2. If the original repository is gone, search for mirrors, but label them as untrusted derivatives rather than treating them as the original.
3. Prefer cloning public repositories at a fixed commit for inspection. Inspect README, module/config files, scripts, generated bundles, deployment code, and security/privacy notes.
4. Search for network and persistence primitives (`fetch`, `XMLHttpRequest`, `http`, `$request`, `$response`, `$persistentStore`, `$prefs`, `localStorage`, URL construction, logging, and debug/raw-dump modes).
5. Distinguish code behavior from README claims. State when generated/minified code or missing build sources prevent full reproducibility.
6. For iCloud Shortcuts, inspect the record metadata at:
   `https://www.icloud.com/shortcuts/api/records/<id>`
   then download the `shortcut` or `signedShortcut` asset. Shared shortcut files have an Apple wrapper before the embedded `bplist`; do not mistake the wrapper for a normal plist. At minimum inspect printable strings and embedded URLs, and use platform-native Shortcut tooling for deeper decoding when available.
7. Audit the whole data path, not only the local script: map links, coordinates, map/CDN requests, remote parsers, proxy logs, certificate trust, persistent storage, and debug logs.

## Evidence and safety framing

- Separate verified observations, plausible risks, and unknowns.
- Do not call an APPROVED/signed iCloud Shortcut or a popular GitHub mirror safe; it only establishes provenance metadata or availability.
- For HTTPS interception schemes, explicitly explain the CA trust boundary, hostname scope, remote script supply chain, raw traffic/log exposure, and cleanup steps.
- For location spoofing, distinguish network/Wi-Fi/cell response rewriting from GNSS, carrier-side location, IP, SIM, app-owned SDKs, sensor signals, and emergency location.
- Use a risk table covering security, privacy, functional reliability, account/terms, and emergency-service consequences.

This workflow was validated against an X Article whose short post pointed to an Article ID, a removed GitHub repository with community mirrors, remote Shadowrocket scripts, and shared iCloud Shortcuts.