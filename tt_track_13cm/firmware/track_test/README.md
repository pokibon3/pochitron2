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
- 短く押す: 床に置いて1秒静止すると開始(押してから最短3秒)
- 動作中に押す / 車体を傾ける(持ち上げる): 停止
- 長く押す: モーターの確認。M1(右)、M2(左)の順に1秒ずつ前へ回る

## 最初にすること
1. Atom Motion の電源を入れ、履帯を浮かせて長押しする。後ろへ回ったほうは `src/config.h` の `M1_DIR` / `M2_DIR` を -1 にする。
2. 床で1回走らせ、最初の前進の距離を測る。`CM_PER_SEC` を「今の値 x 実際の距離(cm) / 30」に直す。
3. 右回転が90度より回りすぎるなら `TURN_EARLY_DEG` を増やし、足りないなら減らす。途中で止まるなら `TURN_SLOW_SPEED` を上げる。

前進は時間で決めている(回転センサーがない)ので、電池の残量や床で距離が変わる。回転と直進の向きは内蔵ジャイロで見ている。

## 画面の STOP 表示
- no Motion: Atom Motion と通信できない(電源スイッチを確認)
- off course / wrong way: モーターの向きか、M1 と M2 の差し間違い
- turn timeout: 回りきれない(速さ不足、電池切れ)
- tilted: 傾いた、または持ち上げた
- I2C error: 走行中に通信が切れた。**モーターが回り続けることがあるので、Atom Motion の電源を切る**
