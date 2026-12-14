# AXIS 日本語化 + 半径版ツールエディタ + ワーク座標系ダイアログ: 別の PC への導入手順

この手順は、今の PC で作った LinuxCNC 2.9.4 の AXIS 一式を、別の PC に入れるためのものです。
インターネットに接続できない環境でも入るように、日本語フォントと Tk の .deb を同梱しています。

## 1. 前提

- **LinuxCNC 2.9.4 が入っていること。** これは同梱しません。Debian 12 の LinuxCNC 2.9.4 を先に入れてください。`/usr/bin/axis` が元の PC と同じ版 (md5 `48f7bd8fe420416c684b3c15442d5be6`) であることを、`install.sh` が確認します。
- Debian 系の PC。`install.sh` は bash ではなく `sh` で動きます。
- 日本語ロケール `ja_JP.UTF-8` (無ければ `sudo locale-gen ja_JP.UTF-8`)。`install.sh` が必要なときに確認します。
- sudo は、Tk の導入とロケール生成のときだけ必要です。どちらも実行前に確認を出します。

## 2. 同梱しているもの

```
setup/
  AXIS-JA-SETUP.md          この説明
  install.sh                配置スクリプト (--dry-run あり)
  files/                    配置されるファイル
    axis-ja/                日本語化した AXIS のコピー (bin/axis, lib/python/rs274/, share/locale/ja/)
    tooledit-radius.tcl     半径表示版ツールエディタ (system の tooledit.tcl からの派生)
    tooledit-radius         その起動ラッパー (sh)
    wcs_dialog.py           ワーク座標系 (G54〜G59.3) の表。メニュー「ワーク座標」と Ctrl+Alt+W
    gen_sims.py             3軸・4軸・5軸の sim を 9軸の INI から作るスクリプト
    TOOL_EDIT_RADIUS.md     ツールエディタと AXIS 表示設定の説明
    start/                  start-3axis-ja.sh / start-4axis-ja.sh / start-5axis-ja.sh / start-9axis-ja.sh
    tools/home_all.py       N 軸を順にホームするスクリプト (python3 home_all.py N)
    sims/                   sim-3axis-radius / sim-4axis-radius / sim-5axis-radius / sim-9axis-radius の設定一式
  packages/                 インターネット不要のための .deb と SHA256SUMS
    fonts-noto-cjk_*.deb    日本語フォント (Noto Sans Mono CJK JP を含む)
    libtk8.6_*.deb, tk8.6_*.deb   wish (ツールエディタに必要)
  licenses/                 同梱物のライセンス
```

## 3. 導入の手順

1. LinuxCNC 2.9.4 を入れる (前提の確認)。
2. この `setup` フォルダを PC にコピーする。
3. 配置先を確認する (変更しない):
   ```
   cd setup
   ./install.sh --dry-run
   ```
4. 実際に配置する:
   ```
   ./install.sh
   ```
   配置先は `$HOME/saki-lxcnc` です。別の場所にする場合は `TARGET=/path ./install.sh`。
5. 途中で確認が出たら、必要なものだけ `y` で答えてください。
   - Tk が無いとき: `sudo dpkg -i packages/libtk8.6_*.deb packages/tk8.6_*.deb`
   - ロケールが無いとき: `sudo locale-gen ja_JP.UTF-8`
6. 起動する:
   ```
   ~/saki-lxcnc/start-5axis-ja.sh   (3軸は start-3axis-ja.sh、4軸は start-4axis-ja.sh、9軸は start-9axis-ja.sh)
   ```
   起動スクリプトは、前回の同じ sim の残りプロセスを止めてから起動します。

## 4. install.sh が行うこと

