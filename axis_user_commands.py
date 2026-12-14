# -*- coding: utf-8 -*-
# axis_user_commands.py -- AXIS の USER_COMMAND_FILE は 1 つしか指定できないため、
# wcs_dialog.py と gcode-editor/gcode_editor.py を同じ名前空間にまとめて読み込む。
# 両方とも AXIS の globals (root_window など) を使うので、exec で同じ globals に流し込む。
import os

# AXIS は USER_COMMAND_FILE を exec するので __file__ は AXIS 本体を指す。
# そのため AXIS が持つ rcfile (この読み込むファイル自身のパス) から場所を決める。
_rc = globals().get("rcfile") or ""
_here = os.path.dirname(os.path.abspath(_rc)) if _rc else os.path.expanduser("~/LxCNC_Sandbox")
for _name in ("wcs_dialog.py", os.path.join("gcode-editor", "gcode_editor.py")):
    _path = os.path.join(_here, _name)
    with open(_path, "rb") as _f:
        exec(compile(_f.read(), _path, "exec"), globals())

# gcode_editor.py のメニュー登録 (_gc_install_ui) は AXIS 上で「Gコード」メニューが出なかったため、
# wcs_dialog.py と同じ Tk の呼び方でここから登録する。ショートカット Ctrl+Alt+E は gcode_editor.py が登録済み。
import sys as _sys
try:
    _tk = root_window.tk
    if _tk.getint(_tk.call("winfo", "exists", ".menu.gcode")) == 0:
        _cb = root_window.register(lambda *_a: open_gcode_editor(root_window))
        _tk.call("menu", ".menu.gcode", "-tearoff", 0)
        _tk.call(".menu.gcode", "add", "command", "-label", "Gコードを編集...", "-command", _cb)
        _tk.call(".menu", "add", "cascade", "-label", "Gコード", "-menu", ".menu.gcode")
except Exception as _e:  # noqa: BLE001 - 失敗理由を端末に出す
    print("axis_user_commands: Gコードメニューの登録に失敗: %r" % (_e,), file=_sys.stderr)
