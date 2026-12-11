#!/bin/sh
# SPDX-License-Identifier: LGPL-2.1-or-later
set -eu
test "$#" -ge 3 || { echo 'usage: build.sh SOURCE NEW_BUILD_DIR debug|release|sanitized' >&2; exit 2; }
src=$(realpath "$1")
build=$2
mode=$3
test ! -e "$build" || { echo 'Build directory already exists' >&2; exit 1; }
case "$mode" in
  debug|release) meson setup "$build" "$src" --buildtype="$mode" -Ddrivers=all -Dudev_hwdb=enabled -Dudev_rules=enabled -Dgtk-examples=false ;;
  sanitized) meson setup "$build" "$src" --buildtype=debug -Db_sanitize=address,undefined -Db_lundef=false -Ddrivers=all -Dudev_hwdb=enabled -Dudev_rules=enabled -Dgtk-examples=false ;;
  *) echo 'Unknown build mode' >&2; exit 2 ;;
esac
ninja -C "$build" -j2
meson test -C "$build" --print-errorlogs --num-processes 1 --timeout-multiplier 5