- `files/` の内容を `$HOME/saki-lxcnc` に配置する。既存のファイルは `.setup-backup/<日時>/` に同じ相対パスで退避する。
- sim の INI 内の `/home/s123/LxCNC_Sandbox` を、配置先の絶対パスに書き換える。
- デスクトップに起動アイコン `AXIS-3axis-JA.desktop`、`AXIS-5axis-JA.desktop`、`AXIS-9axis-JA.desktop` を作る。場所は `xdg-user-dir DESKTOP` (日本語環境では `~/デスクトップ`)。`gio` があれば信頼済みにする。
- `/usr/share/axis` へのリンク `axis-ja/share/axis` を作る (AXIS の Tcl 部品はシステムのものを使う)。
- 日本語フォントが無ければ、`packages/fonts-noto-cjk_*.deb` から `NotoSansCJK-*.ttc` を取り出し、`~/.local/share/fonts/noto-cjk/` に置いて `fc-cache` する。sudo は使わない (ユーザー単位のフォント)。
- Tk が無ければ、確認のうえ `sudo dpkg -i` を実行する。
- ロケールが無ければ、確認のうえ `sudo locale-gen ja_JP.UTF-8` を実行する。
- システムのファイル (`/usr/bin`, `/usr/share`, `/usr/lib`, `~/linuxcnc/configs`) には書き込まない。

元に戻すには、`.setup-backup/<日時>/` のファイルを元の場所へ戻してください。配置で増えたファイルは、`sim-*-radius/` と `axis-ja/`、`*.py`、`*.sh`、`tooledit-radius*` だけです。

## 5. 何を変えたか

| 対象 | 内容 |
|---|---|
| `axis-ja/bin/axis` | AXIS の日本語化 (DRO の表示、DTG/TLO の日本語ラベル)、`UI_SCALE`、ウィンドウを画面いっぱいに広げる処理、プレビュー文字の高さ合わせ、`PREVIEW_SHOW_TLO`、タブ名 DRO の対応 |
| `axis-ja/lib/python/rs274/glcanon.py` | DRO の表示とプレビューの行選択 (`preview_strings`)。プレビューの英語表示は変えていません |
| `axis-ja/share/locale/ja/LC_MESSAGES/linuxcnc.mo` | システムの `linuxcnc.mo` を展開し、「DRO→座標詳細」「Touch Off→ワーク原点設定」「Tool Touch Off→工具長補正設定」などを追加して作り直したもの |
| `tooledit-radius.tcl`, `tooledit-radius` | 工具表の D (直径) を半径として表示・編集する。列見出しは「半径」。ボタンは日本語 (工具表の終了、機械に反映、保存など) |
| `wcs_dialog.py` | G54〜G59.3 の表。使用座標系のラジオを先頭に置き、有効なものを「▶ G54」(青太字) で示す。軸は機械の軸構成に合わせる (A/B/C は度)。小数点の桁数は AXIS の DRO と同じ (mm 3 桁、inch 4 桁) |
| `sim-*-radius/axis_*axis.ini` | `DISPLAY`、`TOOL_EDITOR`、`USER_COMMAND_FILE` を上のファイルに向ける。`[TRAJ] LINEAR_UNITS = mm`。`UI_SCALE = 1.3`。`PREVIEW_SHOW_TLO = 0`。5軸だけ `KINEMATICS = trivkins coordinates=XYZAC` |
| `start-*-ja.sh` | 前回の残りプロセスを止めてから `LANG=ja_JP.UTF-8 linuxcnc` を起動する |
| デスクトップのアイコン | `AXIS-3axis-JA.desktop` などが上の start スクリプトを起動する (Terminal=false)。既存のファイルは退避する |

### 設定できる項目 (sim の INI の `[DISPLAY]`)

| 項目 | 既定値 | 内容 |
|---|---|---|
| `UI_SCALE` | 1.0 | メニュー・タブ・ボタン・ラベルの文字倍率。環境変数 `AXIS_UI_SCALE` でも指定可 |
| `PREVIEW_SHOW_TLO` | 1 | `0` でプレビューの重ね表示から TLO 行だけを隠す (Vel 行は残る) |
| `DRO_FORMAT_MM` / `DRO_FORMAT_IN` | `% 9.3f` / `% 9.4f` | DRO と WCS 表の小数点以下の桁数 (AXIS 標準の設定) |

### システムのファイルについて

- `/usr/bin/axis`、`/usr/lib/tcltk/linuxcnc/tooledit.tcl`、`/usr/share/axis/`、`/usr/share/linuxcnc/` は変えていません。
- `~/linuxcnc/configs/` (ユーザーの sim) は変えていません。

