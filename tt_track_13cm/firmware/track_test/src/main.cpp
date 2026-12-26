// 履帯の走行テスト: 30cm 前進 -> 右へ 90 度回転 を繰り返す(時間だけで制御)
//   短く押す : 3 秒後に開始。動作中に押すと停止
//   長く押す : モーターの確認(M1=右 を前へ、次に M2=左 を前へ)
// UGOKU Pad をつなぐと、#0 で左、#1 で右を動かす
#include <Arduino.h>
#include <M5Unified.h>
#include <Wire.h>
#include "config.h"
#include "pad.h"

enum State { IDLE, START_WAIT, FORWARD, PAUSE_F, TURN, PAUSE_T, CHECK_M1, CHECK_M2, REMOTE, FAULT };
static State state = IDLE;
static unsigned long since = 0;       // 今の状態になった時刻
static bool swallow = false;          // 停止に使ったボタンを離したとき、開始と見なさない
static int laps = 0;
static bool armed = false;           // 両方のスティックが中央にあるのを見てから動かす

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
// アプリの値(0-255)を速さにする。中央付近と未受信は 0
struct PadSide {
  int minSpeed, topSpeed;
  int dir = 0;                        // 今の向き: 1 前、-1 後ろ、0 停止
  unsigned long started = 0;          // その向きに動き出した時刻
  PadSide(int lo, int top) : minSpeed(min(lo, top)), topSpeed(top) {}

  int speed(int v, unsigned long now) {
    const int d = v < 0 ? 0 : constrain(v - PAD_CENTER, -127, 127), a = abs(d);
    // 停止の境目で細かく動いたり止まったりしないよう、動いている間は境目を半分にする
    const int newDir = a <= (dir ? PAD_DEAD / 2 : PAD_DEAD) ? 0 : (d > 0 ? 1 : -1);
    if (newDir != dir) { dir = newDir; started = now; }
    if (dir == 0) return 0;
    if (now - started < PAD_KICK_MS) return dir * 127;   // 動き出しだけ最大の力
    return dir * (int)map(max(a, PAD_DEAD), PAD_DEAD, 127, minSpeed, topSpeed);
  }
};
static PadSide padLeft(PAD_MIN_LEFT, LEFT_SPEED), padRight(PAD_MIN_RIGHT, RIGHT_SPEED);
static void showRemote() {
  if (armed) show("PAD", "#0 left\n#1 right", TFT_DARKGREEN);
  else       show("PAD", "center\nsticks", TFT_MAROON);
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
    case REMOTE:     drive(0, 0); armed = false; padLeft.dir = padRight.dir = 0; showRemote(); break;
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
  padBegin();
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
    if (padConnected()) { swallow = M5.BtnA.wasHold(); enter(IDLE); return; }  // STOP から操縦へ戻る
    if (M5.BtnA.wasHold()) { swallow = true; enter(CHECK_M1); } else enter(START_WAIT);
    return;
  }

  if (state == IDLE && padConnected()) enter(REMOTE);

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
    case REMOTE: {
      if (!padConnected()) { next = IDLE; break; }
      const int l = padValue(PAD_CH_LEFT), r = padValue(PAD_CH_RIGHT);
      const bool was = armed;
      if (l < 0 || r < 0) armed = false;
      else if (abs(l - PAD_CENTER) <= PAD_DEAD && abs(r - PAD_CENTER) <= PAD_DEAD) armed = true;
      if (armed) { left = padLeft.speed(l, now); right = padRight.speed(r, now); }
      if (armed != was) showRemote();
      break;
    }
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
