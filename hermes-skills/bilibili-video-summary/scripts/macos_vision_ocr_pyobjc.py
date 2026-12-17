#!/usr/bin/env python3
"""OCR images on macOS with Apple Vision via PyObjC.

Usage:
  python3 scripts/macos_vision_ocr_pyobjc.py frames/*.jpg > ocr_all.txt

Install deps if needed:
  python3 -m pip install --user pyobjc-framework-Vision pyobjc-framework-Quartz pyobjc-core

This is a fallback when the Swift Vision helper cannot run, e.g. Xcode license
has not been accepted. It does not require the Swift compiler, but it does
require PyObjC packages in the active Python environment.
"""
import sys
from pathlib import Path

import Quartz
import Vision
from Foundation import NSURL


def ocr_image(path: str) -> list[str]:
    url = NSURL.fileURLWithPath_(str(Path(path).resolve()))
    ci_image = Quartz.CIImage.imageWithContentsOfURL_(url)
    if ci_image is None:
        return [f"<ERROR: cannot read image {path}>"]

    results: list[str] = []

    def handler(request, error):
        if error is not None:
            results.append(f"<ERROR: {error}>")
            return
        for obs in request.results() or []:
            candidates = obs.topCandidates_(1)
            if candidates and len(candidates) > 0:
                text = str(candidates[0].string()).strip()
                if text:
                    results.append(text)

    req = Vision.VNRecognizeTextRequest.alloc().initWithCompletionHandler_(handler)
    req.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
    req.setUsesLanguageCorrection_(True)
    try:
        req.setRecognitionLanguages_(["zh-Hans", "zh-Hant", "en-US"])
    except Exception:
        pass

    request_handler = Vision.VNImageRequestHandler.alloc().initWithCIImage_options_(ci_image, None)
    ok, err = request_handler.performRequests_error_([req], None)
    if not ok:
        return [f"<ERROR: {err}>"]
    return results


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: macos_vision_ocr_pyobjc.py image1.jpg [image2.jpg ...]", file=sys.stderr)
        return 2
    for path in sys.argv[1:]:
        lines = ocr_image(path)
        if lines:
            print(f"### {path}")
            for line in lines:
                print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
