# tooledit-radius

LinuxCNC の `tooledit` を、工具径 (D) の代わりに **半径** を表示・編集する版。

## ファイル

- `tooledit-radius.tcl` — system の `/usr/lib/tcltk/linuxcnc/tooledit.tcl` (LinuxCNC 2.9.4) からの派生版
- `tooledit-radius` — 起動ラッパー (sh)

## 変更点 (system 版との差分)

1. 読込時: ファイルの `D` を 2 で割って「半径」列に表示 (`D10.0` → `5`)
2. 保存時: 半径の値を 2 倍して `D` として書き出し (`5` → `D10`)
   - 書出し精度: `%.12g` (system 版は `%.9g`)
   - 読込精度: `%.15g`
3. 列見出し: `DIAM` → `半径`
4. 先頭 0 の値の正規化: `%g` → `%.15g` (精度低下防止)

## 使い方

    ./tooledit-radius [column ...] file     # ファイル指定
    ./tooledit-radius                       # 引数なし: $INI_FILE_NAME の [EMCIO]TOOL_TABLE を編集

AXIS では INI の `[DISPLAY]TOOL_EDITOR` にこのラッパーの絶対パスを指定する。
AXIS は `TOOL_EDITOR <tool_table>` の形で起動する (INI 引数なし)。

## 注意

- 有効数字 12 桁を超える `D` 値は丸められる。
- 保存時は `.bak` ファイルを作成する (system 版と同じ)。
- `wish` (Tk) が必要。

## AXIS sim の表示設定 (axis-ja)

3軸・4軸・5軸・9軸の sim (`sim-*-radius/`) で使う AXIS の設定です。起動は `start-3axis-ja.sh` などで行います。

`axis-ja/bin/axis` は日本語化した AXIS のコピーです。以下の項目は各 sim の INI の `[DISPLAY]` に書きます。

| 項目 | 既定値 | 内容 |
|---|---|---|
| `UI_SCALE` | 1.0 | メニュー・タブ・ボタン・ラベルの文字倍率 (Tk scaling)。環境変数 `AXIS_UI_SCALE` でも指定可。sim は 1.3 |
| `PREVIEW_SHOW_TLO` | 1 | `0` にするとプレビューの重ね表示から TLO 行だけを隠します (Vel 行は残ります)。DRO タブは変わりません。sim は 0 |

- プレビューの重ね表示の文字サイズは、表示する行数とプレビューの高さに合わせて自動で決まります。
- ウィンドウは画面の作業領域いっぱいに広がります。高さの余白は `axis-ja/bin/axis` の `_sh - 110` で決めています。
- 文字の拡大や TLO の非表示は、システムの AXIS や `~/linuxcnc/configs` には影響しません。

ワーク座標系の表 (メニュー「ワーク座標」、または Ctrl+Alt+W) は `wcs_dialog.py` で出します。小数点以下の桁数は AXIS の DRO と同じ `DRO_FORMAT_MM` / `DRO_FORMAT_IN` に従います。
