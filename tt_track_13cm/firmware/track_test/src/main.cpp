// 履帯の走行テスト: 30cm 前進 -> 右へ 90 度回転 を繰り返す(時間だけで制御)
//   短く押す : 3 秒後に開始。動作中に押すと停止
//   長く押す : モーターの確認(M1=右 を前へ、次に M2=左 を前へ)
#include <Arduino.h>
#include <M5Unified.h>
#include <Wire.h>
#include "config.h"

enum State { IDLE, START_WAIT, FORWARD, PAUSE_F, TURN, PAUSE_T, CHECK_M1, CHECK_M2, FAULT };
static State state = IDLE;
static unsigned long since = 0;       // 今の状態になった時刻
static bool swallow = false;          // 停止に使ったボタンを離したとき、開始と見なさない
static int laps = 0;

// ---- Atomic Motion Base ----
static bool writeSpeed(uint8_t reg, int v) {
  Wire.beginTransmission(MOTION_ADDR);
  Wire.write(reg);
  Wire.write((uint8_t)(int8_t)constrain(v, -127, 127));
  return Wire.endTransmission() == 0;
}
static bool drive(int left, int right) {
  bool a = writeSpeed(REG_M1, right * M1_DIR);
  bool b = writeSpeed(REG_M2, left * M2_DIR);
  return a && b;
}
static void openBus() { Wire.begin(PIN_SDA, PIN_SCL, 100000); Wire.setTimeOut(20); }

static void show(const char* a, const char* b, uint16_t color) {
  M5.Display.fillScreen(color);
  M5.Display.setTextColor(TFT_WHITE, color);
  M5.Display.setTextSize(3); M5.Display.setCursor(4, 16); M5.Display.print(a);
  M5.Display.setTextSize(2); M5.Display.setCursor(4, 64); M5.Display.print(b);
  Serial.printf("[%lu] %s %s\n", millis(), a, b);
}
static void enter(State s) {
  char t[16]; snprintf(t, sizeof t, "lap %d", laps);
  switch (s) {
    case IDLE:       drive(0, 0); show("READY", "push:run\nhold:check", TFT_NAVY); break;
    case START_WAIT: drive(0, 0); laps = 0; show("WAIT", "3 sec", TFT_MAROON); break;
    case FORWARD:    show("FWD", t, TFT_DARKGREEN); break;
    case TURN:       show("RIGHT", t, TFT_DARKGREEN); break;
    case CHECK_M1:   show("M1", "right fwd", TFT_PURPLE); break;
    case CHECK_M2:   show("M2", "left fwd", TFT_PURPLE); break;
    default:         break;
  }
  state = s; since = millis();        // 画面を描く時間は動作の時間に含めない
}
static void fault(const char* why) {
  drive(0, 0); state = FAULT; since = millis(); show("STOP", why, TFT_RED);
}

void setup() {
  openBus();
  drive(0, 0);                        // 再起動したときも、まず止める
  Wire.end();                         // M5.begin() が同じポートのピンを設定するので、いったん閉じる
  auto cfg = M5.config();
  cfg.internal_imu = false;           // センサーは使わない
  M5.begin(cfg);
  openBus();
  Serial.begin(115200);
  Serial.setTxTimeoutMs(0);           // PC が読んでいなくても待たない
  M5.Display.setBrightness(120);
  enter(IDLE);
  if (!drive(0, 0)) fault("no Motion\npower sw?");
  enableLoopWDT();                    // 固まったら再起動して止める
}

void loop() {
  M5.update();
  const bool busy = state != IDLE && state != FAULT;

  if (M5.BtnA.wasPressed()) {
    swallow = busy;
    if (busy) { enter(IDLE); return; }
  }
  if (!busy && !swallow && (M5.BtnA.wasClicked() || M5.BtnA.wasHold())) {
    if (!drive(0, 0)) { fault("no Motion\npower sw?"); return; }
    if (M5.BtnA.wasHold()) { swallow = true; enter(CHECK_M1); } else enter(START_WAIT);
    return;
  }

  const unsigned long now = millis(), t = now - since;
  int left = 0, right = 0;
  State next = state;
  switch (state) {
    case START_WAIT: if (t >= START_WAIT_MS) next = FORWARD; break;
    case FORWARD:    left = LEFT_SPEED; right = RIGHT_SPEED; if (t >= FORWARD_MS) next = PAUSE_F; break;
    case PAUSE_F:    if (t >= PAUSE_MS) next = TURN; break;
    case TURN:       left = LEFT_SPEED; right = -RIGHT_SPEED; if (t >= TURN_MS) { laps++; next = PAUSE_T; } break;
    case PAUSE_T:    if (t >= PAUSE_MS) next = FORWARD; break;
    case CHECK_M1:   right = CHECK_SPEED; if (t >= CHECK_MS) next = CHECK_M2; break;
    case CHECK_M2:   left = CHECK_SPEED; if (t >= CHECK_MS) next = IDLE; break;
    default: break;
  }
  if (next != state) { left = right = 0; }
  bool ok = drive(left, right);
  if (!ok && busy) { fault("I2C error"); return; }
  if (next != state) enter(next);

  static unsigned long lastLog = 0;
  if (!busy && now - lastLog >= 1000) {
    lastLog = now;
    Serial.printf("%s motion=%s\n", state == FAULT ? "STOP" : "READY", ok ? "ok" : "NG");
  }
  delay(5);
}
