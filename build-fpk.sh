#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
out="${1:-../feilefinance-1.0.2.fpk}"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
# Stage runtime only. Do not include source docs, tests or any local database.
tar --format=ustar --owner=0 --group=0 --numeric-owner -czf "$tmp/app.tgz" -C app server www ui
cp -a cmd config ICON.PNG ICON_256.PNG "$tmp/"
sed '/^[[:space:]]*checksum[[:space:]]*=/d' manifest > "$tmp/manifest"
printf 'checksum=%s\n' "$(md5sum "$tmp/app.tgz" | cut -d' ' -f1)" >> "$tmp/manifest"
tar --format=ustar --owner=0 --group=0 --numeric-owner -czf "$out" -C "$tmp" app.tgz cmd config ICON.PNG ICON_256.PNG manifest
