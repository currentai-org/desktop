#!/usr/bin/env bash
# What macOS says the first time someone opens the app from a downloaded file: the words that the README's steps for a Mac have
# to match. After check-macos.sh, whose mac_screen it uses. It opens a second copy, marked the way Safari marks a download.
# Then it takes pictures of the way on: Open Anyway in System Settings, and what macOS asks after it. There it stops.
#   ./mac-first-open.sh <the .dmg> <name>
set -euo pipefail
dmg=$1 name=$2 copy="$HOME/Applications/$2.app" said=first-open.txt before="" words="" opening=""
trap '[ -z "$opening" ] || kill "$opening" 2>/dev/null || true; pkill -f "$copy/" || true' EXIT
mkdir -p shots "$HOME/Applications"
spctl --status || sudo spctl --global-enable || true # a runner may have the check for downloaded apps off
spctl --status || { echo "::error::macOS doesn't check downloaded apps here, so this shows nothing"; exit 1; }
pkill -x currentai-desktop || true # the copy that ran before, and the browser: only macOS's own words are to be on the screen
pkill -x Safari || true
hdiutil attach -quiet -nobrowse -mountpoint "$RUNNER_TEMP/dmg" "$dmg"
cp -R "$RUNNER_TEMP/dmg/$name.app" "$copy"
hdiutil detach -quiet "$RUNNER_TEMP/dmg"
xattr -r -w com.apple.quarantine "0083;$(printf %x "$(date +%s)");Safari;$(uuidgen)" "$copy"
open -n "$copy" & # it comes back only once someone has answered macOS
opening=$!
found=""
while [ "$SECONDS" -lt 110 ]; do
  sleep 4
  screencapture -x shots/first-open.png
  ./mac_screen read shots/first-open.png | cut -f3 > "$said"
  words=$(cat "$said")
  if [ "$words" != "$before" ]; then printf 'The screen after %s s:\n%s\n' "$SECONDS" "$words"; fi
  before=$words
  if grep -qiE "not opened|damaged|verify|downloaded from the internet" "$said"; then found=1; break; fi
done
echo "The app's processes (state, processor time used, age):"
pgrep -f "$copy/" | while read -r process; do ps -o pid=,stat=,time=,etime= -p "$process"; done || true
if kill -0 "$opening" 2>/dev/null; then echo "open still waits"; else echo "open has come back"; fi
[ -n "$found" ] || { echo "::error::macOS said nothing this knows in $SECONDS s; the screen is above and in shots"; exit 1; }
if grep -qi damaged "$said"; then echo "::error::macOS calls the app damaged: then there is no Open Anyway"; exit 1; fi
grep -qiE "not opened|verify" "$said" || { echo "::error::macOS only asks, and doesn't stop the app: the README's steps are for a stop"; exit 1; }
echo "PASS: macOS stops the app the first time, in the words above"

place() { # place <words> [scroll]: where that line stands on the screen, across and down
  for _ in {1..10}; do
    screencapture -x shots/now.png
    at=$(./mac_screen read shots/now.png | awk -F'\t' -v words="$1" '$3 == words { print $1, $2; exit }')
    [ -z "$at" ] || { echo "$at"; return; }
    [ -z "${2:-}" ] || ./mac_screen scroll 640 500 # the button is near the bottom
    sleep 3
  done
  echo "::error::no \"$1\" on the screen, which reads:" >&2
  ./mac_screen read shots/now.png | cut -f3 >&2
  return 1
}
spot=$(place Done)
./mac_screen click "${spot% *}" "${spot#* }"
open "x-apple.systempreferences:com.apple.settings.PrivacySecurity.extension?Security"
sleep 10
screencapture -x shots/privacy-and-security.png
spot=$(place "Open Anyway" scroll)
cp shots/now.png shots/open-anyway.png
./mac_screen click "${spot% *}" "${spot#* }"
sleep 6
screencapture -x shots/open-anyway-asks.png
echo "After Open Anyway the screen reads:"
./mac_screen read shots/open-anyway-asks.png | cut -f3
