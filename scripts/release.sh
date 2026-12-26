#!/bin/sh
# Tags and releases the version in packages/core/package.blood, unless it has a tag already. CI runs it.
#   scripts/release.sh notes     only shows the notes
set -eu
cd "$(dirname "$0")/.."

version=$(sed -n 's/^ *version: "\(.*\)"$/\1/p' packages/core/package.blood)
[ -n "$version" ] || { echo "packages/core/package.blood has no version" >&2; exit 1; }
for package in packages/*/package.blood; do
    grep -q "^ *version: \"$version\"$" "$package" || { echo "$package does not have version $version" >&2; exit 1; }
done

# The section of the documentation that leads to this version, with links that work outside of it.
site=https://anything-that-has-blood.github.io/bloodline
notes=$(awk -v to=" to ${version%.*}" '/^## /{ on = substr($0, length($0) - length(to) + 1) == to; next } on' docs/pages/upgrading.md |
    sed -E "s#\]\(([a-z]+[)\#])#](${site}/\1#g")
if [ "${1:-}" = notes ]; then echo "$notes"; exit; fi

# Asks for the tag alone: a failure of the network must not look like a missing tag.
tags=$(git ls-remote --tags origin "refs/tags/v$version")
if [ -n "$tags" ]; then echo "v$version is released already"; exit; fi
gh release create "v$version" --target "$(git rev-parse HEAD)" --title "Bloodline $version" --notes "$notes" --generate-notes
