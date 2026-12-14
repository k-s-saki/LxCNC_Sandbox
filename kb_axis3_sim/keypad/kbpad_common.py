# -*- coding: utf-8 -*-
"""KB AXIS3 SIM キーパッド (SDINNOVATION SIDE-KEYBOARD / Koolertron 4x4+ダイヤル3) 共通部分。

/dev/input/event* を直接読む。python3-evdev は入っていないので struct で input_event を解く。
"""
import fcntl
import glob
import os
import struct

DEVICE_GLOB = "/dev/input/by-id/*SIDE-KEYBOARD*event*"
EVIOCGRAB = 0x40044590
EV_FMT = "llHHi"
EV_SIZE = struct.calcsize(EV_FMT)
EV_KEY, EV_REL = 1, 2
# 高分解能ホイールは通常のホイールと二重に来るので無視する
REL_IGNORE = {11, 12}  # REL_WHEEL_HI_RES, REL_HWHEEL_HI_RES

# (機能名, 案内文) 4x4 は物理配置の行ごと、左から順。
FUNCTIONS = [
    ("cycle-start", "1行目 左から1番目: サイクルスタート (一時停止中は再開)"),
    ("pause",       "1行目 左から2番目: 一時停止"),
    ("stop",        "1行目 左から3番目: 停止"),
    ("estop",       "1行目 左から4番目: 非常停止"),
    ("home-all",    "2行目 左から1番目: 全軸原点復帰"),
    ("select-x",    "2行目 左から2番目: 軸選択 X"),
    ("select-y",    "2行目 左から3番目: 軸選択 Y"),
    ("select-z",    "2行目 左から4番目: 軸選択 Z"),
    ("mdi",         "3行目 左から1番目: MDI"),
    ("reload",      "3行目 左から2番目: プログラム再読込"),
    ("view-reset",  "3行目 左から3番目: 表示リセット"),
    ("block-delete", "3行目 左から4番目: ブロックスキップ (切替)"),
    ("spare1",      "4行目 左から1番目: 予備1"),
    ("spare2",      "4行目 左から2番目: 予備2"),
    ("spare3",      "4行目 左から3番目: 予備3"),
    ("spare4",      "4行目 左から4番目: 予備4"),
    ("dial1-up",    "ダイヤル1 (送り速度) を 増やす方向(右) に 1クリック 回す"),
    ("dial1-down",  "ダイヤル1 (送り速度) を 減らす方向(左) に 1クリック 回す"),
    ("dial1-press", "ダイヤル1 を 押し込む (送り速度 100%%に戻す)"),
    ("dial2-up",    "ダイヤル2 (スピンドル速度) を 増やす方向(右) に 1クリック 回す"),
    ("dial2-down",  "ダイヤル2 (スピンドル速度) を 減らす方向(左) に 1クリック 回す"),
    ("dial2-press", "ダイヤル2 を 押し込む (スピンドル速度 100%%に戻す)"),
    ("dial3-up",    "ダイヤル3 (ハンドル送り) を + 方向(右) に 1クリック 回す"),
    ("dial3-down",  "ダイヤル3 (ハンドル送り) を - 方向(左) に 1クリック 回す"),
    ("dial3-press", "ダイヤル3 を 押し込む (ハンドル送り量の切替)"),
]
FUNCTION_NAMES = [f for f, _ in FUNCTIONS]

_names = {}
try:
    for _line in open("/usr/include/linux/input-event-codes.h"):
        _p = _line.split()
        if len(_p) >= 3 and _p[0] == "#define" and _p[1][:4] in ("KEY_", "BTN_", "REL_"):
            try:
                _t = EV_REL if _p[1].startswith("REL_") else EV_KEY
                _names.setdefault((_t, int(_p[2], 0)), _p[1])
            except ValueError:
                pass
except OSError:
    pass


def event_id(etype, code, value):
    """イベントを keymap.ini で使う文字列にする。対象外なら None。
    キー: 押した瞬間だけ "KEY_xxx" / 離した瞬間 ("KEY_xxx", False)。
    相対軸: "REL_WHEEL+" / "REL_WHEEL-" (value の符号)。"""
    if etype == EV_KEY:
        name = _names.get((EV_KEY, code), "KEY_%d" % code)
        if value == 1:
            return name, True
        if value == 0:
            return name, False
        return None  # オートリピート (value=2) は無視
    if etype == EV_REL and code not in REL_IGNORE and value != 0:
        name = _names.get((EV_REL, code), "REL_%d" % code)
        return name + ("+" if value > 0 else "-"), True
    return None


def open_devices(grab=True):
    """キーパッドの event デバイスを全部開く。{fd: 表示名}"""
    fds = {}
    for path in sorted(glob.glob(DEVICE_GLOB)):
        try:
            fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
        except OSError:
            continue
        if grab:
            try:
                fcntl.ioctl(fd, EVIOCGRAB, 1)
            except OSError:
                pass
        fds[fd] = os.path.basename(path)
    return fds


def read_events(fd):
    """fd から読めるだけ読み、(etype, code, value) を返す。デバイスが消えたら OSError。"""
    try:
        data = os.read(fd, EV_SIZE * 64)
    except BlockingIOError:
        return []
    if not data:
        raise OSError("device closed")
    out = []
    for i in range(0, len(data) - EV_SIZE + 1, EV_SIZE):
        _, _, t, c, v = struct.unpack(EV_FMT, data[i:i + EV_SIZE])
        out.append((t, c, v))
    return out


def load_keymap(path):
    """keymap.ini の [KEYMAP] を読む。{イベント文字列: 機能名}"""
    import configparser
    cp = configparser.ConfigParser(delimiters=("=",))
    cp.optionxform = str
    cp.read(path, encoding="utf-8")
    m = {}
    if cp.has_section("KEYMAP"):
        for func, ev in cp.items("KEYMAP"):
            ev = ev.strip()
            if ev and func in FUNCTION_NAMES:
                m[ev] = func
    return m
