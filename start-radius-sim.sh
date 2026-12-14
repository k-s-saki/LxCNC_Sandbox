#!/bin/sh
# Start LinuxCNC sim (AXIS) with the radius tool editor. Uses a copied config only.
cd "$(dirname "$0")" || exit 1
LANG=ja_JP.UTF-8 exec linuxcnc "$(pwd)/sim-radius/axis.ini"