## 6. オフラインの部品とライセンス

| 同梱 | 理由 | ライセンス |
|---|---|---|
| `packages/fonts-noto-cjk_*.deb` | AXIS の日本語表示 (Noto Sans Mono CJK JP) | SIL Open Font License 1.1 (`licenses/` を参照) |
| `packages/libtk8.6_*.deb`, `packages/tk8.6_*.deb` | ツールエディタの wish | Tcl/Tk の BSD 系ライセンス (各 .deb の copyright を参照) |
| `files/axis-ja/`, `files/tooledit-radius*`, `files/wcs_dialog.py`, `files/gen_sims.py`, `files/sims/` | LinuxCNC 2.9.4 から派生 | GNU GPL 2.0 以降 (`licenses/GPL-2`) |

配布・再配布するときは、`licenses/` と各 .deb の copyright を一緒に渡してください。

## 7. 確認方法

1. 起動後、AXIS の画面が日本語 (メニュー「ファイル」「機械」など) になっていること。
2. 「ワーク座標」メニュー、または Ctrl+Alt+W で、表が開き軸が 3軸なら X Y Z、5軸なら X Y Z A C だけになること。
3. プレビューで TLO 行が出ず、Vel 行が出ること。
4. 「全軸原点復帰」の後に、ワーク座標系の表で値を変えて OK すると、表示が変わること。

## 8. うまくいかないとき

- 「LinuxCNC is still running. Restart it?」が出る: 起動スクリプトを使ってください。残りのプロセスを止めてから起動します。
- 文字が豆腐 (□) になる: `fc-match 'Noto Sans Mono CJK JP'` で Noto が出るか確認。出なければ `fc-cache -f ~/.local/share/fonts` を実行。
- `wish` が無いとツールエディタが起動しない: 手順 5 の Tk の導入を行う。
- 「原点復帰が完了していません」と出る: ワーク座標系の表は、全軸の原点復帰が終わってから使えます。
- 5軸で C が動かない: `KINEMATICS` の `coordinates=XYZAC` が入っているか確認。
- 元の PC と版が違う: `install.sh` が警告します。AXIS の差分が合わない可能性があるので、同じ 2.9.4 を入れてください。

## 9. Gコード編集 (AXIS 内蔵エディタ)

AXIS の画面で、読み込んでいる G コードをそのまま編集して保存できます。3軸・5軸・9軸の sim で使えます。

### 9.1 配置したもの

| 場所 | 内容 |
|---|---|
| `~/saki-lxcnc/gcode-editor/gcode_editor.py` | Gコード編集の本体 (プロジェクトの `gcode-editor/gcode_editor.py` と同じもの) |
| `~/saki-lxcnc/axis_user_commands.py` | AXIS の `USER_COMMAND_FILE`。`wcs_dialog.py` と `gcode_editor.py` を同じ名前空間に読み込む |
| `sim-3axis-radius/axis_3axis.ini`, `sim-5axis-radius/axis_5axis.ini`, `sim-9axis-radius/axis_9axis.ini` | `USER_COMMAND_FILE` を `axis_user_commands.py` に変更。変更前の INI は `axis_*.ini.bak-<日時>` として同じフォルダに残す |

`USER_COMMAND_FILE` は 1 つしか指定できないため、ワーク座標系ダイアログ (`wcs_dialog.py`) と併用するときは `axis_user_commands.py` を指定します。このファイルが「Gコード」メニューも登録します (`gcode_editor.py` 側のメニュー登録が AXIS 上で出なかったため)。`gcode_editor.py` 本体は改変していません。4軸の INI は変更していません。

### 9.2 開き方

- メニュー「Gコード」→「Gコードを編集...」
- ショートカット Ctrl+Alt+E

どちらも、**手動モード (MANUAL) で、プログラムが読み込まれているとき**だけ開きます。

### 9.3 画面の操作

