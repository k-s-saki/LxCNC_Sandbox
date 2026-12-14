#!/bin/sh
# キーパッドの読み取り権限を与える udev ルールを入れる (sudo パスワードが必要)。
# ルール中の OWNER は、このスクリプトを実行したユーザー名に置き換えて入れる。
set -e
U="$(id -un)"
sed "s/OWNER=\"[^\"]*\"/OWNER=\"$U\"/" "$(dirname "$0")/99-kb-axis3-keypad.rules" \
    | sudo tee /etc/udev/rules.d/99-kb-axis3-keypad.rules >/dev/null
sudo chmod 644 /etc/udev/rules.d/99-kb-axis3-keypad.rules
sudo udevadm control --reload
sudo udevadm trigger --subsystem-match=input --action=change
sleep 1
ls -lL /dev/input/by-id/*SIDE-KEYBOARD*event*
