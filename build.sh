#!/usr/bin/env bash
# Builds the Linux app from a folder prepare.sh made.
#   UPDATE_URL=<address of latest.json> ./build.sh <folder> <version> <public key file>
# The names below are fixed for good: the installed package, the program and the folder with people's chats are called
# after them, so changing one leaves everyone with a second, empty app. The name people see is brand/name.
set -euo pipefail
version=$2 key=$(base64 -w0 "$3") name=$(cat "$(dirname "$0")/brand/name")
cd "$1"
jq --arg version "$version" --arg key "$key" --arg url "$UPDATE_URL" --arg name "$name" '
  { productName: "currentai-desktop", mainBinaryName: "currentai-desktop", identifier: "org.currentai.desktop",
    version: $version,
    app: { windows: (.app.windows | map(.title = $name)) },
    bundle: { targets: ["deb", "appimage"], createUpdaterArtifacts: false, publisher: "Current AI",
              shortDescription: $name, longDescription: "An AI assistant for organisations. It is a changed build of Thunderbolt.",
              linux: { deb: { desktopTemplate: "our.desktop" } } },
    plugins: { updater: { pubkey: $key, endpoints: [$url], requireSignedVersion: true,
                          dangerousInsecureTransportProtocol: ($url | startswith("http://")) } } }
  ' src-tauri/tauri.linux.conf.json > our-tauri.json
bun install --frozen-lockfile
bun lingui extract >/dev/null # a text a patch adds shows as a code until the language files have it
bun tauri icon src-tauri/our-icon.svg >/dev/null
cp src-tauri/icons/32x32.png public/favicon-32x32.png
cp src-tauri/icons/icon.ico public/favicon.ico
cp src-tauri/icons/128x128@2x.png public/apple-touch-icon.png
cp src-tauri/icons/128x128@2x.png public/email-logo.png
# Upstream's settings build for the very processor of the build machine, and such an app dies at once on an older one.
export RUSTFLAGS='-C target-cpu=x86-64'
CARGO_INCREMENTAL=0 NO_STRIP=true bun tauri build --config our-tauri.json
