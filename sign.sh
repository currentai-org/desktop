#!/usr/bin/env bash
# Signs the three packages in a folder and writes the latest.json that installed apps read. The signature names the
# version too, so an old package can't be passed off as a newer one.
#   ./sign.sh <folder> <version> <secret key file> <address the folder's files will have>
set -euo pipefail
version=$2 key=$(realpath "$3") url=$4
cd "$1"
sign() { # sign <file>: the signature as the updater wants it
  minisign -S -W -s "$key" -m "$1" -x "$1.sig" -t "$(printf 'timestamp:%s\tfile:%s\tversion:%s' "$(date +%s)" "$1" "$version")" >&2
  base64 -w0 "$1.sig"
}
deb=currentai-desktop.deb appimage=currentai-desktop.AppImage windows=currentai-desktop-setup.exe
deb_sig=$(sign $deb)
appimage_sig=$(sign $appimage)
windows_sig=$(sign $windows)
jq -n --arg version "$version" --arg url "$url" --arg deb "$deb" --arg deb_sig "$deb_sig" \
  --arg appimage "$appimage" --arg appimage_sig "$appimage_sig" \
  --arg windows "$windows" --arg windows_sig "$windows_sig" '
  { version: $version, platforms: {
      "linux-x86_64-deb": { url: "\($url)/\($deb)", signature: $deb_sig },
      "linux-x86_64-appimage": { url: "\($url)/\($appimage)", signature: $appimage_sig },
      "windows-x86_64": { url: "\($url)/\($windows)", signature: $windows_sig } } }' > latest.json
