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
open "$app"
sleep 45
screencapture -x first-screen.png
pgrep -x currentai-desktop >/dev/null || { echo "::error::the app is not running"; exit 1; }
cat > "$RUNNER_TEMP/words.swift" <<'SWIFT'
import AppKit
import Vision
let picture = NSImage(contentsOfFile: CommandLine.arguments[1])!.cgImage(forProposedRect: nil, context: nil, hints: nil)!
let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
try VNImageRequestHandler(cgImage: picture).perform([request])
for line in request.results ?? [] { print(line.topCandidates(1)[0].string) }
SWIFT
swift "$RUNNER_TEMP/words.swift" first-screen.png | tee words.txt
wrong=0
grep -qF "$name" words.txt || { echo "::error::the screen doesn't show the name"; wrong=1; }
grep -qi "organisation.s address" words.txt || { echo "::error::the first screen doesn't ask for the organisation's address"; wrong=1; }
if grep -qi thunderbolt words.txt; then echo "::error::the screen says Thunderbolt"; wrong=1; fi
grep -h "Thunderbolt" "$app/Contents/Info.plist" && { echo "::error::Info.plist says Thunderbolt"; wrong=1; }
[ "$wrong" = 0 ] && echo PASS
exit "$wrong"
