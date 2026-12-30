#!/usr/bin/env bash
# What macOS says the first time someone opens the app from a downloaded file: the words that the README's steps for a Mac have
# to match. After check-macos.sh, whose mac_screen it uses. It opens a second copy, marked the way Safari marks a download.
#   ./mac-first-open.sh <the .dmg> <name>
set -euo pipefail
dmg=$1 name=$2 copy="$HOME/Applications/$2.app"
mkdir -p shots "$HOME/Applications"
spctl --status || sudo spctl --global-enable || true # a runner may have the check for downloaded apps off
spctl --status || { echo "::error::macOS doesn't check downloaded apps here, so this shows nothing"; exit 1; }
hdiutil attach -quiet -nobrowse -mountpoint "$RUNNER_TEMP/dmg" "$dmg"
cp -R "$RUNNER_TEMP/dmg/$name.app" "$copy"
hdiutil detach -quiet "$RUNNER_TEMP/dmg"
xattr -r -w com.apple.quarantine "0083;$(printf %x "$(date +%s)");Safari;$(uuidgen)" "$copy"
open -n "$copy" || true
for _ in 1 2 3 4 5 6; do
  sleep 5
  screencapture -x shots/first-open.png
  ./mac_screen read shots/first-open.png | cut -f3 > first-open.txt
  if grep -qiE "not opened|damaged|verify|downloaded from the internet" first-open.txt; then break; fi
done
cat first-open.txt
if grep -qi damaged first-open.txt; then echo "::error::macOS calls the app damaged: then there is no Open Anyway"; exit 1; fi
grep -qiE "not opened|verify" first-open.txt || { echo "::error::macOS didn't stop the app, or in words this doesn't know"; exit 1; }
echo "PASS: macOS stops the app the first time, in the words above"
