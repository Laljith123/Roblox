#!/bin/bash
# usage: release.sh TAG OUTDIR VOICES RUN_NUMBER
set -e
TAG=$1; OUT=$2; VOICES=$3; RUN=$4
NOTES="Whistle Town ($TAG): narrated giant-mystery short, full HD 1080x1920, 24 fps, $VOICES voices. Rendered in Blender by workflow run $RUN. Also includes a 720x1280 phone copy, the voice MP3s and a contact sheet."
if gh release view "$TAG" >/dev/null 2>&1; then
  gh release upload "$TAG" "$OUT"/* --clobber
else
  gh release create "$TAG" "$OUT"/* --title "Whistle Town $TAG (full HD)" --notes "$NOTES" --target "$GITHUB_SHA"
fi
gh release view "$TAG" --json url --jq .url
