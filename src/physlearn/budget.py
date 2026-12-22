"""発展編の 6 種類の見積もり: 質量 → 関節トルク → 電流 → 電圧の下がり → 電池の持ち時間（doc/robot/01-requirements.md）。

    uv run python -m physlearn.budget

寸法と質量は cad/dimensions.csv の「発展編」の行。部品の値は doc/research/2026-12-23-robot-parts.md。
静的な力の釣り合いだけの粗い見積もりで、実機で測った値は 1 つも無い。
"""

import math
from typing import NamedTuple

import numpy as np

from physlearn.cad import DEFAULT_PARTS
from physlearn.robots import GAIT, IDS, LEGS, STRIDE, _nominal_foot, table

G = 9.81
KGFCM = 0.0980665  # 1 kgf·cm [N·m]
MARGIN = 2.5  # 仮。静的なトルクに掛けて、必要なストールトルクにする


class Servo(NamedTuple):
    name: str
    volts: float  # 下の値を測った電圧 [V]
    stall: float  # ストールトルク [N·m]
    stall_current: float  # [A]
    no_load: float  # 無負荷で回る電流 [A]
    idle: float  # 止まっている電流 [A]
    rated: float | None = None  # 連続で出してよい目安（定格）[N·m]


C001 = Servo("STS3215-C001", 6.0, 16.5 * KGFCM, 2.0, 0.13, 0.006, 4 * KGFCM)
C018 = Servo("STS3215-C018", 12.0, 30 * KGFCM, 2.7, 0.18, 0.030, 10 * KGFCM)
SCS0009 = Servo("SCS0009", 6.0, 2.3 * KGFCM, 1.0, 0.15, 0.006)
# ストール電流は、秋月の資料の 1.4 A ではなく、別の資料の 2.5 A を使う（05 章: 1.4 A だと効率が 1 を超える）
MG996R = Servo("MG996R", 6.0, 11 * KGFCM, 2.5, 0.17, 0.010)
FT130 = Servo("FT-DC-130D", 6.0, 2 * KGFCM, 1.2, 0.20, 0.0)  # 秋月 113651 のモーター
MOTOR_20D = (3.9 * KGFCM, 2.9, 0.17, 0.0)  # 秋月 129378。採らなかった案（16 章が比べるのに使う）

# 電池: (公称の電圧 [V], 容量 [Ah])
LIFE_3S = (9.9, 2.0)  # 脚型。リチウムフェライト 3 セル（型番は未定。2000 mAh 以上を条件にする）
NIMH_5 = (6.0, 2.0)  # 無限軌道。ニッケル水素 単3 × 5
ALKALINE_4 = (6.0, 1.4)  # flat と tail。アルカリ単3 × 4（E91 の 500 mA の放電での読み取り）
BATTERY_USABLE = 0.8  # 使える割合（仮）
R_SUPPLY = 0.325  # 電池の内部抵抗 + 線やスイッチ [Ω]（05 章の Modelica と同じ仮の値）
ELECTRONICS = 0.05  # XIAO とドライバー基板 [A]（仮）
ROLL = 0.1  # 転がり抵抗の係数（仮）
SLOPE_FLAT, SLOPE_TRACK = math.radians(10), math.radians(20)  # 登る坂（仮）
TURN_MU = 0.6  # 履帯が旋回で横に滑るときの摩擦係数（仮）
TAIL_ANGLE, TAIL_TIME = math.radians(90), 0.7  # しっぽを振る角度と時間（仮）
SERVO_MASS = 0.055  # しっぽのサーボ [kg]


def upper_mass(t) -> float:
    return t["上半身の胴", "mass"] + t["頭", "mass"] + 2 * t["腕", "mass"]


def mass(robot_id, t) -> float:
    """全体の質量 [kg]。"""
    if robot_id in LEGS:
        n = LEGS[robot_id]
        return t[f"胴 {n}足", "mass"] + n * t["脚", "mass"] + upper_mass(t)
    if robot_id == "erichthonoid":
        return t["無限軌道の車台", "mass"] + 2 * t["履帯", "mass"] + upper_mass(t)
    flat = sum(p[1] for p in DEFAULT_PARTS) + 0.1  # sim の車体に電池 100 g（cad.py の想定）を足す
    if robot_id == "flat":
        return flat
    return flat + t["しっぽ", "rod_mass"] + t["しっぽ", "weight_mass"] + SERVO_MASS


