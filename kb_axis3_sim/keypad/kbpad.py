#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kbpad: キーパッド (SDINNOVATION SIDE-KEYBOARD / Koolertron 4x4+ダイヤル3) の HAL ユーザー空間コンポーネント。

使い方 (HAL): loadusr -Wn kbpad python3 kbpad.py keymap.ini [ハンドル送り量の候補...]

出力ピン
  kbpad.<機能名>          bit  キーを押している間 1 (短い押下でも最低 MIN_PULSE 秒は 1)
  kbpad.run / kbpad.resume  bit  cycle-start を、停止中なら run、一時停止中なら resume に振り分け
  kbpad.block-delete-on / -off  bit  block-delete キーで ブロックスキップ を切り替え
  kbpad.dialN-counts      s32  ダイヤルN の累積クリック数 (右 +1 / 左 -1)
  kbpad.jog-scale         float ハンドル送り量 [mm/クリック]。dial3-press で候補を順に切替
  kbpad.connected         bit  キーパッドを開けているか
入力ピン
  kbpad.is-paused         bit  ← halui.program.is-paused
  kbpad.block-delete-is-on bit ← halui.program.block-delete.is-on
"""
import os
import select
import sys
import time

import hal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kbpad_common as kc  # noqa: E402

MIN_PULSE = 0.08   # halui は約 0.1 秒周期で読むことがあるので短すぎないように
RESCAN = 2.0       # キーパッドが外れていたら探し直す間隔

keymap_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "keymap.ini")
# halcmd が INI 値を1引数にまとめることがあるので空白/カンマで分け直す
jog_scales = [float(x) for x in " ".join(sys.argv[2:]).replace(",", " ").replace('"', " ").split()] or [0.01, 0.1, 1.0]
keymap = kc.load_keymap(keymap_path)

c = hal.component("kbpad")
BUTTONS = [f for f in kc.FUNCTION_NAMES if not (f.startswith("dial") and not f.endswith("press"))]
for f in BUTTONS:
    c.newpin(f, hal.HAL_BIT, hal.HAL_OUT)
for p in ("run", "resume", "block-delete-on", "block-delete-off", "connected"):
    c.newpin(p, hal.HAL_BIT, hal.HAL_OUT)
for n in (1, 2, 3):
    c.newpin("dial%d-counts" % n, hal.HAL_S32, hal.HAL_OUT)
c.newpin("jog-scale", hal.HAL_FLOAT, hal.HAL_OUT)
c.newpin("is-paused", hal.HAL_BIT, hal.HAL_IN)
c.newpin("block-delete-is-on", hal.HAL_BIT, hal.HAL_IN)
jog_index = min(1, len(jog_scales) - 1)
c["jog-scale"] = jog_scales[jog_index]
c.ready()
if not keymap:
    print("kbpad: %s に割り当てがありません。learn_keys.py を実行してください。" % keymap_path,
          file=sys.stderr)

held = set()        # 押下中の機能
release_at = {}     # 機能 -> この時刻まで 1 を保つ
derived = {}        # 派生ピン -> この時刻まで 1
fds = {}
next_scan = 0.0


def press(func, now):
    global jog_index
    if func.startswith("dial") and not func.endswith("press"):
        n = "dial%s-counts" % func[4]
        c[n] = c[n] + (1 if func.endswith("up") else -1)
        return
    held.add(func)
    release_at[func] = now + MIN_PULSE
    if func == "cycle-start":
        derived["resume" if c["is-paused"] else "run"] = now + MIN_PULSE
    elif func == "block-delete":
        derived["block-delete-off" if c["block-delete-is-on"] else "block-delete-on"] = now + MIN_PULSE
    elif func == "dial3-press":
        jog_index = (jog_index + 1) % len(jog_scales)
        c["jog-scale"] = jog_scales[jog_index]


try:
    while True:
        now = time.time()
        if not fds and now >= next_scan:
            fds = kc.open_devices(grab=True)
            next_scan = now + RESCAN
        c["connected"] = bool(fds)
        r = []
        if fds:
            r, _, _ = select.select(list(fds), [], [], 0.01)
        else:
            time.sleep(0.05)
        now = time.time()
        for fd in r:
            try:
                events = kc.read_events(fd)
            except OSError:  # 抜かれた
                for f in list(fds):
                    os.close(f)
                fds, held = {}, set()
                break
            for t, code, v in events:
                e = kc.event_id(t, code, v)
                if not e or e[0] not in keymap:
                    continue
                func = keymap[e[0]]
                if e[1]:
                    press(func, now)
                else:
                    held.discard(func)
        for f in BUTTONS:
            c[f] = f in held or release_at.get(f, 0) > now
        for p in ("run", "resume", "block-delete-on", "block-delete-off"):
            c[p] = derived.get(p, 0) > now
except KeyboardInterrupt:
    pass
