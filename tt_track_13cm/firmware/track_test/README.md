# 履帯の走行テスト

30cm 前進 → 右へ90度回転 を繰り返す。M5Stack AtomS3R + Atomic Motion Base、Arduino / PlatformIO。
ポートは **M1 = 右、M2 = 左**(pochitron2 の AtomS3 の顔がある側を前として)。

## 書き込み
```
cd tt_track_13cm/firmware/track_test
pio run -t upload
pio device monitor
```

## 操作(AtomS3R の画面がボタン)
- 短く押す: 3秒後に開始
- 動作中に押す: 停止。**持ち上げただけでは止まらない**
- 長く押す: モーターの確認。M1(右)、M2(左)の順に1秒ずつ、最大の力で前へ回る

## 調整(`src/config.h`)
センサーは使わず、前進も回転も時間だけで決めている。床や電池の残量で変わる。
1. Atom Motion の電源を入れ、履帯を浮かせて長押しする。後ろへ回ったほうの `M1_DIR` / `M2_DIR` を -1 にする。
2. 前進: `FORWARD_MS` を「今の値 x 30 / 実際の距離(cm)」に直す。
3. 右回転: `TURN_MS` を「今の値 x 90 / 実際の角度」に直す。
4. まっすぐ進まないときは、左は最大(127)なので `RIGHT_SPEED` で合わせる(左へ曲がるなら下げる、右へ曲がるなら上げる)。

## 画面の STOP 表示
- no Motion: Atom Motion と通信できない(電源スイッチを確認)
- I2C error: 走行中に通信が切れた。**モーターが回り続けることがあるので、Atom Motion の電源を切る**
