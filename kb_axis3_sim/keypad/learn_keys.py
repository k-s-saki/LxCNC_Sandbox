#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""キーパッドの割り当てを学習して keymap.ini を作る。

案内に従ってキーを1つずつ押す / ダイヤルを1クリック回す。
押し込みが無いダイヤルなどは Enter で飛ばせる。LinuxCNC は止めた状態で実行すること
(kbpad がキーパッドを掴んでいると読めない)。
使い方: python3 learn_keys.py [keymap.ini の出力先]
"""
import os
import select
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kbpad_common as kc  # noqa: E402

out_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "keymap.ini")

fds = kc.open_devices(grab=True)
if not fds:
    sys.exit("キーパッドが見つからないか、読み取り権限がありません。\n"
             "install-udev-rule.sh を実行したか、LinuxCNC が止まっているか確認してください。")
print("読み取り中:", ", ".join(fds.values()))
print("案内の操作をしてください。無い操作は Enter で飛ばします。Ctrl+C で中断 (保存しません)。\n")


def drain(seconds):
    """ダイヤルの余分なイベントやキーを離すイベントを捨てる"""
    end = time.time() + seconds
    while True:
        rest = end - time.time()
        if rest <= 0:
            return
        r, _, _ = select.select(list(fds), [], [], rest)
        for fd in r:
            kc.read_events(fd)


assigned = {}  # イベント文字列 -> 機能名
result = []    # (機能名, イベント文字列)
try:
    for func, prompt in kc.FUNCTIONS:
        while True:
            print("  %-13s %s ... " % (func, prompt % ()), end="", flush=True)
            got = None
            while got is None:
                r, _, _ = select.select(list(fds) + [sys.stdin], [], [])
                if sys.stdin in r:
                    sys.stdin.readline()
                    got = ""
                    break
                for fd in r:
                    for t, c, v in kc.read_events(fd):
                        e = kc.event_id(t, c, v)
                        if e and e[1]:
                            got = e[0]
                            break
                    if got:
                        break
            drain(0.6)
            if got == "":
                print("(なし)")
                result.append((func, ""))
                break
            if got in assigned:
                print("%s  ← すでに「%s」に使われています。別のコードを送るよう設定されているか確認して、もう一度。"
                      % (got, assigned[got]))
                continue
            print(got)
            assigned[got] = func
            result.append((func, got))
            break
except KeyboardInterrupt:
    sys.exit("\n中断しました。保存していません。")

with open(out_path, "w", encoding="utf-8") as f:
    f.write("# KB AXIS3 SIM キーパッド割り当て (learn_keys.py が生成)\n")
    f.write("# 機能名 = キーパッドが送るコード。空欄は未使用。手で直してもよい。\n[KEYMAP]\n")
    for func, ev in result:
        f.write("%s = %s\n" % (func, ev))
print("\n保存しました:", out_path)
