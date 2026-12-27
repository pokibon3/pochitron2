// 受信は 19 バイト固定: (チャンネル, 値) x 9 + 先頭 18 バイトの XOR。空きは 0xFF
// 公式ライブラリ 0.2.1 は使わない: Arduino 2.x の getValue() と型が合わず、値 255(最大)も捨てるため
#include <Arduino.h>
#include <BLE2902.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <atomic>
#include "config.h"
#include "pad.h"

static const char* SERVICE_UUID = "4fafc201-1fb5-459e-8fcc-c5c9c331914b";
static const char* CHAR_UUID = "beb5483e-36e1-4688-b7f5-ea07361b26a8";
constexpr int CHANNELS = 2;

// BLE のタスクが書き、loop() が読む
static std::atomic<bool> connected{false};
static std::atomic<int> values[CHANNELS] = {{-1}, {-1}};

static void clearValues() { for (auto& v : values) v = -1; }

class ServerEvents : public BLEServerCallbacks {
  void onConnect(BLEServer* s, esp_ble_gatts_cb_param_t* p) override {
    clearValues();
    connected = true;
    // 電波が切れてから切断と分かるまでを 2 秒にするよう頼む(決めるのはスマートフォン側)
    s->updateConnParams(p->connect.remote_bda, 12, 24, 0, 200);
  }
  void onDisconnect(BLEServer*) override {
    connected = false;
    clearValues();
    BLEDevice::startAdvertising();
  }
};

class WriteEvents : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic* c) override {
    const std::string d = c->getValue();
    if (d.size() != 19) return;
    uint8_t sum = 0;
    for (char b : d) sum ^= (uint8_t)b;
    if (sum != 0) return;             // チェックサムまで含めた XOR は 0 になる
    for (int i = 0; i < 18; i += 2) {
      const uint8_t ch = d[i];
      if (ch < CHANNELS) values[ch] = (uint8_t)d[i + 1];
    }
  }
};

void padBegin() {
  BLEDevice::init(PAD_NAME);
  BLEServer* server = BLEDevice::createServer();
  server->setCallbacks(new ServerEvents());
  BLEService* service = server->createService(SERVICE_UUID);
  BLECharacteristic* c = service->createCharacteristic(CHAR_UUID,
      BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_WRITE |
      BLECharacteristic::PROPERTY_WRITE_NR | BLECharacteristic::PROPERTY_NOTIFY);
  c->addDescriptor(new BLE2902());
  c->setCallbacks(new WriteEvents());
  service->start();
  BLEAdvertising* adv = BLEDevice::getAdvertising();
  adv->addServiceUUID(SERVICE_UUID);
  adv->setScanResponse(true);
  BLEDevice::startAdvertising();
}
bool padConnected() { return connected; }
int padValue(int ch) { return ch >= 0 && ch < CHANNELS ? values[ch].load() : -1; }
