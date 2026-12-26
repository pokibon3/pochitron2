// 履帯の走行テスト: 30cm 前進 -> 右へ 90 度回転 を繰り返す
//   短く押す : 置いて静止するのを待ってから開始。動作中に押すと停止
//   長く押す : モーターの確認(M1=右 を前へ、次に M2=左 を前へ)
//   動作中に車体を傾ける(持ち上げる)と停止
#include <Arduino.h>
#include <M5Unified.h>
#include <Wire.h>
#include <math.h>
#include "config.h"

enum State { IDLE, WAIT_STILL, FORWARD, PAUSE_F, TURN, PAUSE_T, CHECK_M1, CHECK_M2, FAULT };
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

// ---- 向き(取り付けの向きによらず、重力の軸まわりの回転を積分)----
static float up[3] = {0, 0, 1};       // 静止時に測った上向き
static float bias = 0;                // 静止時の回転速度(ずれ)
static float yaw = 0;                 // 上から見て左回りが +
static float target = 0;              // 進みたい向き
static float acc[3] = {0, 0, 1};      // ならした加速度
static unsigned long lastUs = 0;

static float dot(const float* a, const float* b) { return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]; }

// 静止しているあいだの 1 秒の平均
static struct { float a[3], g[3], lo[3], hi[3]; int n; unsigned long t0; } win;
static void windowReset() {
  win.n = 0; win.t0 = millis();
  for (int i = 0; i < 3; i++) { win.a[i] = win.g[i] = 0; win.lo[i] = 1e9f; win.hi[i] = -1e9f; }
}
static bool windowDone(const float* a, const float* g) {
  for (int i = 0; i < 3; i++) {
    win.a[i] += a[i]; win.g[i] += g[i];
    win.lo[i] = fminf(win.lo[i], g[i]); win.hi[i] = fmaxf(win.hi[i], g[i]);
    if (win.hi[i] - win.lo[i] > 5.0f) { windowReset(); return false; }  // 動いている
  }
  win.n++;
  if (millis() - win.t0 < 1000 || win.n < 20) return false;
  float len = sqrtf(dot(win.a, win.a));
  if (len < 1e-3f || fabsf(win.a[2]) / len < 0.8f) { windowReset(); return false; }  // 水平でない
  for (int i = 0; i < 3; i++) { up[i] = win.a[i] / len; acc[i] = up[i]; win.g[i] /= win.n; }
  bias = dot(win.g, up);
  return true;
}

static void show(const char* a, const char* b, uint16_t color) {
  M5.Display.fillScreen(color);
  M5.Display.setTextColor(TFT_WHITE, color);
  M5.Display.setTextSize(3); M5.Display.setCursor(4, 16); M5.Display.print(a);
  M5.Display.setTextSize(2); M5.Display.setCursor(4, 64); M5.Display.print(b);
  Serial.printf("[%lu] %s %s yaw=%.1f target=%.1f\n", millis(), a, b, yaw, target);
}
static void enter(State s) {
  state = s; since = millis();
  char t[16]; snprintf(t, sizeof t, "lap %d", laps);
  switch (s) {
    case IDLE:       drive(0, 0); show("READY", "push:run\nhold:check", TFT_NAVY); break;
    case WAIT_STILL: drive(0, 0); windowReset(); laps = 0; show("WAIT", "put down", TFT_MAROON); break;
    case FORWARD:    show("FWD", t, TFT_DARKGREEN); break;
    case TURN:       show("RIGHT", t, TFT_DARKGREEN); break;
    case CHECK_M1:   show("M1", "right fwd", TFT_PURPLE); break;
    case CHECK_M2:   show("M2", "left fwd", TFT_PURPLE); break;
    default:         break;
  }
}
static void fault(const char* why) {
  drive(0, 0); state = FAULT; since = millis(); show("STOP", why, TFT_RED);
}

static void openBus() { Wire.begin(PIN_SDA, PIN_SCL, 100000); Wire.setTimeOut(20); }

void setup() {
  openBus();
  drive(0, 0);                        // 再起動したときも、まず止める
  Wire.end();                         // M5.begin() が同じポートのピンを設定するので、いったん閉じる
  M5.begin(M5.config());
  openBus();
  Serial.begin(115200);
  Serial.setTxTimeoutMs(0);           // PC が読んでいなくても待たない
  M5.Display.setBrightness(120);
  enter(IDLE);
  if (!M5.Imu.isEnabled()) fault("no IMU");
  else if (!drive(0, 0)) fault("no Motion\npower sw?");
  enableLoopWDT();                    // 固まったら再起動して止める
}

