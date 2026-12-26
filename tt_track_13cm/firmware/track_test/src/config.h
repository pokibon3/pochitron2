// 調整する値はすべてここ
#pragma once

// ---- 動く時間(ms)。センサーは使わず、時間だけで決める ----
// 新しい値 = 今の値 x 目標 / 実際 (例: 40cm 進んだら 1500 x 30 / 40)
// 速さを変えたら測り直す。電池が減ると足りなくなる。
constexpr unsigned long FORWARD_MS = 1500;    // 30cm 前進。仮の値、未実測
constexpr unsigned long TURN_MS = 700;        // 右へ90度。仮の値、未実測
constexpr unsigned long PAUSE_MS = 500;       // 動作の間の停止
constexpr unsigned long START_WAIT_MS = 3000; // ボタンを押してから走り出すまで
constexpr unsigned long CHECK_MS = 1000;      // モーター確認で回す時間

// ---- 速さ(0-127)----
// 90 では M2 が動き出さなかった(2026-12-26 実機)
// まっすぐ進まないときは RIGHT_SPEED で合わせる(左へ曲がるなら下げる、右へ曲がるなら上げる)
// 前進と回転の両方に使う。両方とも最大(2026-12-26 ユーザー指定。左のほうが弱い)
constexpr int RIGHT_SPEED = 127;
constexpr int LEFT_SPEED = 127;
constexpr int CHECK_SPEED = 127;              // モーター確認は最大で回す

// ---- UGOKU Pad ----
constexpr char PAD_NAME[] = "pochitron2";     // アプリの一覧に出る名前
constexpr int PAD_CH_LEFT = 0, PAD_CH_RIGHT = 1;
constexpr int PAD_CENTER = 127;               // 停止の値。大きいと前、小さいと後ろ(0-255)
constexpr int PAD_DEAD = 12;                  // 中央からこの幅までは停止
// 遅いとトルクが足りず回らないので、倒し始めからこの速さを出す。最大は LEFT_SPEED / RIGHT_SPEED
// 少し倒しても回らない・途中で止まるなら上げる、倒し始めが速すぎるなら下げる。仮の値、未実測
constexpr int PAD_MIN_LEFT = 110;             // 左のほうが弱い(90 では動き出さなかった)
constexpr int PAD_MIN_RIGHT = 95;
constexpr unsigned long PAD_KICK_MS = 100;    // 動き出しと逆転のとき、最大の力をかける時間。0 でなし。仮の値

// ---- モーターの向き ----
// 長押しの確認で逆に回ったほうを -1 にする
constexpr int M1_DIR = 1;                     // M1 = 右
constexpr int M2_DIR = 1;                     // M2 = 左

// ---- 配線(AtomS3R と Atomic Motion Base)----
constexpr int PIN_SDA = 38, PIN_SCL = 39;
constexpr uint8_t MOTION_ADDR = 0x38, REG_M1 = 0x20, REG_M2 = 0x21;
