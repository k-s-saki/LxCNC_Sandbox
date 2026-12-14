#!/usr/bin/env python3
# キーパッドの全 event デバイスを同時に読み、押されたキー/ダイヤルのコードを表示・記録する。
# 使い方: python3 capture_keys.py [出力ファイル]   (Ctrl+C で終了)
# 他のプログラムにキー入力が流れないよう EVIOCGRAB で掴む。
import glob, os, select, struct, sys, fcntl, time
EVIOCGRAB = 0x40044590
FMT = "llHHi"; SZ = struct.calcsize(FMT)
EV = {1: "KEY", 2: "REL", 3: "ABS", 4: "MSC"}
names = {}
# キー名はカーネルヘッダから取る
try:
    for line in open("/usr/include/linux/input-event-codes.h"):
        p = line.split()
        if len(p) >= 3 and p[0] == "#define" and p[1].startswith(("KEY_", "BTN_", "REL_")):
            try: names.setdefault((p[1][:3], int(p[2], 0)), p[1])
            except ValueError: pass
except OSError:
    pass
out = open(sys.argv[1], "a") if len(sys.argv) > 1 else None
fds = {}
for path in sorted(glob.glob("/dev/input/by-id/*SIDE-KEYBOARD*event*")):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    fcntl.ioctl(fd, EVIOCGRAB, 1)
    fds[fd] = os.path.basename(path).split("_196114318143-")[-1]
print("読み取り中:", ", ".join(fds.values()), "\nキーを1つずつ押してください (Ctrl+C で終了)", flush=True)
try:
    while True:
        for fd in select.select(list(fds), [], [])[0]:
            data = os.read(fd, SZ * 64)
            for i in range(0, len(data), SZ):
                _, _, t, c, v = struct.unpack(FMT, data[i:i + SZ])
                if t == 1 and v == 1 or t == 2:
                    kind = "KEY" if t == 1 else "REL"
                    nm = names.get(("KEY" if t == 1 else "REL", c)) or names.get(("BTN", c)) or str(c)
                    s = "%s %-10s %-4s code=%-4d %-20s value=%d" % (time.strftime("%H:%M:%S"), fds[fd], kind, c, nm, v)
                    print(s, flush=True)
                    if out: out.write(s + "\n"); out.flush()
except KeyboardInterrupt:
    pass
