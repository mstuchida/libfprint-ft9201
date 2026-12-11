#!/bin/sh
# SPDX-License-Identifier: LGPL-2.1-or-later
set -eu
test "$#" -eq 2 || { echo 'usage: test-synthetic.sh SOURCE BUILD' >&2; exit 2; }
src=$(realpath "$1"); build=$(realpath "$2")
repo=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
extra=''
case "$build" in *sanitized*) extra='-fsanitize=address,undefined -fno-omit-frame-pointer' ;; esac
# Deliberate word splitting for compiler and pkg-config argument lists.
cc -g -O1 -ffunction-sections -fdata-sections $extra \
  -I"$src" -I"$src/libfprint" -I"$src/libfprint/drivers" \
  -I"$src/libfprint/tod" -I"$build" -I"$build/libfprint" -I"$build/libfprint/tod" \
  $(pkg-config --cflags glib-2.0 gio-2.0 gusb gudev-1.0 pixman-1) \
  "$repo/tests/synthetic-driver.c" -Wl,--gc-sections \
  -L"$build/libfprint" -L"$build/libfprint/tod" \
  -Wl,-rpath,"$build/libfprint" -Wl,-rpath,"$build/libfprint/tod" \
  -lfprint-2 -lfprint-2-tod \
  $(pkg-config --libs glib-2.0 gio-2.0 gusb gudev-1.0 pixman-1) -lm \
  -o "$build/synthetic-driver"
env -u FT9201_MATCH_THRESHOLD "$build/synthetic-driver"
env -u FT9201_MATCH_THRESHOLD "$build/synthetic-driver" threshold 0.08
for text in '' nan inf -1 0 1.1 invalid ' 0.08' '0.08x'; do
  FT9201_MATCH_THRESHOLD="$text" "$build/synthetic-driver" threshold 0.08
done
FT9201_MATCH_THRESHOLD=1 "$build/synthetic-driver" threshold 1
# Reproduce the pre-existing security concern; this is NOT an endorsement.
FT9201_MATCH_THRESHOLD=0.01 "$build/synthetic-driver" threshold 0.01
echo 'Synthetic tests and 12 threshold subprocess cases completed'
