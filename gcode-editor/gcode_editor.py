# -*- coding: utf-8 -*-
"""
LinuxCNC Axis 用: 読み込み中の G コードを編集するモーダルなテキストエディタ。

使い方:
  INI の [DISPLAY] に USER_COMMAND_FILE を書く (wcs_dialog.py と併用する場合は README の注を参照)。
  手動モード (MANUAL) のときに Ctrl+Alt+E か、メニュー「Gコード」→「Gコードを編集...」で開く。
  保存すると、読み込み中のファイルへ書き込み、Axis の reload 処理で読み直す。

注意:
  - 名前はすべて gc_ / _gc_ で始めている。wcs_dialog.py と同じ名前空間に読み込まれても衝突しない。
  - 保存と読み直しは、機械ON・非常停止解除・プログラム停止中のときだけ行う。
  - 文字コードは読み込み時のものを保つ (UTF-8 か CP932)。改行コード (LF / CRLF) も保つ。
"""
import os
import re
import tkinter as tk
from tkinter import ttk, messagebox

import linuxcnc

GC_HOTKEY = "<Control-Alt-e>"       # 編集画面を開くキー (WCS ダイアログは Control-Alt-w)
GC_ENCODINGS = ("utf-8", "cp932")   # 読み込みを試す順 (最後に latin-1 で必ず読める)
GC_MAX_HIGHLIGHT = 2000             # 一度に色を付ける一致数の上限 (重さ対策)

_gc_stat = linuxcnc.stat()
_gc_cmd = linuxcnc.command()
_gc_editor = None


# ---------------------------------------------------------------------------
# 純粋な処理 (Tk に依存しない。単体テストしやすいように分けている)
# ---------------------------------------------------------------------------

def gc_decode(data):
    """バイト列を (文字列, エンコーディング名, 改行コード) に変換する。文字列の改行は LF に統一する。"""
    nl = "\r\n" if b"\r\n" in data else "\n"
    for enc in GC_ENCODINGS:
        try:
            text = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        enc = "latin-1"
        text = data.decode(enc)
    return text.replace("\r\n", "\n"), enc, nl


def gc_encode(text, enc, nl):
    """decode の逆。UnicodeEncodeError を送出することがある。"""
    return text.replace("\n", nl).encode(enc)


def gc_compile(pattern, match_case=False, regex=False):
    """検索語を正規表現にする。空文字なら None。不正なら ValueError。"""
    if not pattern:
        return None
    src = pattern if regex else re.escape(pattern)
    flags = re.MULTILINE | (0 if match_case else re.IGNORECASE)
    try:
        return re.compile(src, flags)
    except re.error as e:
        raise ValueError("正規表現が不正です: %s" % e)


def gc_find_spans(text, pattern, match_case=False, regex=False):
    """一致箇所の (開始, 終了) 文字位置の一覧。空の一致は含めない。"""
    rx = gc_compile(pattern, match_case, regex)
    if rx is None:
        return []
    return [(m.start(), m.end()) for m in rx.finditer(text) if m.end() > m.start()]


def gc_replace_all(text, pattern, repl, match_case=False, regex=False):
    """すべて置換する。戻り値: (新しい文字列, 置換した件数)。"""
    rx = gc_compile(pattern, match_case, regex)
    if rx is None:
        return text, 0
    count = sum(1 for m in rx.finditer(text) if m.end() > m.start())
    if count == 0:
        return text, 0

    def _sub(m):
        if m.end() == m.start():
            return m.group(0)
        if regex:
            try:
                return m.expand(repl)
            except (re.error, IndexError) as e:
                raise ValueError("置換文字列が不正です: %s" % e)
        return repl

    new, _ = rx.subn(_sub, text)
    return new, count


def gc_machine_problem():
    """編集・保存・読み直しを止める理由があれば文字列で返す。なければ None。"""
    _gc_stat.poll()
    if _gc_stat.estop:
        return "非常停止中のため保存・読み直しはできません"
    if _gc_stat.task_state != linuxcnc.STATE_ON:
        return "機械がONになっていないため保存・読み直しはできません"
    if _gc_stat.interp_state != linuxcnc.INTERP_IDLE:
        return "プログラム実行中のため保存・読み直しはできません"
    return None


