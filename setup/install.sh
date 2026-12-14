#!/bin/sh
# AXIS 日本語化・半径版 tooledit・ワーク座標系ダイアログ・sim 一式を配置する。
# インターネットなしで動く: 日本語フォントと Tk のパッケージを packages/ から入れる。
#
#   ./install.sh              → $HOME/saki-lxcnc に配置
#   ./install.sh --dry-run    → 何をするかだけ表示 (何も書き換えない)
#   TARGET=/path ./install.sh → 別の場所に配置
#
# 既存のファイルを上書きする前に、同じ相対パスで .setup-backup/<日時>/ に退避する。
# システムのファイル (/usr/bin, /usr/share, /usr/lib, ~/linuxcnc) には書き込まない。
# sudo が必要な作業 (Tk の導入、ロケール生成) は、実行するか確認してから行う。
set -eu

SETUP_DIR=$(cd "$(dirname "$0")" && pwd)
SRC="$SETUP_DIR/files"
PKG="$SETUP_DIR/packages"
DEST="${TARGET:-$HOME/saki-lxcnc}"
STAMP=$(date +%Y%m%d-%H%M%S)
BACKUP="$DEST/.setup-backup/$STAMP"
DRY=0
[ "${1:-}" = "--dry-run" ] && DRY=1
ORIG_PREFIX="/home/s123/LxCNC_Sandbox"   # 元の PC の配置先。INI 内の絶対パスをこの PC の配置先に置き換える

say() { printf '%s\n' "$*"; }
warn() { printf '注意: %s\n' "$*"; }
ask() {  # 確認を取る。非対話なら No
    printf '%s [y/N] ' "$1"
    read -r ans || ans=""
    case "$ans" in y|Y|yes|YES) return 0 ;; *) return 1 ;; esac
}

backup_if_exists() {   # $1 = 配置先からの相対パス
    if [ -e "$DEST/$1" ] || [ -L "$DEST/$1" ]; then
        mkdir -p "$(dirname "$BACKUP/$1")"
        cp -P "$DEST/$1" "$BACKUP/$1"
        say "  退避: $1"
    fi
}

# place <元ファイル> <配置先からの相対パス> <yes|no: INI の絶対パスを書き換えるか>
place() {
    src="$1"; rel="$2"; subst="${3:-no}"
    [ -f "$src" ] || { warn "ファイルがありません: $src"; return 1; }
    say "  配置: $rel"
    [ "$DRY" -eq 1 ] && return 0
    backup_if_exists "$rel"
    mkdir -p "$(dirname "$DEST/$rel")"
    if [ "$subst" = "yes" ]; then
        sed "s#$ORIG_PREFIX#$DEST#g" "$src" > "$DEST/$rel"
    else
        cp -p "$src" "$DEST/$rel"
    fi
    chmod --reference="$src" "$DEST/$rel" 2>/dev/null || true
}

say "== 配置先: $DEST"
[ "$DRY" -eq 1 ] && say "(dry-run: 書き込みません)"

