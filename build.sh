#!/usr/bin/env bash
# Builds the app from a folder prepare.sh made, for the computer it runs on: Linux, Windows or macOS.
#   UPDATE_URL=<address of latest.json> ./build.sh <folder> <version> <public key file>
# The names below are fixed for good: the installed package, the program and the folder with people's chats are called
# after them, so changing one leaves everyone with a second, empty app. The name people see is brand/name.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
version=$2 key=$(base64 < "$3" | tr -d '\r\n') name=$(cat "$here/brand/name")
cd "$1"
# product: what the installed app is called. On Windows and macOS people see it, in the Start menu and in Applications.
case $(uname -s) in
  Linux) base=tauri.linux.conf.json product=currentai-desktop targets='["deb","appimage"]' cpu=x86-64 ;;
  Darwin) base=tauri.macos.conf.json product=$name targets='["app","dmg"]' cpu=apple-m1 ;;
  *) base=tauri.conf.json product=$name targets='["nsis"]' cpu=x86-64
     export RUSTC_WRAPPER='' ;; # upstream's is a shell script, which Windows can't start
esac
jq --arg version "$version" --arg key "$key" --arg url "$UPDATE_URL" --arg name "$name" \
  --arg product "$product" --argjson targets "$targets" '
  { productName: $product, mainBinaryName: "currentai-desktop", identifier: "org.currentai.desktop",
    version: $version,
    app: { windows: (.app.windows | map(.title = $name | .preventOverflow = true)) }, # 1400 by 1000 hides the message box on a small screen
    bundle: { targets: $targets, createUpdaterArtifacts: false, publisher: "Current AI",
              shortDescription: $name, longDescription: "An AI assistant for organisations. It is a changed build of Thunderbolt.",
              macOS: { signingIdentity: "-" }, # no certificate, but a Mac needs some signature
              linux: { deb: { desktopTemplate: "our.desktop" } } },
    plugins: { updater: { pubkey: $key, endpoints: [$url], requireSignedVersion: true,
                          dangerousInsecureTransportProtocol: ($url | startswith("http://")) } } }
  ' "src-tauri/$base" > our-tauri.json
bun install --frozen-lockfile
bun "$here/translate.ts" # a text a patch adds shows as a code until the language files have it
bun tauri icon src-tauri/our-icon.svg >/dev/null
cp src-tauri/icons/32x32.png public/favicon-32x32.png
cp src-tauri/icons/icon.ico public/favicon.ico
cp src-tauri/icons/128x128@2x.png public/apple-touch-icon.png
cp src-tauri/icons/128x128@2x.png public/email-logo.png
# Upstream's settings build for the very processor of the build machine, and such an app dies at once on an older one.
export RUSTFLAGS="-C target-cpu=$cpu"
CARGO_INCREMENTAL=0 NO_STRIP=true bun tauri build --config our-tauri.json
