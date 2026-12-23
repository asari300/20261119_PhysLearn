"""firmware/xiao_servo_test を PC の g++ でコンパイルし、指令の解釈と停止を確かめる（Arduino の部分は偽物）。"""

import shutil
import subprocess
from pathlib import Path

import pytest

INO = Path(__file__).parents[1] / "firmware/xiao_servo_test/xiao_servo_test.ino"

ARDUINO_H = r"""
#pragma once
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#define ARDUINO_Seeed_XIAO_nRF52840_Sense 1
#define constrain(x, lo, hi) ((x) < (lo) ? (lo) : (x) > (hi) ? (hi) : (x))
const int D8 = 8, A4 = 4;
inline int adc = 0;
inline int analogRead(int) { return adc; }
inline unsigned long now_ms = 0;
inline unsigned long millis() { return now_ms; }
struct FakeSerial {
  std::string in;
  void begin(long) {}
  int available() { return in.size(); }
  char read() { char c = in[0]; in.erase(0, 1); return c; }
  int availableForWrite() { return 64; }
  void println(const char *s) { puts(s); }
};
inline FakeSerial Serial;
"""

SERVO_H = r"""
#include "Arduino.h"
struct Servo {
  bool on = false;
  void attach(int pin) { on = true; printf("attach %d\n", pin); }
  void detach() { on = false; puts("detach"); }
  bool attached() { return on; }
  void writeMicroseconds(long us) { printf("us %ld\n", us); }
};
"""

MAIN = r"""
#include "sketch.ino"
void send(unsigned long t, const char *s) { now_ms = t; Serial.in = s; loop(); }
#ifndef LOW_BATTERY
int main() {
  setup();
  send(1000, "");                       // 起動直後は何も出さない
  send(1000, "P 1500\n");               // 出力を始める
  send(1100, "P 9999\r\n");             // 上限に切る
  send(1200, "P 0\n");                  // 下限に切る
  send(1300, "P abc\n");                // 壊れた行はウォッチドッグを延長しない
  send(1401, "");                       // 最後の正しい指令から 201 ms で止まる
  send(2000, "P 1600\n");
  send(2000, "S\n");                    // すぐ止まる
  send(3000, "P 1500 1\n");             // 余分な字があれば捨てる
  send(3000, "P 123456789012345678\n"); // 長すぎる行
}
#else
int main() {
  const int good = 568, low = 379;      // 約 6.0 V と 4.0 V（分圧 1/3、3.6 V が 1023）
  adc = good;
  setup();
  send(1000, "P 1500\n");
  adc = low;
  send(1400, "P 1500\n");               // 0.5 秒たつまでは動かす
  send(1501, "");                       // 低いまま 0.5 秒を超えた: 止めて固定する
  send(1550, "P 1500\n");               // 送り続けても出力しない
  adc = good;
  send(3000, "P 1500\n");               // 電圧が戻っても、リセットまで断る
  send(3000, "S\n");
  low_battery = false; adc = low;       // リセット。起動した時点で低い
  puts("reset");
  setup();
  send(4000, "P 1500\n");
}
#endif
"""


def run(tmp_path, *flags):
    for name, text in {"Arduino.h": ARDUINO_H, "Servo.h": SERVO_H, "main.cpp": MAIN, "sketch.ino": INO.read_text()}.items():
        (tmp_path / name).write_text(text)
    subprocess.run(["g++", "-std=c++17", "-I.", *flags, "main.cpp", "-o", "main"], cwd=tmp_path, check=True)
    return subprocess.run(["./main"], cwd=tmp_path, check=True, capture_output=True, text=True).stdout.splitlines()


pytestmark = pytest.mark.skipif(shutil.which("g++") is None, reason="g++ が無い")


def test_servo_sketch_commands_and_watchdog(tmp_path):
    assert run(tmp_path) == [
        "attach 8", "us 1500",
        "us 2000",
        "us 1000",
        "# ERR bad line",
        "detach",
        "attach 8", "us 1600",
        "detach",
        "# ERR bad line",
        "# ERR line too long",
    ]


def test_servo_sketch_low_battery_latches(tmp_path):
    assert run(tmp_path, "-DVSENSE_STOP=4.4f", "-DLOW_BATTERY") == [
        "attach 8", "us 1500",
        "us 1500",
        "detach",
        "# ERR low battery",
        "# ERR low battery",
        "reset",
        "# ERR low battery",
    ]