say "== 1. AXIS (axis-ja)"
place "$SRC/axis-ja/bin/axis" axis-ja/bin/axis no
for f in "$SRC"/axis-ja/lib/python/rs274/*.py; do
    place "$f" "axis-ja/lib/python/rs274/$(basename "$f")" no
done
place "$SRC/axis-ja/share/locale/ja/LC_MESSAGES/linuxcnc.mo" axis-ja/share/locale/ja/LC_MESSAGES/linuxcnc.mo no
if [ -d /usr/share/axis ]; then
    say "  リンク: axis-ja/share/axis -> /usr/share/axis"
    if [ "$DRY" -eq 0 ]; then
        backup_if_exists axis-ja/share/axis
        mkdir -p "$DEST/axis-ja/share"
        ln -sfn /usr/share/axis "$DEST/axis-ja/share/axis"
    fi
else
    warn "/usr/share/axis がありません。LinuxCNC 2.9.4 を先に入れてください。"
fi

say "== 2. ツールエディタ (半径表示版) とワーク座標系ダイアログ"
place "$SRC/tooledit-radius.tcl" tooledit-radius.tcl no
place "$SRC/tooledit-radius" tooledit-radius no
place "$SRC/wcs_dialog.py" wcs_dialog.py no
place "$SRC/gen_sims.py" gen_sims.py no
place "$SRC/TOOL_EDIT_RADIUS.md" TOOL_EDIT_RADIUS.md no
place "$SRC/tools/home_all.py" tools/home_all.py no

say "== 3. 起動スクリプト"
for f in start-3axis-ja.sh start-4axis-ja.sh start-5axis-ja.sh start-9axis-ja.sh; do
    place "$SRC/start/$f" "$f" no
done

say "== 4. sim 設定 (3軸・4軸・5軸・9軸)"
for f in $(cd "$SRC/sims" && find . -type f | sort); do
    rel="${f#./}"
    case "$rel" in
        *.ini) place "$SRC/sims/$rel" "$rel" yes ;;
        *)     place "$SRC/sims/$rel" "$rel" no ;;
    esac
done

say "== 5. 日本語フォント (インターネット不要)"
if fc-match 'Noto Sans Mono CJK JP' 2>/dev/null | grep -q 'NotoSansCJK\|Noto'; then
    say "  Noto Sans Mono CJK JP は既にあります。"
elif ls "$PKG"/fonts-noto-cjk_*.deb >/dev/null 2>&1; then
    FDIR="$HOME/.local/share/fonts/noto-cjk"
    say "  展開: $(basename "$(ls "$PKG"/fonts-noto-cjk_*.deb | head -1)") -> $FDIR (sudo 不要)"
    if [ "$DRY" -eq 0 ]; then
        tmp=$(mktemp -d)
        dpkg-deb -x "$(ls "$PKG"/fonts-noto-cjk_*.deb | head -1)" "$tmp"
        mkdir -p "$FDIR"
        cp "$tmp"/usr/share/fonts/opentype/noto/NotoSansCJK-*.ttc "$FDIR"/
        rm -rf "$tmp"
        fc-cache -f "$HOME/.local/share/fonts" >/dev/null 2>&1 || true
    fi
    fc-match 'Noto Sans Mono CJK JP' 2>/dev/null | grep -q 'Noto' || warn "フォントを認識できませんでした。fc-cache の結果を確認してください。"
else
    warn "packages/ に fonts-noto-cjk の .deb がありません。"
fi

say "== 6. Tk (ツールエディタ用の wish)"
if command -v wish >/dev/null 2>&1; then
    say "  wish あり"
elif ls "$PKG"/tk8.6_*.deb "$PKG"/libtk8.6_*.deb >/dev/null 2>&1; then
    warn "wish がありません。packages/ の Tk を入れるには sudo が必要です。"
    if [ "$DRY" -eq 0 ] && ask "  sudo dpkg -i で Tk を入れますか?"; then
        sudo dpkg -i "$PKG"/libtk8.6_*.deb "$PKG"/tk8.6_*.deb || warn "dpkg が失敗しました。依存関係 (sudo apt -f install) を確認してください。"
    else
        say "  後で実行: sudo dpkg -i $PKG/libtk8.6_*.deb $PKG/tk8.6_*.deb"
    fi
else
    warn "wish がなく、packages/ にも Tk がありません。"
fi

say "== 6b. デスクトップの起動アイコン (3軸・5軸・9軸)"
DESKDIR=$(xdg-user-dir DESKTOP 2>/dev/null || true)
[ -n "$DESKDIR" ] || DESKDIR="$HOME/Desktop"
[ -d "$DESKDIR" ] || DESKDIR="$HOME/Desktop"
for n in 3 5 9; do
    name="AXIS-${n}axis-JA.desktop"
    say "  作成: $DESKDIR/$name"
    if [ "$DRY" -eq 0 ]; then
        mkdir -p "$DESKDIR"
        if [ -e "$DESKDIR/$name" ]; then
            mkdir -p "$BACKUP/desktop"
            cp -P "$DESKDIR/$name" "$BACKUP/desktop/$name"
        fi
        cat > "$DESKDIR/$name" <<DESK
[Desktop Entry]
Type=Application
Name=AXIS ${n}軸 sim (日本語)
Comment=LinuxCNC AXIS ${n}-axis simulator, Japanese UI
Exec=$DEST/start-${n}axis-ja.sh
Path=$DEST
Icon=/usr/share/pixmaps/linuxcnc-logo.svg
Terminal=false
Categories=Science;
DESK
        chmod +x "$DESKDIR/$name"
        command -v gio >/dev/null 2>&1 && gio set "$DESKDIR/$name" metadata::trusted true 2>/dev/null || true
    fi
done

say "== 7. 確認 (変更はしません)"
if [ -f /usr/bin/axis ]; then
    if [ "$(md5sum /usr/bin/axis | cut -d' ' -f1)" = "48f7bd8fe420416c684b3c15442d5be6" ]; then
        say "  /usr/bin/axis は元の PC と同じ版 (LinuxCNC 2.9.4 の AXIS) です"
    else
        warn "/usr/bin/axis の版が元の PC と違います。axis-ja の差分が合わない可能性があります。"
    fi
else
    warn "/usr/bin/axis がありません。LinuxCNC 2.9.4 を先に入れてください。"
fi
[ -f /usr/lib/tcltk/linuxcnc/tooledit.tcl ] || warn "tooledit.tcl が見つかりません (LinuxCNC 2.9.4 の tk 部品)"
if ! locale -a 2>/dev/null | grep -qi '^ja_JP\.utf-\?8$'; then
    warn "ja_JP.UTF-8 ロケールがありません。sudo locale-gen ja_JP.UTF-8 が必要です。"
    if [ "$DRY" -eq 0 ] && ask "  今 sudo locale-gen ja_JP.UTF-8 を実行しますか?"; then
        sudo locale-gen ja_JP.UTF-8 || warn "locale-gen が失敗しました。"
    fi
fi

say ""
if [ "$DRY" -eq 1 ]; then
    say "dry-run 完了。実際に配置するには --dry-run を付けずに実行してください。"
else
    if [ -d "$BACKUP" ]; then say "退避したファイル: $BACKUP"; fi
    say "配置が完了しました。起動例: $DEST/start-5axis-ja.sh (3軸: start-3axis-ja.sh, 4軸: start-4axis-ja.sh, 9軸: start-9axis-ja.sh)"
fi
