#!/bin/sh
# 4軸 sim (mm 単位) を日本語化した AXIS (axis-ja) と半径版ツールエディタで起動する。
# 前回の起動が残っていれば、この sim の関連プロセスだけ止めてから起動する
# (「LinuxCNC is still running」のダイアログを出さないため)。
# システムの AXIS や ~/linuxcnc/configs は変更しない。
cd "$(dirname "$0")/sim-4axis-radius" || exit 1
INI="$(pwd)/axis_4axis.ini"

if pgrep -f "$INI" >/dev/null 2>&1 || [ -e /tmp/linuxcnc.lock ]; then
    echo "前回の LinuxCNC を止めています..."
    pkill -f "$INI" 2>/dev/null
    i=0
    while pgrep -f "$INI" >/dev/null 2>&1 && [ $i -lt 20 ]; do sleep 0.5; i=$((i+1)); done
    pkill -9 -f "$INI" 2>/dev/null
    pkill -f "show_errors.tcl /tmp/linuxcnc" 2>/dev/null
    rm -f /tmp/linuxcnc.lock
fi

LANG=ja_JP.UTF-8 exec linuxcnc "$INI"
