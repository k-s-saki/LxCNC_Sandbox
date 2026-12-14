# wcs_dialog.py -- AXIS user command: work coordinate table (G54..G59.3), values in mm.
# Loaded by [DISPLAY] USER_COMMAND_FILE. Runs inside AXIS (globals: root_window, s, c, linuxcnc).
import os, re, time
import tkinter as tk

WCS = ["G54", "G55", "G56", "G57", "G58", "G59", "G59.1", "G59.2", "G59.3"]
LETTERS = "XYZABCUVW"
BASE, STEP, TOL = 5221, 20, 0.0005     # parameter 5221 + 20*k + axis (k = 0 for G54)
_err = linuxcnc.error_channel()

def axes():
    return [i for i in range(9) if s.axis_mask & (1 << i)]

def cell(k, i):
    return BASE + STEP * k + i

def unit(i):
    """Display factor for axis letter index i: A/B/C are degrees, linear axes follow the base unit."""
    return 1.0 if LETTERS[i] in "ABC" else mm_per_base()

def dro_decimals():
    """Decimals AXIS shows in its DRO: [DISPLAY] DRO_FORMAT_MM (default % 9.3f) or DRO_FORMAT_IN (% 9.4f).
    Angular axes use the same format in AXIS, so this applies to A/B/C as well."""
    inch = s.program_units == 1
    key, default = ("DRO_FORMAT_IN", 4) if inch else ("DRO_FORMAT_MM", 3)
    fmt = linuxcnc.ini(s.ini_filename).find("DISPLAY", key) or ""
    m = re.search(r"\.(\d+)f", fmt)
    return int(m.group(1)) if m else default

def mm_per_base():
    """Offsets are stored in the machine base unit (INI [TRAJ] LINEAR_UNITS)."""
    u = (linuxcnc.ini(s.ini_filename).find("TRAJ", "LINEAR_UNITS") or "mm").lower()
    return 25.4 if u.startswith("in") else 1.0

def read_file():
    """Saved values from PARAMETER_FILE. LinuxCNC writes it on a normal exit, not on each G10."""
    vals = {}
    f = linuxcnc.ini(s.ini_filename).find("RS274NGC", "PARAMETER_FILE")
    if not f:
        return vals
    if not os.path.isabs(f):
        f = os.path.join(os.path.dirname(s.ini_filename), f)
    with open(f) as fh:
        for ln in fh:
            m = re.match(r"\s*(\d+)\s+(\S+)", ln)
            if m:
                try:
                    vals[int(m.group(1))] = float(m.group(2))
                except ValueError:
                    pass
    return vals

def refusal():
    s.poll()
    if s.estop:
        return "非常停止中です"
    if not s.enabled:
        return "機械が ON ではありません"
    if s.task_mode not in (linuxcnc.MODE_MANUAL, linuxcnc.MODE_MDI):
        return "手動またはMDIモードで操作してください"
    if s.interp_state != linuxcnc.INTERP_IDLE:
        return "プログラム実行中です"
    if not s.inpos:
        return "位置決め中です"
    for j in range(len(axes())):          # homed[] is indexed by joint, not by axis letter
        if not s.homed[j]:
            return "原点復帰が完了していません"
    return None