void loop() {
  M5.update();
  const unsigned long now = millis();
  const bool busy = state != IDLE && state != FAULT;

  if (M5.BtnA.wasPressed()) {
    swallow = busy;
    if (busy) { enter(IDLE); return; }
  }
  if (!busy && !swallow && (M5.BtnA.wasClicked() || M5.BtnA.wasHold())) {
    if (!M5.Imu.isEnabled()) { fault("no IMU"); return; }
    if (!drive(0, 0)) { fault("no Motion\npower sw?"); return; }
    if (M5.BtnA.wasHold()) { swallow = true; enter(CHECK_M1); } else enter(WAIT_STILL);
    return;
  }

  float a[3], g[3]; bool fresh = false;
  if (M5.Imu.update()) {
    auto d = M5.Imu.getImuData();
    a[0] = d.accel.x; a[1] = d.accel.y; a[2] = d.accel.z;
    g[0] = d.gyro.x;  g[1] = d.gyro.y;  g[2] = d.gyro.z;
    unsigned long us = micros(); float dt = (us - lastUs) * 1e-6f; lastUs = us; fresh = true;
    if (dt < 0.2f) yaw += (dot(g, up) - bias) * dt;
    for (int i = 0; i < 3; i++) acc[i] += 0.05f * (a[i] - acc[i]);
  }
  const bool running = state >= FORWARD && state <= PAUSE_T;
  if (running) {
    if (dot(acc, up) < 0.7f * sqrtf(dot(acc, acc))) { fault("tilted"); return; }
    if (micros() - lastUs > 300000) { fault("IMU lost"); return; }
  }

  int left = 0, right = 0;
  switch (state) {
    case WAIT_STILL:
      if (fresh && windowDone(a, g)) {
        if (now - since < START_WAIT_MS) { windowReset(); break; }
        yaw = target = 0; enter(FORWARD);
      }
      break;
    case FORWARD: {
      if (now - since >= (unsigned long)(FORWARD_CM / CM_PER_SEC * 1000)) { enter(PAUSE_F); break; }
      if (fabsf(target - yaw) > 30) { fault("off course\nM1/M2 DIR"); return; }  // モーターの向きが逆だと曲がり続ける
      int s = constrain((int)lroundf(STEER_GAIN * (target - yaw)), -STEER_MAX, STEER_MAX);
      left = DRIVE_SPEED - s; right = DRIVE_SPEED + s;
      break;
    }
    case PAUSE_F:
      if (now - since >= PAUSE_MS) { target -= TURN_DEG; enter(TURN); }
      break;
    case TURN: {
      float rest = yaw - target;      // 右へ残っている角度
      if (rest <= TURN_EARLY_DEG) { laps++; enter(PAUSE_T); break; }
      if (rest > TURN_DEG + 30) { fault("wrong way\nM1/M2 DIR"); return; }
      if (now - since > TURN_TIMEOUT_MS) { fault("turn\ntimeout"); return; }
      int v = rest < TURN_SLOW_DEG ? TURN_SLOW_SPEED : TURN_SPEED;
      left = v; right = -v;
      break;
    }
    case PAUSE_T:
      if (now - since >= PAUSE_MS) enter(FORWARD);
      break;
    case CHECK_M1:
      right = CHECK_SPEED;
      if (now - since >= CHECK_MS) { right = 0; enter(CHECK_M2); }
      break;
    case CHECK_M2:
      left = CHECK_SPEED;
      if (now - since >= CHECK_MS) { left = 0; enter(IDLE); }
      break;
    default: break;
  }
  bool ok = drive(left, right);
  if (!ok && busy) { fault("I2C error"); return; }
  static unsigned long lastLog = 0;
  if (!busy && now - lastLog >= 1000) {
    lastLog = now;
    Serial.printf("%s board=%d motion=%s imu=%s acc=%.2f,%.2f,%.2f yaw=%.1f\n", state == FAULT ? "STOP" : "READY",
                  (int)M5.getBoard(), ok ? "ok" : "NG", M5.Imu.isEnabled() ? "ok" : "NG", acc[0], acc[1], acc[2], yaw);
  }
  delay(5);
}
