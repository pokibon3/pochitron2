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
// まっすぐ進まないときは、速い側を少し下げる(右へ曲がるなら左を下げる)
constexpr int RIGHT_SPEED = 120;
constexpr int LEFT_SPEED = 120;
constexpr int TURN_SPEED = 120;
constexpr int CHECK_SPEED = 127;              // モーター確認は最大で回す

// ---- モーターの向き ----
// 長押しの確認で逆に回ったほうを -1 にする
constexpr int M1_DIR = 1;                     // M1 = 右
constexpr int M2_DIR = 1;                     // M2 = 左

// ---- 配線(AtomS3R と Atomic Motion Base)----
constexpr int PIN_SDA = 38, PIN_SCL = 39;
constexpr uint8_t MOTION_ADDR = 0x38, REG_M1 = 0x20, REG_M2 = 0x21;