def wait_until(cond, timeout=10.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        root_window.update()
        s.poll()
        if cond():
            return True
        time.sleep(0.05)
    return False

def idle():
    return s.interp_state == linuxcnc.INTERP_IDLE and s.inpos and not s.queued_mdi_commands

def mdi(cmd):
    """Run one MDI line. Returns an error text, or None."""
    c.mode(linuxcnc.MODE_MDI); c.wait_complete()
    _err.poll()
    c.mdi(cmd); c.wait_complete()
    wait_until(idle)
    e = _err.poll()
    return str(e) if e else None

def live_mm():
    """Live offsets (mm) of all 9 WCS. Switches WCS and restores the active one."""
    s.poll()
    idx, orig = s.g5x_index, s.task_mode
    res = {}
    try:
        for k, name in enumerate(WCS):
            err = mdi(name)
            if err:
                raise RuntimeError(err)
            s.poll()
            res[k] = [s.g5x_offset[i] * unit(i) for i in range(9)]
    finally:
        if 1 <= idx <= len(WCS):
            mdi(WCS[idx - 1])
        restore_mode(orig)
    return res

def restore_mode(orig):
    if orig == linuxcnc.MODE_MANUAL:
        c.mode(linuxcnc.MODE_MANUAL); c.wait_complete()

class WcsDialog(tk.Toplevel):
    def __init__(self):
        tk.Toplevel.__init__(self, root_window)
        self.title("ワーク座標系 設定 (G54〜G59.3)")
        self.transient(root_window)
        self.ax = axes()
        self.entries, self.orig, self.marks = {}, {}, {}
        self.sel = tk.IntVar(value=s.g5x_index - 1)   # row of the WCS to make active
        # Column 0: 使用 selector (radio), column 1: WCS label, columns 2..: axis values.
        self.labels = {}
        self.font_on = ("TkDefaultFont", 10, "bold")
        self.font_off = ("TkDefaultFont", 10)
        for col, i in enumerate(self.ax):
            tk.Label(self, text=LETTERS[i]).grid(row=0, column=col + 2, padx=4)
        tk.Label(self, text="座標系").grid(row=0, column=1, padx=4, pady=2, sticky="w")
        self.mark_col = len(self.ax) + 2
        for r, name in enumerate(WCS):
            tk.Radiobutton(self, text="使用", variable=self.sel, value=r).grid(
                row=r + 1, column=0, padx=4, sticky="w")
            self.labels[r] = tk.Label(self, text=name, anchor="w", font=self.font_off)
            self.labels[r].grid(row=r + 1, column=1, padx=4, sticky="w")
            self.entries[r] = {}
            for col, i in enumerate(self.ax):
                e = tk.Entry(self, width=12, justify="right")
                e.grid(row=r + 1, column=col + 2, padx=2, pady=1)
                self.entries[r][i] = e
        units = "X/Y/Z は mm、A/B/C は度" if self.ax and any(LETTERS[i] in "ABC" for i in self.ax) else "mm"
        self.note = tk.Label(self, text="単位: %s (機械座標での値)。変更した行だけ G10 L2 で反映します。" % units, anchor="w")
        self.note.grid(row=len(WCS) + 1, column=0, columnspan=self.mark_col, sticky="w", padx=4, pady=(6, 0))
        self.status = tk.Label(self, text="", fg="red", anchor="w", justify="left")
        self.status.grid(row=len(WCS) + 2, column=0, columnspan=self.mark_col, sticky="w", padx=4)
        bf = tk.Frame(self)
        bf.grid(row=len(WCS) + 3, column=0, columnspan=self.mark_col, sticky="e", padx=4, pady=6)
        self.ok_btn = tk.Button(bf, text="OK", width=10, command=self.on_ok)
        self.ok_btn.pack(side="left", padx=4)
        tk.Button(bf, text="キャンセル", width=10, command=self.destroy).pack(side="left", padx=4)
        self.bind("<Return>", self.on_ok)
        self.bind("<Escape>", lambda e: self.destroy())
        self.load()
        self.tick()
        try:
            self.grab_set()
        except tk.TclError:
            pass

    def load(self):
        why = refusal()
        vals = None
        if why is None:
            try:
                vals = live_mm()
            except RuntimeError as ex:
                self.status.config(text="現在値を読めませんでした: %s" % ex)
        if vals is None:
            f, raw = mm_per_base(), read_file()
            vals = {k: [raw.get(cell(k, i), 0.0) * f for i in range(9)] for k in range(len(WCS))}
            if why is not None:
                self.status.config(text="保存済みの値を表示 (%s)" % why)
        dd = dro_decimals()
        for r in range(len(WCS)):
            self.orig[r] = {}
            for i in self.ax:
                txt = "%.*f" % (dd, vals[r][i])
                self.orig[r][i] = txt
                e = self.entries[r][i]
                e.delete(0, "end")
                e.insert(0, txt)

    def tick(self):
        if not self.winfo_exists():
            return
        cur = s.g5x_index - 1
        for r in range(len(WCS)):
            if r == cur:   # active system: blue bold with a leading triangle
                self.labels[r].config(text="▶ " + WCS[r], fg="blue", font=self.font_on)
            else:
                self.labels[r].config(text=WCS[r], fg="black", font=self.font_off)
        why = refusal()
        self.ok_btn.config(state=("disabled" if why else "normal"))
        if why:
            self.status.config(text="OK できません: " + why)
        elif self.status.cget("text").startswith("OK できません"):
            self.status.config(text="")
        self.after(500, self.tick)

    def on_ok(self, event=None):
        why = refusal()
        if why:
            self.status.config(text="OK できません: " + why)
            return
        changes = []
        for r in range(len(WCS)):
            for i in self.ax:
                txt = self.entries[r][i].get().strip()
                if txt == self.orig[r][i]:
                    continue
                try:
                    v = float(txt)
                except ValueError:
                    self.status.config(text="数値が正しくありません: %s %s" % (WCS[r], LETTERS[i]))
                    return
                changes.append((r, i, v))
        target = self.sel.get()
        # Only switch to a real G54..G59.3 row (-1 or other values mean "none selected").
        switch = 0 <= target < len(WCS) and target != s.g5x_index - 1
        if not changes and not switch:
            self.destroy()
            return
        self.ok_btn.config(state="disabled")
        self.status.config(text="反映中...")
        orig_mode, inch = s.task_mode, s.program_units == 1
        err = None
        if changes:
            for r in sorted({r for r, _, _ in changes}):
                words = " ".join("%s%.6f" % (LETTERS[i], v) for rr, i, v in changes if rr == r)   # keep typed precision
                err = mdi("G21 G10 L2 P%d %s" % (r + 1, words))   # explicit mm
                if err:
                    break
            if inch and not err:
                err = mdi("G20")                                  # restore inch program units
            if not err:
                try:
                    now = live_mm()
                    if not all(abs(now[r][i] - v) <= TOL for r, i, v in changes):
                        err = "検証に失敗しました。値を確認してください。"
                except RuntimeError as ex:
                    err = str(ex)
        if not err and switch:
            err = mdi(WCS[target])
            s.poll()
            if not err and s.g5x_index - 1 != target:
                err = "座標系の切り替えを確認できませんでした"
        restore_mode(orig_mode)
        if err:
            self.ok_btn.config(state="normal")
            self.status.config(text="エラー: " + err)
        else:
            self.destroy()

def open_wcs_dialog(event=None):
    try:
        WcsDialog()
    except Exception as ex:
        print("wcs_dialog:", ex)
    return "break"

# AXIS builds the menubar in Tcl (".menu"), so add the submenu with Tcl calls.
_cb = root_window.register(open_wcs_dialog)
root_window.tk.call("menu", ".menu.wcs", "-tearoff", 0)
root_window.tk.call(".menu.wcs", "add", "command", "-label", "ワーク座標系(表)...", "-command", _cb)
root_window.tk.call(".menu", "add", "cascade", "-label", "ワーク座標", "-menu", ".menu.wcs")
root_window.bind_all("<Control-Alt-Key-w>", open_wcs_dialog)
