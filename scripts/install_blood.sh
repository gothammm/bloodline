#!/bin/sh
# Installs the pinned Blood toolchain on a Linux x86-64 CI runner.
set -eu
version=0.0.23
# The install script at that version's tag, and the archive it downloads.
installer_sha256=efcfc001edd1fe2ca77705a0efbed7b780ce7efc7516ed6d64ec13699e1c6fc3
archive_sha256=22bc7b4896607dfc0d69dab91db54416b94367b81646e77d12054f682866ec9a

cd "$RUNNER_TEMP"
curl -fsSLO --retry 5 --retry-all-errors "https://github.com/anomalyco/blood/raw/v$version/tools/install/install.sh"
echo "$installer_sha256  install.sh" | sha256sum -c -
# The script checks the archive against the release's SHA256SUMS.txt.
sh install.sh --version "$version"
# It records the checksum of what it installed. Compare that with the one pinned here.
test "$(cat "$HOME/.blood/toolchains/v$version/.archive-sha256")" = "$archive_sha256"
echo "$HOME/.blood/bin" >> "$GITHUB_PATH"
