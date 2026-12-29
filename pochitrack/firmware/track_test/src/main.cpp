// pochitrack の操縦とデモ(AtomS3 Lite / AtomS3R。機種は起動時に見分ける)
//   短く押す : デモモードを開始(3 秒後に走り出す)。デモ中に押すと終了
//              デモ = 30cm 前進 -> 右へ 90 度回転 の繰り返し(時間だけで制御)。DEMO_TURNS 回まわったら終了
//   長く押す : モーターの確認(M1=右 を前へ、次に M2=左 を前へ)
// UGOKU Pad をつなぐと、#0 で左、#1 で右を動かす
// LED(S3R は画面)の色: 青=待機、緑=デモ、紫=操縦、黄=モーターの確認、赤=異常。点滅(LED だけ)の意味は enter() と fault()
#include <Arduino.h>
#include <M5Unified.h>
#include <Wire.h>
#include "config.h"
#include "pad.h"

enum State { IDLE, START_WAIT, FORWARD, PAUSE_F, TURN, PAUSE_T, CHECK_M1, CHECK_M2, REMOTE, FAULT };
static State state = IDLE;
static unsigned long since = 0;       // 今の状態になった時刻
static bool swallow = false;          // 終了に使ったボタンを離したとき、開始と見なさない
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

// ---- 状態の表示: Lite は LED、S3R は画面 ----
struct Rgb { uint8_t r, g, b; };
constexpr Rgb C_BLUE{0, 0, 255}, C_GREEN{0, 255, 0}, C_PURPLE{190, 0, 255}, C_YELLOW{255, 160, 0}, C_RED{255, 0, 0};
constexpr unsigned long SOLID = 0, BLINK = 250, FAST = 100;   // 点滅の、光る時間と消える時間(ms)
static bool hasLed = false;           // Lite なら true。S3R の G35 には触らない
static Rgb ledColor = C_BLUE;
static unsigned long ledHalf = SOLID, ledSince = 0;
static bool ledLit = false;

static void writeLed(bool lit) {
  ledLit = lit;
  const int k = lit ? LED_LEVEL : 0;
  neopixelWrite(PIN_LED, ledColor.r * k / 255, ledColor.g * k / 255, ledColor.b * k / 255);
}
static void updateLed() {
  if (!hasLed || ledHalf == SOLID) return;
  const bool lit = (millis() - ledSince) / ledHalf % 2 == 0;
  if (lit != ledLit) writeLed(lit);
}
static void show(const char* title, const char* detail, Rgb c, unsigned long half) {
  if (hasLed) {
    ledColor = c; ledHalf = half; ledSince = millis();
    writeLed(true);
  } else {                            // 白い文字が読めるよう、色は半分の明るさ
    const uint16_t bg = M5.Display.color565(c.r / 2, c.g / 2, c.b / 2);
    M5.Display.fillScreen(bg);
    M5.Display.setTextColor(TFT_WHITE, bg);
    M5.Display.setTextSize(3); M5.Display.setCursor(4, 16); M5.Display.print(title);
    M5.Display.setTextSize(2); M5.Display.setCursor(0, 64); M5.Display.print(detail);
  }
  Serial.printf("[%lu] %s: ", millis(), title);
  for (const char* p = detail; *p; p++) Serial.print(*p == '\n' ? ' ' : *p);
  Serial.println();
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
    return dir * (int)map(constrain(a, PAD_DEAD, PAD_FULL - PAD_CENTER), PAD_DEAD, PAD_FULL - PAD_CENTER, minSpeed, topSpeed);
  }
};
static PadSide padLeft(PAD_MIN_LEFT, LEFT_SPEED), padRight(PAD_MIN_RIGHT, RIGHT_SPEED);
static void showRemote() {
  if (armed) show("PAD", "#0 left\n#1 right", C_PURPLE, SOLID);
  else       show("PAD", "center\nsticks", C_PURPLE, BLINK);
}
static void enter(State s) {
  char t[24]; snprintf(t, sizeof t, "%s\n%d / %d", s == TURN ? "right" : "forward", laps + 1, DEMO_TURNS);
  switch (s) {
    case IDLE:       drive(0, 0); show("READY", "push:demo\nhold:check", C_BLUE, SOLID); break;
    case START_WAIT: drive(0, 0); laps = 0; show("DEMO", "in 3 sec", C_GREEN, BLINK); break;
    case FORWARD:
    case TURN:       show("DEMO", t, C_GREEN, SOLID); break;
    case CHECK_M1:   show("M1", "right fwd", C_YELLOW, SOLID); break;
    case CHECK_M2:   show("M2", "left fwd", C_YELLOW, BLINK); break;
    case REMOTE:     drive(0, 0); armed = false; padLeft.dir = padRight.dir = 0; showRemote(); break;
    default:         break;
  }
  state = s; since = millis();        // 画面を描く時間は動作の時間に含めない
}
static void fault(const char* why, unsigned long half) {
  drive(0, 0); state = FAULT; since = millis(); show("STOP", why, C_RED, half);
}
static void noMotion() { fault("no Motion\npower sw?", SOLID); }
static void lostMotion() { fault("I2C error", FAST); }

void setup() {
  openBus();
  drive(0, 0);                        // 再起動したときも、まず止める
  Wire.end();                         // M5.begin() が同じポートのピンを設定するので、いったん閉じる
  auto cfg = M5.config();
  cfg.internal_imu = false;           // センサーは使わない
  cfg.fallback_board = m5::board_t::board_M5AtomS3Lite;   // 画面が見つからなければ Lite
  M5.begin(cfg);
  hasLed = M5.getBoard() == m5::board_t::board_M5AtomS3Lite;
  M5.Display.setBrightness(LCD_LEVEL);
  openBus();
  Serial.begin(115200);
  Serial.setTxTimeoutMs(0);           // PC が読んでいなくても待たない
  padBegin();
  enter(IDLE);
  if (!drive(0, 0)) noMotion();
  enableLoopWDT();                    // 固まったら再起動して止める
}

void loop() {
  M5.update();
  updateLed();
  // デモとモーターの確認の間だけ true。操縦中(REMOTE)のボタンは、待機中と同じ働き
  const bool running = state != IDLE && state != REMOTE && state != FAULT;

  if (M5.BtnA.wasPressed()) {
    swallow = running || state == FAULT;
    if (running) { enter(IDLE); return; }                 // 押した瞬間に止める
    if (state == FAULT) { if (drive(0, 0)) enter(IDLE); else noMotion(); return; }
    if (state == REMOTE) enter(REMOTE);                   // 止めてから、短い・長いを見分ける
  }
  if (!swallow && !running && state != FAULT && (M5.BtnA.wasClicked() || M5.BtnA.wasHold())) {
    if (!drive(0, 0)) { noMotion(); return; }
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
    case TURN:       left = LEFT_SPEED; right = -RIGHT_SPEED; if (t >= TURN_MS) next = ++laps >= DEMO_TURNS ? IDLE : PAUSE_T; break;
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
  if (!ok && (running || state == REMOTE)) { lostMotion(); return; }
  if (next != state) enter(next);

  static unsigned long lastLog = 0;
  if ((state == IDLE || state == FAULT) && now - lastLog >= 1000) {
    lastLog = now;
    Serial.printf("%s motion=%s display=%s\n", state == FAULT ? "STOP" : "READY", ok ? "ok" : "NG", hasLed ? "LED" : "LCD");
  }
  delay(5);
}
