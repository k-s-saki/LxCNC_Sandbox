# LinuxCNC でキーパッド (Koolertron 4x4 + ダイヤル3) を使う手順

`kb_axis3_sim` (日本語化 AXIS 3軸 sim) で動作確認した構成を、ほかの PC の LinuxCNC で使うための手順と、カスタマイズの方法です。

- 対象のキーパッド: Koolertron の 4x4 キー + ロータリーダイヤル3個。USB では `SDINNOVATION SIDE-KEYBOARD` (ID `0816:2475`) として認識されます
- 動作確認した環境: LinuxCNC 2.9.4 / Debian (RT カーネル) / AXIS
- 2026-12-13 時点で、16キー、ダイヤル1、ダイヤル3 は実機で動作確認済みです。ダイヤル2は未対応です ([既知の制限](#既知の制限) を参照)

## 仕組み

```
キーパッド ──/dev/input/event*──> kbpad.py (HAL ユーザー空間コンポーネント)
                                     │  keymap.ini でコード → 機能名 に変換
                                     ├─> halui.*  (スタート/停止/原点復帰/軸選択/オーバーライド…)
                                     ├─> axis.* / joint.* jog ピン (ハンドル送り)
                                     └─> axisui.kb-*  (再読込/表示リセット/ツールバー表示)
```

- `kbpad.py` は、キーパッドの入力デバイスを独占して読みます。そのため、LinuxCNC の起動中にキーパッドを押しても、ほかのウィンドウに文字が入りません。また、AXIS にフォーカスがなくても動きます
- LinuxCNC 標準の `hal_input` を使わないのは、ダイヤルの短いイベント (押して離すまで数ms) を取りこぼすおそれがあるためです
- キーパッドを抜き差ししても、約2秒で自動的につなぎ直します

## ファイル一覧 (`kb_axis3_sim/keypad/`)

| ファイル | 役割 |
|---|---|
| `kbpad.py` | HAL コンポーネント本体 (`kbpad.*` ピンを作る) |
| `kbpad_common.py` | デバイスの読み取りと、機能の一覧 (`FUNCTIONS`) |
| `keymap.ini` | 割り当て表 (機能名 = キーパッドが送るコード) |
| `kbpad_postgui.hal` | `kbpad.*` を halui / モーション / AXIS につなぐ配線 |
| `axis_kb_commands.py` | AXIS の USER_COMMAND_FILE。再読込、表示リセット、ツールバー表示を担当 |
| `learn_keys.py` | 案内に従ってキーを押すと `keymap.ini` を作るスクリプト |
| `capture_keys.py` | 押したキーのコードを表示するだけの診断用スクリプト |
| `99-kb-axis3-keypad.rules` / `install-udev-rule.sh` | 一般ユーザーでキーパッドを読めるようにする udev ルール |

## ほかの PC で使う手順

### 1. ファイルをコピーする

`keypad` フォルダごと、使う LinuxCNC の設定フォルダの中にコピーします。

```sh
# 例: 相手 PC の設定が ~/linuxcnc/configs/mymill/mymill.ini の場合
scp -r kb_axis3_sim/keypad  user@other-pc:~/linuxcnc/configs/mymill/
```

必要なものは LinuxCNC 2.9 系と、その Python 3 の `hal` モジュールだけです (LinuxCNC と一緒に入っています)。`python3-evdev` などの追加パッケージは要りません。

### 2. キーパッドの読み取り権限を設定する (最初の1回だけ)

キーパッドを USB に挿してから、LinuxCNC を動かすユーザーで実行します。sudo のパスワードを聞かれます。

```sh
~/linuxcnc/configs/mymill/keypad/install-udev-rule.sh
```

最後に表示される `/dev/input/...event*` の行で、所有者が自分のユーザー名になっていれば成功です。ルールは `/etc/udev/rules.d/99-kb-axis3-keypad.rules` に入り、再起動しても有効なままです。

### 3. 割り当てを作る

元の PC の `keymap.ini` は、同じ設定のキーパッドならそのまま使えます。キーパッド本体の設定が違う場合や、念のため確認したい場合は、LinuxCNC を止めた状態で次を実行します。

```sh
python3 ~/linuxcnc/configs/mymill/keypad/learn_keys.py
```

画面の案内 (「1行目 左から1番目: サイクルスタート」など) に従って、キーを1つずつ押したり、ダイヤルを1クリックずつ回したりします。

- 存在しない操作 (押し込めないダイヤルなど) は Enter で飛ばせます
- すでにほかの機能で使ったコードが来ると警告が出ます。キーパッド本体の設定を見直してください
- Ctrl+C で中断した場合は保存されません

### 4. INI に追記する

使う設定の `.ini` に、次の内容を追加・変更します。

```ini
[DISPLAY]
# AXIS の場合。すでに USER_COMMAND_FILE がある場合は下の「既存の USER_COMMAND_FILE がある場合」を参照
USER_COMMAND_FILE = /home/<ユーザー>/linuxcnc/configs/mymill/keypad/axis_kb_commands.py

[HAL]
HALUI = halui
POSTGUI_HALFILE = keypad/kbpad_postgui.hal

[KEYPAD]
# keypad フォルダの絶対パス
DIR = /home/<ユーザー>/linuxcnc/configs/mymill/keypad
# ダイヤル3 (ハンドル送り) の 1クリックの送り量 [mm]。押し込みで順に切替。起動時は2番目
JOG_SCALES = 0.01 0.1 1.0
# ダイヤル1/2 の 1クリックあたりのオーバーライド変化 (0.05 = 5%)
OVERRIDE_STEP = 0.05
```

- `HALUI = halui` は必須です。すでに書いてあればそのままで構いません
- `POSTGUI_HALFILE` がすでにある場合は、もう1行 `POSTGUI_HALFILE = keypad/kbpad_postgui.hal` を足します (複数行書けます)
- 相対パスは、INI ファイルがあるフォルダが基準です

**既存の USER_COMMAND_FILE がある場合**: `axis_kb_commands.py` は、起動時に別の USER_COMMAND_FILE を先に読み込んでから、キーパッド用の処理を追加します。読み込むファイルは、環境変数 `KB_PREV_USER_COMMAND_FILE` で指定します。指定がない場合は `keypad` の3階層上にある `axis_user_commands.py` を読み、そのファイルがなければ何も読まずに続行します。

```sh
KB_PREV_USER_COMMAND_FILE=~/linuxcnc/configs/mymill/my_axisrc.py linuxcnc ~/linuxcnc/configs/mymill/mymill.ini
```

ただし、既存のファイルが `user_hal_pins()` または `user_live_update()` を定義している場合は、`axis_kb_commands.py` の同名の関数で上書きされます。その場合は、2つの関数の中身を手で1つにまとめてください。

### 5. 相手の機械に合わせて配線を確認する

`kbpad_postgui.hal` は、**trivkins の XYZ 3軸 (joint 0=X, 1=Y, 2=Z) と spindle 0** を前提にしています。違う構成では、次の点を直してください。

- **軸の構成が違う場合** (例: ガントリーで Y が joint 1 と 2 の場合): `select-*` の `halui.joint.N.select`、`kb-dial3` / `kb-jog-scale` / `kb-jN-selected` の `joint.N.*` を、実際の joint 番号に合わせます。4軸目 (A など) を加える場合は、`kbpad_common.py` の `FUNCTIONS` に `select-a` を足し、HAL にも同じように配線します
- **すでにつながっているピンがある場合**: 既存の HAL ファイルが、`halui.feed-override.counts`、`axis.x.jog-counts`、`joint.N.jog-enable` などを別の MPG やペンダントにつないでいると、`net` の段階でエラーになります。どちらか一方にしてください
- **AXIS 以外の GUI の場合** (gmoccapy や QtDragon など): `axisui.*` を使う3行 (`kb-reload`, `kb-view-reset`, `kb-connected`) と、`kb-jog-scale` の行末にある `axisui.kb-jog-scale` を消します。消した場合、再読込と表示リセットのキーは何もしなくなります。それ以外の機能は halui 経由なので、そのまま動きます

### 6. 起動して確認する

```sh
linuxcnc ~/linuxcnc/configs/mymill/mymill.ini
```

AXIS のツールバーに「キーパッド: ハンドル 0.1 mm」と出れば、キーパッドとつながっています。「未接続」と出る場合は、[困ったとき](#困ったとき) を見てください。

## 現在の割り当て

| | 左から1 | 2 | 3 | 4 |
|---|---|---|---|---|
| 1行目 | サイクルスタート (一時停止中は再開) | 一時停止 | 停止 | 非常停止 |
| 2行目 | 全軸原点復帰 | 軸選択 X | 軸選択 Y | 軸選択 Z |
| 3行目 | MDI モード | プログラム再読込 | 表示リセット (透視図で全体表示) | ブロックスキップ 切替 |
| 4行目 | 予備1 | 予備2 | 予備3 | 予備4 |

| ダイヤル | 回す | 押し込む |
|---|---|---|
| 1 | 送り速度オーバーライド ±5%/クリック | 100% に戻す |
| 2 | スピンドル速度オーバーライド ±5%/クリック (未対応) | 100% に戻す (未対応) |
| 3 | 選択中の軸をハンドル送り (原点復帰の前は joint、後は軸で動く) | 送り量を切替 0.01 → 0.1 → 1 mm |

- 非常停止キーは「かける」専用です。解除は AXIS (F1) で行います
- ハンドル送りは、手動モードで、軸を選択しているときだけ動きます

## カスタマイズ

### キーの機能を入れ替える

`keymap.ini` の右側 (コード) を入れ替えるだけです。たとえば、一時停止と停止を入れ替える場合は次のようにします。

```ini
pause = KEY_KP4
stop = KEY_KP1
```

ファイルを変更したら、LinuxCNC を再起動すると反映されます。

### 予備キー (4行目) に機能を割り当てる

`kbpad.spare1` から `kbpad.spare4` までのピンはすでにあるので、`kbpad_postgui.hal` の「4行目」の場所に `net` を書き足します。押している間 1 になるビットなので、halui の「立ち上がりで動く」ピンにそのままつなげます。

```hal
# 例: スピンドル正転 / スピンドル停止 / シングルステップ / オプショナルストップ ON
net kb-spare1  kbpad.spare1 => halui.spindle.0.forward
net kb-spare2  kbpad.spare2 => halui.spindle.0.stop
net kb-spare3  kbpad.spare3 => halui.program.step
net kb-spare4  kbpad.spare4 => halui.program.optional-stop.on
```

**MDI コマンドを実行するキー** にする場合は、INI に `[HALUI]` を書いて、`halui.mdi-command-NN` につなぎます。

```ini
[HALUI]
MDI_COMMAND = G0 X0 Y0
MDI_COMMAND = G10 L20 P1 X0 Y0 Z0
```

```hal
net kb-spare1  kbpad.spare1 => halui.mdi-command-00
net kb-spare2  kbpad.spare2 => halui.mdi-command-01
```

使える halui のピンは、LinuxCNC の起動中に `halcmd show pin halui` で一覧できます。

### 新しい機能名を増やす

1. `kbpad_common.py` の `FUNCTIONS` に `("機能名", "learn_keys で表示する案内")` を足します。機能名がそのまま `kbpad.<機能名>` というピン名になります
2. `keymap.ini` に `機能名 = コード` を足します。`learn_keys.py` を実行し直してもかまいません
3. `kbpad_postgui.hal` に `net` を書きます

名前が `dialN-up` / `dialN-down` の機能はダイヤルとして扱われ、`kbpad.dialN-counts` を増減させます (ビットのピンは作られません)。ダイヤルを増やす場合は、`kbpad.py` の `for n in (1, 2, 3)` も直してください。

### 送り量・オーバーライドの刻みを変える

INI の `[KEYPAD]` で変更します。

- `JOG_SCALES = 0.005 0.05 0.5`: 候補はいくつでも書けます。起動時は2番目の値になります
- `OVERRIDE_STEP = 0.01`: 1クリックで 1% 変わります

### AXIS で別の動作をさせる

`axis_kb_commands.py` の `user_live_update()` で、`axisui.kb-*` ピンの立ち上がりを見て、AXIS の `commands.*` を呼んでいます。たとえば表示リセットを上面図にする場合は、`commands.set_view_p()` を `commands.set_view_z()` に変えます。ピンを増やす場合は、`user_hal_pins()` で `comp.newpin(...)` を書き足し、`kbpad_postgui.hal` で配線します。

## キーパッド本体の設定

キーパッドが送るコード自体 (どのキーが何を送るか) は、本体側に保存されています。変更するにはメーカーの設定ソフトを使います (主に Windows 用)。

- 2026-12-13 時点の本体設定: 4x4 キーはテンキー (`KP *`, `KP 0`〜`9`, `KP .`, `KP Enter`, `KP /`, `KP +`, `KP -`)、ダイヤル1・2は音量 (`VOLUMEUP` / `VOLUMEDOWN` / `MUTE`)、ダイヤル3は `BACKSPACE` / `SPACE` / `NUMLOCK`
- 本体の設定を変えたら、`learn_keys.py` を実行し直してください
- 割り当てるコードは、ほかのボタンやダイヤルと重ならないものなら何でも構いません。F13〜F24 のように、普段のキーボードにないキーにしておくと安全です

## 既知の制限

- **ダイヤル2が使えない**: 出荷時の設定では、ダイヤル2がダイヤル1と同じコードを送るため、区別できません。このため `keymap.ini` の `dial2-*` は空欄になっていて、今はダイヤル2を回すとダイヤル1と同じく送り速度が変わります。本体の設定でダイヤル2を別のコード (例: F13 / F14 / F15) にしてから、`learn_keys.py` を実行するか `dial2-up` / `dial2-down` / `dial2-press` を手で書いてください
- **LED は LinuxCNC から制御できない**: キーパッドは NumLock などの LED 出力を報告しますが、本体の LED にはつながっていないことを点灯テストで確認しました。バックライトは、メーカーの設定ソフトで固定の光り方を決めるしかありません。LinuxCNC の状態に合わせて光らせるには、設定ソフトの USB 通信を解析する必要があり、まだ行っていません
- `keymap.ini` はコードの名前だけで割り当てを見ます。同じキーパッドを2台同時につなぐ使い方には対応していません

## 困ったとき

| 症状 | 確認すること |
|---|---|
| ツールバーに「キーパッド: 未接続」と出る | `ls -lL /dev/input/by-id/*SIDE-KEYBOARD*event*` で、所有者が自分になっているか確認します。なっていなければ手順2をやり直し、キーパッドを挿し直します |
| `learn_keys.py` が「見つからないか、読み取り権限がありません」と出る | 上と同じことを確認します。また、LinuxCNC が起動中だと kbpad がキーパッドを独占しているので、LinuxCNC を止めてから実行します |
| 起動時に `net` のエラーで止まる | そのピンが既存の HAL ファイルですでに使われています。[手順5](#5-相手の機械に合わせて配線を確認する) を見てください |
| 押したキーが何をしているかわからない | LinuxCNC を止めて `python3 keypad/capture_keys.py` を実行すると、押したキーのコードが表示されます。LinuxCNC の起動中は `halcmd show pin kbpad` でピンの状態を見られます |
| ハンドル送りで動かない | 手動モードか、軸を選択しているか (2行目のキー)、`halcmd show pin halui.axis` で `is-selected` が TRUE になっているかを確認します |
| キーパッドを押すと文字が入力される | LinuxCNC (kbpad) が起動していない状態です。起動中は入りません |
