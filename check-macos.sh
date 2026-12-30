#!/usr/bin/env bash
# Installs the built macOS app on a clean machine and opens it: the screen shows our name, and Thunderbolt's nowhere. No
# WebDriver opens a Mac app as it ships, so this reads the words off a picture of the screen, with macOS's own reader.
#   ./check-macos.sh <the .dmg> <name>
set -euo pipefail
dmg=$1 name=$2 app="/Applications/$2.app"
hdiutil attach -quiet -nobrowse -mountpoint "$RUNNER_TEMP/dmg" "$dmg"
cp -R "$RUNNER_TEMP/dmg/$name.app" /Applications/
hdiutil detach -quiet "$RUNNER_TEMP/dmg"
codesign --verify --deep --strict "$app"
codesign -d --verbose=2 "$app" 2>&1 | grep -x "Signature=adhoc"
lipo -archs "$app/Contents/MacOS/currentai-desktop"
open "$app"
sleep 45
screencapture -x first-screen.png
pgrep -x currentai-desktop >/dev/null || { echo "::error::the app is not running"; exit 1; }
swiftc -o mac_screen mac_screen.swift
./mac_screen read first-screen.png | cut -f3 | tee words.txt
wrong=0
grep -qF "$name" words.txt || { echo "::error::the screen doesn't show the name"; wrong=1; }
grep -qi "organisation.s address" words.txt || { echo "::error::the first screen doesn't ask for the organisation's address"; wrong=1; }
if grep -qi thunderbolt words.txt; then echo "::error::the screen says Thunderbolt"; wrong=1; fi
grep -h "Thunderbolt" "$app/Contents/Info.plist" && { echo "::error::Info.plist says Thunderbolt"; wrong=1; }
[ "$wrong" = 0 ] && echo PASS
exit "$wrong"