- 本文はそのまま編集できます。Ctrl+Z で元に戻せます。
- 検索欄と置換欄で「次を検索」「置換」「すべて置換」ができます。「大文字と小文字を区別」「正規表現」のチェックも使えます。検索の一致箇所は薄い水色で表示されます。カーソルのある行は黄色の背景になります。
- 保存: Ctrl+S または「保存 (Ctrl+S)」ボタン。「保存して閉じる」もあります。
- 閉じる: Esc または「閉じる」。未保存の変更があれば、保存するかどうかを聞かれます。

### 9.4 保存と読み直しができる条件

保存して AXIS に読み直させるには、次の 3 つがすべて満たされている必要があります。

1. 非常停止が解除されている
2. 機械が ON になっている
3. プログラムが実行中でない (停止中・アイドル)

条件を満たさないと「保存できません」と表示され、ファイルは書き換えられません。

### 9.5 注意点

- 保存は**読み込んでいるファイルを直接上書き**します。バックアップは自動で作られないので、大きな変更の前にファイルをコピーしておいてください。
- 文字コード (UTF-8 か CP932) と改行コード (LF か CRLF) は、読み込んだときのものを保ちます。CP932 で表せない文字を入れると、保存できずにエラーになります。
- 文法の検査はしません。保存後に AXIS の読み込みでエラーが出ないか確認してください。
- 読み直しに失敗したときは、ファイルは保存されています。AXIS のメニューから再読み込みしてください。
- 編集画面を開いている間は、AXIS の他の操作が止まることがあります。閉じてから操作してください。

### 9.6 導入と確認

1. `~/saki-lxcnc/start-3axis-ja.sh` (または 5軸・9軸のスクリプト) で起動する。
2. メニューに「Gコード」が出ること、Ctrl+Alt+E で編集画面が開くことを確認する。
3. 「ワーク座標」メニュー (Ctrl+Alt+W) も従来どおり開くことを確認する。
4. 起動時にターミナルへエラーや Traceback が出ていないことを確認する。

注意: `setup/install.sh` はまだ Gコード編集の配置に対応していません。このセクションの変更を別の PC に入れる場合は、下の 9.7 の手順で手で配置してください。

### 9.7 別の PC への適用手順

前提: その PC に、上の 3 (導入の手順) で `~/saki-lxcnc` が配置済みで、`wcs_dialog.py` と `sim-3axis-radius` などの sim があること。

1. Gコード編集の本体を置く:
   ```
   mkdir -p ~/saki-lxcnc/gcode-editor
   cp <このリポジトリ>/gcode-editor/gcode_editor.py ~/saki-lxcnc/gcode-editor/
   ```
2. ローダーを置く: `axis_user_commands.py` を `~/saki-lxcnc/` にコピーする。
3. INI を直す。使う sim (3軸なら `sim-3axis-radius/axis_3axis.ini`、5軸なら `sim-5axis-radius/axis_5axis.ini`、9軸なら `sim-9axis-radius/axis_9axis.ini`) の、`[DISPLAY]` の `USER_COMMAND_FILE` の行を次のように書き換える。
   ```
   USER_COMMAND_FILE = /home/<ユーザー名>/saki-lxcnc/axis_user_commands.py
   ```
   書き換える前に `cp -p 対象.ini 対象.ini.bak-$(date +%Y%m%d-%H%M%S)` でバックアップを取る。
   パスは、その PC のホームに合わせる。ローダーはパスを AXIS から受け取るので、フォルダの場所が変わっても読めます。
4. 起動して確認する (起動スクリプトで起動):
   - メニューに「ワーク座標」と「Gコード」が両方出ること
   - ターミナルにエラーや Traceback が出ないこと
   - 手動モードでプログラムを読み込み、Ctrl+Alt+E で編集画面が開くこと
5. 色の確認: 編集画面で、カーソルのある行は黄色、検索の一致は薄い水色になること。

色の値は `gcode_editor.py` の `tag_configure` の中にあります。一致は `match` (`#bfe6ff`、薄い水色)、カーソル行は `curline` (`#fff59d`、黄色)。

戻すには、バックアップした INI を元の名前に戻し、`USER_COMMAND_FILE` を `wcs_dialog.py` に向けてください。