def gc_reload_program(path):
    """Axis に読み直させる。Axis 内の reload_file を優先し、無ければ linuxcnc.command.program_open を使う。"""
    fn = globals().get("reload_file")
    if callable(fn):
        fn()
        return "reload_file"
    _gc_cmd.program_open(path)
    _gc_cmd.wait_complete()
    return "program_open"


# ---------------------------------------------------------------------------
# 編集画面 (Tk)
# ---------------------------------------------------------------------------

class GcodeEditor:
    def __init__(self, root, path):
        self.root = root
        self.path = path
        with open(path, "rb") as f:
            data = f.read()
        text0, self.enc, self.nl = gc_decode(data)
        self.saved_text = text0

        self.top = tk.Toplevel(root)
        self.top.title("Gコード編集 - " + os.path.basename(path))
        self.top.transient(root)
        self.top.protocol("WM_DELETE_WINDOW", self.close_request)
        self.top.bind("<Escape>", lambda e: self.close_request())
        self.top.bind("<Control-s>", lambda e: self.save())
        self.top.bind("<Control-f>", lambda e: self.find_next())

        self.find_var = tk.StringVar()
        self.repl_var = tk.StringVar()
        self.case_var = tk.BooleanVar(value=False)
        self.regex_var = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value="")

        # 検索・置換の欄
        bar = ttk.Frame(self.top, padding=(6, 6, 6, 2))
        bar.pack(fill="x")
        ttk.Label(bar, text="検索").grid(row=0, column=0, sticky="w")
        find_ent = ttk.Entry(bar, textvariable=self.find_var, width=30)
        find_ent.grid(row=0, column=1, padx=4, pady=2, sticky="we")
        find_ent.bind("<Return>", lambda e: self.find_next())
        ttk.Button(bar, text="次を検索", command=self.find_next).grid(row=0, column=2, padx=2)

        ttk.Label(bar, text="置換").grid(row=1, column=0, sticky="w")
        repl_ent = ttk.Entry(bar, textvariable=self.repl_var, width=30)
        repl_ent.grid(row=1, column=1, padx=4, pady=2, sticky="we")
        repl_ent.bind("<Return>", lambda e: self.replace_current())
        ttk.Button(bar, text="置換", command=self.replace_current).grid(row=1, column=2, padx=2)
        ttk.Button(bar, text="すべて置換", command=self.replace_all).grid(row=1, column=3, padx=2)

        opts = ttk.Frame(bar)
        opts.grid(row=2, column=1, columnspan=3, sticky="w", pady=(2, 0))
        ttk.Checkbutton(opts, text="大文字と小文字を区別", variable=self.case_var,
                        command=self._refresh_marks).pack(side="left", padx=(0, 12))
        ttk.Checkbutton(opts, text="正規表現", variable=self.regex_var,
                        command=self._refresh_marks).pack(side="left")
        bar.columnconfigure(1, weight=1)
        self.find_var.trace_add("write", lambda *a: self._refresh_marks())

        # 本文
        body = ttk.Frame(self.top, padding=(6, 2))
        body.pack(fill="both", expand=True)
        self.text = tk.Text(body, wrap="none", undo=True, font="TkFixedFont",
                            width=90, height=32)
        ysb = ttk.Scrollbar(body, orient="vertical", command=self.text.yview)
        xsb = ttk.Scrollbar(body, orient="horizontal", command=self.text.xview)
        self.text.configure(yscrollcommand=ysb.set, xscrollcommand=xsb.set)
        self.text.grid(row=0, column=0, sticky="nsew")
        ysb.grid(row=0, column=1, sticky="ns")
        xsb.grid(row=1, column=0, sticky="ew")
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1)
        self.text.insert("1.0", text0)
        self.text.edit_reset()          # 読み込み直後の内容を元に戻せないようにする
        self.text.tag_configure("match", background="#bfe6ff")    # 検索一致: 薄い水色
        self.text.tag_configure("sel", background="#8ab4f8")
        # カーソル行: 黄色。一致・選択より下の優先度にする
        self.text.tag_configure("curline", background="#fff59d")
        self.text.tag_lower("curline")
        self.text.bind("<<Modified>>", self._on_modified)
        self.text.bind("<KeyRelease>", lambda e: self._update_curline())
        self.text.bind("<ButtonRelease-1>", lambda e: self._update_curline())
        self.text.focus_set()

        # 下段: 状態表示と保存ボタン
        foot = ttk.Frame(self.top, padding=(6, 2, 6, 6))
        foot.pack(fill="x")
        ttk.Label(foot, textvariable=self.status).pack(side="left", fill="x", expand=True)
        ttk.Button(foot, text="閉じる", command=self.close_request).pack(side="right", padx=4)
        ttk.Button(foot, text="保存して閉じる", command=self.save_and_close).pack(side="right", padx=4)
        ttk.Button(foot, text="保存 (Ctrl+S)", command=self.save).pack(side="right", padx=4)

        self._set_status("%s / 文字コード %s / 改行 %s" % (
            os.path.basename(path), self.enc, "CRLF" if self.nl == "\r\n" else "LF"))
        self.top.after(0, self._grab)

    # ----- 補助 -----------------------------------------------------------

    def _grab(self):
        try:
            self.top.grab_set()
        except tk.TclError:
            pass

    def _content(self):
        return self.text.get("1.0", "end-1c")

    def is_dirty(self):
        return self._content() != self.saved_text

    def _set_status(self, msg):
        self.status.set(msg)

    def _on_modified(self, event=None):
        # Tk は Modified フラグを自分で戻す必要がある
        self.text.edit_modified(False)
        self._update_curline()
        self.top.title(("* " if self.is_dirty() else "") + "Gコード編集 - " + os.path.basename(self.path))

    def _update_curline(self):
        """カーソルのある行に淡い黄色の背景を付ける。"""
        self.text.tag_remove("curline", "1.0", "end")
        self.text.tag_add("curline", "insert linestart", "insert lineend+1c")
        self.text.tag_lower("curline")

    def _show_error(self, title, msg):
        messagebox.showerror(title, msg, parent=self.top)

    def _refresh_marks(self):
        """検索語に一致する箇所を色付けする。入力エラーは黙って無視する (検索時に表示する)。"""
        self.text.tag_remove("match", "1.0", "end")
        try:
            spans = gc_find_spans(self._content(), self.find_var.get(),
                                  self.case_var.get(), self.regex_var.get())
        except ValueError:
            return
        for s, e in spans[:GC_MAX_HIGHLIGHT]:
            self.text.tag_add("match", "1.0 + %d chars" % s, "1.0 + %d chars" % e)

    def _select(self, s, e):
        a = "1.0 + %d chars" % s
        b = "1.0 + %d chars" % e
        self.text.tag_remove("sel", "1.0", "end")
        self.text.tag_add("sel", a, b)
        self.text.mark_set("insert", b)
        self.text.see(a)
        self._update_curline()

    # ----- 検索・置換 -----------------------------------------------------

    def find_next(self):
        try:
            spans = gc_find_spans(self._content(), self.find_var.get(),
                                  self.case_var.get(), self.regex_var.get())
        except ValueError as e:
            self._show_error("検索エラー", str(e))
            return
        self._refresh_marks()
        if not spans:
            self._set_status("見つかりません")
            return
        cur = len(self.text.get("1.0", "insert"))
        nxt = next((sp for sp in spans if sp[0] >= cur), None)
        wrapped = nxt is None
        if wrapped:
            nxt = spans[0]
        self._select(*nxt)
        self._set_status("%d 件中、%s" % (
            len(spans), "先頭に戻って見つけました" if wrapped else "見つけました"))

    def replace_current(self):
        find, repl = self.find_var.get(), self.repl_var.get()
        try:
            rx = gc_compile(find, self.case_var.get(), self.regex_var.get())
        except ValueError as e:
            self._show_error("検索エラー", str(e))
            return
        if rx is None:
            return
        sel = self.text.tag_ranges("sel")
        if sel:
            selected = self.text.get(*sel)
            m = rx.fullmatch(selected)
            if m:
                try:
                    new = m.expand(repl) if self.regex_var.get() else repl
                except (re.error, IndexError) as e:
                    self._show_error("置換エラー", "置換文字列が不正です: %s" % e)
                    return
                self.text.edit_separator()
                self.text.delete(*sel)
                self.text.insert(sel[0], new)
                self.text.edit_separator()
                self.text.mark_set("insert", "%s + %d chars" % (sel[0], len(new)))
                self.text.tag_remove("sel", "1.0", "end")
                self.find_next()
                return
        self.find_next()

    def replace_all(self):
        find, repl = self.find_var.get(), self.repl_var.get()
        try:
            new, n = gc_replace_all(self._content(), find, repl,
                                    self.case_var.get(), self.regex_var.get())
        except ValueError as e:
            self._show_error("置換エラー", str(e))
            return
        if n == 0:
            self._set_status("見つかりません")
            return
        self.text.edit_separator()
        self.text.delete("1.0", "end-1c")
        self.text.insert("1.0", new)
        self.text.edit_separator()
        self._refresh_marks()
        self._set_status("%d 件を置換しました (Ctrl+Z で元に戻せます)" % n)

    # ----- 保存・閉じる ----------------------------------------------------

    def save(self):
        """保存して Axis に読み直させる。成功したら True。"""
        problem = gc_machine_problem()
        if problem:
            self._show_error("保存できません", problem)
            return False
        if not os.path.exists(self.path):
            self._show_error("保存できません", "ファイルが見つかりません:\n" + self.path)
            return False
        text = self._content()
        try:
            data = gc_encode(text, self.enc, self.nl)
        except UnicodeEncodeError as e:
            self._show_error("保存できません",
                             "文字コード %s で表せない文字があります:\n%s" % (self.enc, e))
            return False
        try:
            with open(self.path, "wb") as f:
                f.write(data)
        except OSError as e:
            self._show_error("保存できません", "書き込みに失敗しました:\n%s" % e)
            return False

        self.saved_text = text
        self._on_modified()
        try:
            how = gc_reload_program(self.path)
            self._set_status("保存して読み直しました (%s)" % how)
        except Exception as e:  # noqa: BLE001 - 画面に出す
            self._set_status("保存しましたが、読み直しに失敗しました")
            self._show_error("読み直しエラー",
                             "ファイルは保存されました。Axis の読み直しに失敗しました:\n%s\n"
                             "Axis の メニューから再読み込みしてください。" % e)
        return True

    def save_and_close(self):
        if self.save():
            self.close()

    def close_request(self):
        if self.is_dirty():
            ans = messagebox.askyesnocancel(
                "未保存の変更",
                "保存していない変更があります。\n"
                "[はい] 保存して閉じる\n[いいえ] 保存せず閉じる\n[キャンセル] 編集に戻る",
                parent=self.top)
            if ans is None:
                return
            if ans and not self.save():
                return
        self.close()

    def close(self):
        global _gc_editor
        _gc_editor = None
        try:
            self.top.grab_release()
        except tk.TclError:
            pass
        self.top.destroy()


