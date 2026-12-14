# -*- coding: utf-8 -*-
# KB AXIS3 SIM 専用の AXIS USER_COMMAND_FILE。
# 共用の axis_user_commands.py (WCS ダイアログ / Gコード編集) をそのまま読み込み、
# キーパッド用の axisui ピンと表示を足す。共用ファイルは変更しない。
#   axisui.kb-reload      (bit in)   立ち上がりで プログラム再読込
#   axisui.kb-view-reset  (bit in)   立ち上がりで 表示リセット (透視図にして全体表示)
#   axisui.kb-jog-scale   (float in) ハンドル送り量 (ツールバーに表示)
#   axisui.kb-connected   (bit in)   キーパッド接続状態 (ツールバーに表示)
import os as _kb_os

_kb_rc = globals().get("rcfile") or ""
# 先に読み込む既存の USER_COMMAND_FILE。環境変数 KB_PREV_USER_COMMAND_FILE で指定でき、
# 無指定なら saki-lxcnc の共用 axis_user_commands.py (このファイルの3階層上)。無ければ飛ばす。
_kb_shared = _kb_os.environ.get("KB_PREV_USER_COMMAND_FILE") or _kb_os.path.join(
    _kb_os.path.dirname(_kb_os.path.dirname(_kb_os.path.dirname(_kb_os.path.abspath(_kb_rc)))),
    "axis_user_commands.py")
_kb_shared = _kb_os.path.expanduser(_kb_shared)
if _kb_os.path.isfile(_kb_shared):
    with open(_kb_shared, "rb") as _kb_f:
        _kb_code = compile(_kb_f.read(), _kb_shared, "exec")
    _kb_saved_rc = rcfile
    rcfile = _kb_shared  # 共用ファイルは rcfile の場所から部品を探すので差し替えて読む
    exec(_kb_code, globals())
    rcfile = _kb_saved_rc

_kb_prev = {"reload": False, "view": False}
_kb_label = None


def user_hal_pins():
    global _kb_label
    comp.newpin("kb-reload", hal.HAL_BIT, hal.HAL_IN)
    comp.newpin("kb-view-reset", hal.HAL_BIT, hal.HAL_IN)
    comp.newpin("kb-jog-scale", hal.HAL_FLOAT, hal.HAL_IN)
    comp.newpin("kb-connected", hal.HAL_BIT, hal.HAL_IN)
    try:
        _kb_label = Tkinter.Label(root_window.nametowidget(".toolbar"), text="", padx=8)
        _kb_label.pack(side="left")
    except Exception as e:  # noqa: BLE001
        print("axis_kb_commands: ツールバー表示の追加に失敗: %r" % (e,), file=sys.stderr)


def user_live_update():
    r, v = bool(comp["kb-reload"]), bool(comp["kb-view-reset"])
    if r and not _kb_prev["reload"] and not running():
        commands.reload_file()
    if v and not _kb_prev["view"]:
        commands.set_view_p()
    _kb_prev["reload"], _kb_prev["view"] = r, v
    if _kb_label is not None:
        if comp["kb-connected"]:
            t = "キーパッド: ハンドル %g mm" % comp["kb-jog-scale"]
        else:
            t = "キーパッド: 未接続"
        if _kb_label.cget("text") != t:
            _kb_label.configure(text=t)