def heaviest_load(robot_id, t) -> float:
    """接地している脚のうち、一番重い脚が受ける力 [N]。

    4 足のトロットは対角の 2 本で半分ずつ。6 足は中脚が片側に 1 本なので半分を受ける。
    8 足は 4 本が同じ硬さのばねと仮定する（力の釣り合いだけでは決まらない）。
    """
    n = LEGS[robot_id]
    weight = mass(robot_id, t) * G
    if n == 4:
        return weight / 2
    name = f"胴 {n}足"
    bx, by = t[name, "body_x"], t[name, "body_y"]
    com_x = upper_mass(t) * (bx / 2 - t["上半身の胴", "body_x"] / 2) / mass(robot_id, t)  # 上半身は胴の前端
    half_width = by / 2 + _nominal_foot(t)[0]
    _, *phases = GAIT[n]
    worst = 0.0
    for phase in (0.0, 0.5):
        feet = [((bx / 2 - 0.02) * (1 - 2 * i / (n // 2 - 1)), side * half_width)
                for side, offsets in zip((1, -1), phases) for i, offset in enumerate(offsets) if offset == phase]
        a = np.array([np.ones(len(feet)), *np.transpose(feet)])
        for dx in (-0.475 * STRIDE, 0.475 * STRIDE):  # 接地中に足が前後へ動く（13〜15 章の 40 点の計算の両端と同じ）
            worst = max(worst, (np.linalg.pinv(a) @ [weight, weight * (com_x + dx), 0]).max())
    return float(worst)


def leg_torque(robot_id, t) -> float:
    """ももが水平、すねが鉛直のときの、一番重い脚の股ピッチのトルク [N·m]。"""
    return heaviest_load(robot_id, t) * t["脚", "thigh"]


def track_forces(t) -> tuple[float, float]:
    """履帯 1 本の力 [N]: (坂を登る, その場で旋回する)。"""
    w = mass("erichthonoid", t) * G
    contact = t["履帯", "length"] - t["履帯", "height"]  # 接地している長さ（前後の車輪の中心の間隔）
    climb = w * (math.sin(SLOPE_TRACK) + ROLL * math.cos(SLOPE_TRACK)) / 2
    turn = ROLL * w / 2 + TURN_MU * w * contact / (4 * t["履帯", "track"])
    return climb, turn


def motor_current(torque, part) -> float:
    """直流モーターの直線の近似（MOTOR_20D の形）。トルク 0 で無負荷電流、ストールトルクでストール電流。"""
    stall_torque, stall_current, no_load, _ = part
    return no_load + torque / stall_torque * (stall_current - no_load)


def _current(torque, servo) -> float:
    return motor_current(torque, (servo.stall, servo.stall_current, servo.no_load, servo.idle))


def drive(robot_id, t):
    """一番重い所を受け持つアクチュエーター: (静的なトルク [N·m], 部品, 電池)。"""
    if robot_id in LEGS:
        return leg_torque(robot_id, t), C018, LIFE_3S
    if robot_id == "erichthonoid":  # 履帯はサーボを回転のモードで使う
        return max(track_forces(t)) * t["履帯", "height"] / 2, C001, NIMH_5
    r = 0.03  # 車輪の半径（sim の値、仮）
    f = mass(robot_id, t) * G * (math.sin(SLOPE_FLAT) + ROLL * math.cos(SLOPE_FLAT)) / 2
    return f * r, FT130, ALKALINE_4


def average_current(robot_id, t, leg=C018) -> float:
    """歩く・走るあいだの電池の平均の電流 [A]（仮定は 01 章）。leg は脚型の脚と腰のサーボ。"""
    arms = 6 * SCS0009.idle  # ほとんど力を出さない姿勢
    if robot_id in LEGS:
        n = LEGS[robot_id]
        # 接地している脚の股と膝が、同じトルクを出すとする。接地している脚の合計は、脚の数に依らない
        total = mass(robot_id, t) * G * t["脚", "thigh"]
        load = 2 * total / leg.stall * (leg.stall_current - leg.no_load)
        moving = 3 * n / 2 * leg.no_load  # 脚のサーボの半分が動いている
        return load + moving + 3 * n / 2 * leg.idle + leg.idle + arms + ELECTRONICS
    static, part, _ = drive(robot_id, t)
    current = 2 * _current(static, part) + ELECTRONICS  # 左右の 2 個。無限軌道は旋回し続けた場合
    if robot_id == "erichthonoid":
        current += C001.idle + arms
    if robot_id == "tail":
        current += MG996R.idle + tail_torque(t)[0] / MG996R.stall * MG996R.stall_current  # 水平で構え続けた場合
    return current


def stall_at(servo, volts) -> float:
    """電圧に比例するとみなしたストールトルク [N·m]（仮）。"""
    return servo.stall * volts / servo.volts


def bus_voltage(n, volts, resistance, servo) -> float:
    """n 個が同時に全力（回り始め）のときの、分岐点の電圧 [V]。"""
    return volts / (1 + n * resistance / (servo.volts / servo.stall_current))


def minutes(current, battery) -> float:
    return battery[1] * BATTERY_USABLE / current * 60


def tail_torque(t) -> tuple[float, float]:
    """しっぽの付け根: (水平で支えるトルク, 振るための角加速度のトルク) [N·m]。後者が胴への反作用になる。"""
    length, rod, tip = t["しっぽ", "length"], t["しっぽ", "rod_mass"], t["しっぽ", "weight_mass"]
    gravity = (rod * length / 2 + tip * length) * G
    inertia = rod * length**2 / 3 + tip * length**2
    accel = 4 * TAIL_ANGLE / TAIL_TIME**2  # 半分の時間で加速、半分で減速
    return gravity, inertia * accel


def joints(t):
    """付属の関節: [(名前, 静的 + 加速のトルク [N·m], 部品)]。"""
    arm = t["腕", "mass"] * G * (t["腕", "upper"] + t["腕", "forearm"]) / 2  # 腕を水平に伸ばす
    # 腰を前に 90 度倒した場合の重心の腕 [m]: 胴は中央、頭は胴の上、腕は肩から下がる（肩は胴の上端の 20 mm 下）
    h = t["上半身の胴", "body_z"]
    arm_com = h - 0.02 - (t["腕", "upper"] + t["腕", "forearm"]) / 2
    waist = G * (t["上半身の胴", "mass"] * h / 2 + t["頭", "mass"] * (h + t["頭", "radius"]) + 2 * t["腕", "mass"] * arm_com)
    return [("しっぽ", sum(tail_torque(t)), MG996R),
            ("肩（腕を水平）", arm, SCS0009),
            ("腰（前に倒した場合、C001・6 V）", waist, C001)]


def main():
    t = table()
    print("| id | 質量 [kg] | 静的 [N·m] | 必要 [N·m] | 部品 | 電池 [V] | ストール [N·m] | 歩行中の電圧 [V] | そのときのストール [N·m] | ストール/静的 | 平均 [A] | 持ち時間 [分] |")
    print("| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for rid in IDS:
        static, part, battery = drive(rid, t)
        current = average_current(rid, t)
        volts = battery[0] - current * R_SUPPLY
        print(f"| {rid} | {mass(rid, t):.2f} | {static:.3f} | {static * MARGIN:.3f} | {part.name} | {battery[0]} "
              f"| {stall_at(part, battery[0]):.3f} | {volts:.2f} | {stall_at(part, volts):.3f} "
              f"| {stall_at(part, volts) / static:.1f} | {current:.2f} | {minutes(current, battery):.0f} |")
    print()
    print("| 脚型 | 一番重い脚 [N] | 静的 [N·m] | C001 の歩行中のストール [N·m] | ストール/静的 | 定格 0.39 | C018 の歩行中のストール [N·m] | ストール/静的 | 定格 0.98 |")
    print("| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | --- |")
    for rid in LEGS:
        static = leg_torque(rid, t)
        cells = []
        for servo, battery in ((C001, NIMH_5), (C018, LIFE_3S)):
            stall = stall_at(servo, battery[0] - average_current(rid, t, servo) * R_SUPPLY)
            cells.append(f"{stall:.3f} | {stall / static:.1f} | {'内側' if static <= servo.rated else '超える'}")
        print(f"| {rid} | {heaviest_load(rid, t):.2f} | {static:.3f} | {cells[0]} | {cells[1]} |")
    print()
    print("| 関節 | トルク [N·m] | 必要 [N·m] | 部品 | ストール [N·m] | ストール/トルク |")
    print("| --- | ---: | ---: | --- | ---: | ---: |")
    for name, torque, servo in joints(t):
        print(f"| {name} | {torque:.3f} | {torque * MARGIN:.3f} | {servo.name} | {servo.stall:.3f} | {servo.stall / torque:.1f} |")
    print()
    print("| 同時に全力の脚サーボ | C001 6 V・0.325 Ω [V] | C001 6 V・0.125 Ω [V] | C018 9.9 V・0.325 Ω [V] | C018 9.9 V・0.125 Ω [V] |")
    print("| ---: | ---: | ---: | ---: | ---: |")
    for n in (1, 4, 12, 24):
        cells = [f"{bus_voltage(n, battery[0], r, servo):.2f}"
                 for servo, battery in ((C001, NIMH_5), (C018, LIFE_3S)) for r in (R_SUPPLY, 0.125)]
        print(f"| {n} | {' | '.join(cells)} |")
    climb, turn = track_forces(t)
    gravity, swing = tail_torque(t)
    print()
    print(f"履帯 1 本の力: 登坂 {climb:.2f} N、旋回 {turn:.2f} N")
    print(f"しっぽ: 支える {gravity:.3f} N·m、振る {swing:.3f} N·m（胴への反作用）")


if __name__ == "__main__":
    main()