def open_gcode_editor(root=None):
    """編集画面を開く。手動モード (MANUAL) のときだけ開く。"""
    global _gc_editor
    if root is None:
        root = globals().get("root_window")
    if root is None:
        print("gcode_editor: root_window が見つからないため開けません")
        return
    if _gc_editor is not None:
        try:
            if _gc_editor.top.winfo_exists():
                _gc_editor.top.lift()
                _gc_editor.top.focus_force()
                return
        except tk.TclError:
            pass
    _gc_stat.poll()
    if _gc_stat.task_mode != linuxcnc.MODE_MANUAL:
        messagebox.showinfo("Gコード編集", "手動モード (MANUAL) のときだけ開けます", parent=root)
        return
    path = os.path.abspath(_gc_stat.file or "")
    if not _gc_stat.file or not os.path.isfile(path):
        messagebox.showinfo("Gコード編集", "編集するプログラムが読み込まれていません", parent=root)
        return
    _gc_editor = GcodeEditor(root, path)


def _gc_install_ui():
    root = globals().get("root_window")
    if root is None:
        print("gcode_editor: root_window が見つからないため、メニューとショートカットを登録できません")
        return
    root.bind_all(GC_HOTKEY, lambda e: open_gcode_editor(root))
    try:
        menubar = root.nametowidget(root.cget("menu"))
        menu = tk.Menu(menubar, tearoff=0)
        menu.add_command(label="Gコードを編集...", command=lambda: open_gcode_editor(root))
        menubar.add_cascade(label="Gコード", menu=menu)
    except (tk.TclError, KeyError) as e:
        print("gcode_editor: メニューの追加に失敗しました (%s)。ショートカット %s は有効です"
              % (e, GC_HOTKEY))


_gc_install_ui()
