#!/bin/sh
# KB AXIS3 SIM: 3軸 sim (sim-3axis-radius の複製, 日本語化 AXIS) を起動する。
# 元の start-3axis-ja.sh / sim-3axis-radius は変更しない。
# 前回の起動が残っていれば、この sim の関連プロセスだけ止めてから起動する。
cd "$(dirname "$0")/kb_axis3_sim" || exit 1
INI="$(pwd)/axis_3axis.ini"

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
