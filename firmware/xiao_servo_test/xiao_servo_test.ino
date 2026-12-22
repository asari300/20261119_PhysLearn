// サーボ 1 個の動作確認（PWM サーボ）。指令の形と止まり方は xiao_imu_drive（doc/protocol.md）に合わせた。
// PC -> MCU: "P <us>"（パルス幅 µs。US_MIN..US_MAX に切る）/ "S"（停止 = パルスを止める）。
// MCU -> PC: "# ..." だけ。
// 低電圧の停止（分圧の抵抗を付けたときだけ）: 一度止まったら "P" を受けない。解除は電池を換えて XIAO をリセットする。
// 配線: 信号 D8、サーボの電源は電池から、GND は XIAO と共通。手順は doc/robot/09-build.md。
// 必要なライブラリ: Servo（Seeed nRF52 コア 1.1.13 に同梱）。

#include <Arduino.h>
#include <Servo.h>

#if !defined(ARDUINO_Seeed_XIAO_nRF52840_Sense)
#error "XIAO nRF52840 Sense を選ぶ"
#endif

const int PIN_SERVO = D8;                 // 03 章のしっぽと同じピン
const long US_MIN = 1000, US_MAX = 2000;  // 端まで回さない。実物がどこにも当たらないと確かめてから広げる
const unsigned long WATCHDOG_MS = 200;    // 指令がこれだけ途絶えたら停止
// 下限の電圧 [V]。0 は監視しない（分圧が無いと A4 は浮いていて読めない）。単3×4 で分圧を付けたら 4.4（仮）
#ifndef VSENSE_STOP
#define VSENSE_STOP 0.0f
#endif
const int PIN_VSENSE = A4;                             // 電池 + → 20 kΩ → A4 → 10 kΩ → GND
const float VSENSE_PER_COUNT = 3.6f / 1023.0f * 3.0f;  // コア 1.1.13 の既定の基準 3.6 V・10 bit、分圧 1/3
const unsigned long VSENSE_HOLD_MS = 500;              // 仮。突入電流の一瞬の落ち込みでは止めない

Servo servo;
unsigned long last_cmd_ms = 0, vsense_ok_ms = 0;
bool low_battery = false;  // 一度立ったら、リセットするまで戻さない
char buf[16];
size_t len = 0;
bool overflow = false;

void stopServo() {
  if (servo.attached()) servo.detach();
}

void moveServo(long us) {
  us = constrain(us, US_MIN, US_MAX);
  if (!servo.attached()) servo.attach(PIN_SERVO);
  servo.writeMicroseconds(us);
}

// PC が読まないとき書き込みで止まらないよう、入らない分は捨てる（xiao_imu_drive と同じ）
void say(const char *msg) {
  if (Serial.availableForWrite() > (int)strlen(msg) + 2) Serial.println(msg);
}

bool voltageOk() {
  return VSENSE_STOP <= 0 || analogRead(PIN_VSENSE) * VSENSE_PER_COUNT >= VSENSE_STOP;
}

void checkBattery() {
  if (voltageOk()) vsense_ok_ms = millis();
  else if (millis() - vsense_ok_ms > VSENSE_HOLD_MS) low_battery = true;
}

// 1 行を解釈する。壊れた行は捨てて "# ERR" を返すだけ（ウォッチドッグは延長しない）
void handleLine(char *s) {
  if (strcmp(s, "S") == 0) {
    stopServo();
    return;
  }
  if (s[0] == 'P' && s[1] == ' ') {
    char *end;
    long us = strtol(s + 2, &end, 10);
    if (end != s + 2 && *end == '\0') {
      if (low_battery) {  // ここで断る。出力してから止めると、指令のたびにパルスが出る
        say("# ERR low battery");
        return;
      }
      moveServo(us);
      last_cmd_ms = millis();
      return;
    }
  }
  say("# ERR bad line");
}

void readSerial() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      buf[len] = '\0';
      if (len > 0 && buf[len - 1] == '\r') buf[--len] = '\0';
      if (overflow) say("# ERR line too long");
      else if (len > 0) handleLine(buf);
      len = 0;
      overflow = false;
    } else if (len < sizeof(buf) - 1) {
      buf[len++] = c;
    } else {
      overflow = true;
    }
  }
}

void setup() {
  Serial.begin(115200);  // 起動時はパルスを出さない
  low_battery = !voltageOk();  // 起動した時点で低ければ、最初の指令から断る
}

void loop() {
  checkBattery();
  readSerial();
  if (low_battery || millis() - last_cmd_ms > WATCHDOG_MS) stopServo();
}
