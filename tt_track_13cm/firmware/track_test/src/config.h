// 調整する値はすべてここ
#pragma once

// ---- 動き ----
constexpr float FORWARD_CM = 30.0f;   // 1回の前進距離
constexpr float TURN_DEG = 90.0f;     // 1回の右回転

// ---- 距離の校正(回転センサーがないので時間で決める)----
// 新しい値 = 今の値 x 実際に進んだ距離(cm) / FORWARD_CM
// DRIVE_SPEED を変えたら測り直す。電池が減ると短くなる。
constexpr float CM_PER_SEC = 20.0f;   // 仮の値。未実測

// ---- モーターの向き ----
// 長押しの確認で逆に回ったほうを -1 にする
constexpr int M1_DIR = 1;             // M1 = 右
constexpr int M2_DIR = 1;             // M2 = 左

// ---- 速さ(0-127)----
// 90 では M2 が動き出さなかった(2026-12-26 実機)
constexpr int DRIVE_SPEED = 120;
constexpr int TURN_SPEED = 120;
constexpr int TURN_SLOW_SPEED = 105;   // 目標の手前で落とす速さ。止まってしまうなら上げる
constexpr float TURN_SLOW_DEG = 25.0f; // 残りがこの角度になったら減速
constexpr float TURN_EARLY_DEG = 6.0f; // 惰性で回る分だけ早く止める。回りすぎるなら増やす
constexpr float STEER_GAIN = 2.0f;    // 直進の補正(1度のずれに対する速度差)
constexpr int STEER_MAX = 20;    // 遅い側が止まらないように小さめ

// ---- 時間(ms)----
constexpr unsigned long START_WAIT_MS = 3000; // ボタンを押してから走り出すまでの最短時間
constexpr unsigned long PAUSE_MS = 500;       // 動作の間の停止
constexpr unsigned long TURN_TIMEOUT_MS = 6000;
constexpr int CHECK_SPEED = 127;              // モーター確認は最大で回す
constexpr unsigned long CHECK_MS = 1000;      // モーター確認で回す時間

// ---- 配線(AtomS3R と Atomic Motion Base)----
constexpr int PIN_SDA = 38, PIN_SCL = 39;
constexpr uint8_t MOTION_ADDR = 0x38, REG_M1 = 0x20, REG_M2 = 0x21;
