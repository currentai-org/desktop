#!/usr/bin/env bash
# Puts Thunderbolt's source for one release in a new folder, ready to build as our app: without admin/, which has no
# licence, with patches/ applied in order, and with the name and icon from brand/.
#   APP_REPO=<owner>/<repository> ./prepare.sh v0.1.182 <new folder>
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd) tag=$1 dir=$2 repo=${APP_REPO:?}
name=$(cat "$here/brand/name")
[[ $name =~ ^[A-Za-z0-9][A-Za-z0-9\ -]{0,38}$ ]] || { echo "brand/name: letters, digits, spaces and hyphens only"; exit 1; }
git clone -q --depth 1 -c advice.detachedHead=false --branch "$tag" https://github.com/thunderbird/thunderbolt "$dir"
cd "$dir"
rm -r admin

failed=0
for p in "$here"/patches/*.patch; do
  if git apply "$p"; then echo "applied $(basename "$p")"
  else echo "::error title=A patch no longer applies::$(basename "$p") doesn't apply to Thunderbolt $tag"; failed=1; fi
done
[ "$failed" = 0 ] || exit 1
grep -rlE "@APP_(NAME|REPO)@" index.html src src-tauri/src | xargs sed -i "s|@APP_NAME@|$name|g; s|@APP_REPO@|$repo|g"

# The package takes its maintainer from here. It has to be us: Thunderbolt's author should get no mail about this app.
sed -i 's|^authors = .*|authors = ["Current AI"]|' src-tauri/Cargo.toml

# The page the browser ends on after a sign-in.
sed -i "s|Thunderbolt|$name|g; s|Authentication Complete|You're signed in|" src-tauri/src/oauth_complete.html

# macOS shows these two when the app first asks for the microphone or the camera.
sed -i "s|<string>Thunderbolt uses|<string>$name uses|" src-tauri/Info.plist

# The app's own texts name it in every language. Texts about Thunderbolt's command line, servers, accounts and
# search keep its name: those are still Thunderbolt's.
NAME=$name perl -i -pe '
  if (/^msgid /) { $id = 1; $keep = 0 } elsif (/^msgstr/) { $id = 0 }
  $keep ||= /Thunderbolt(?: (?:CLI|Pro|server|account|sign-in|from the command)|.{1,3}s confidential enclave)|"(?:Open|Use) Thunderbolt"/ if $id;
  s/Thunderbolt/$ENV{NAME}/g if !$id && !$keep && !/^#/' src/locales/*/messages.po

cp "$here/brand/icon.svg" src/assets/logo.svg
cp "$here/brand/icon.svg" public/favicon.svg
cp "$here/brand/icon.svg" src-tauri/our-icon.svg
printf '%s\n' '[Desktop Entry]' 'Type=Application' 'Categories=Utility;' 'Exec={{exec}}' 'StartupWMClass={{exec}}' \
  'Icon={{icon}}' "Name=$name" 'Terminal=false' > src-tauri/our.desktop
