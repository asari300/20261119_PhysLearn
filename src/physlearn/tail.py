"""発展編の `tail`: 2 輪だけで立つロボット。止まるときはしっぽの先を床に着け、走るときは上げて釣り合いに使う。

    python -m physlearn.robots tail   # しっぽ無し・固定・動かす、の比較
    python -m physlearn.tail --tune   # 制御のゲインを探し直す（数分かかる）

制御は胴の傾きと角速度の線形フィードバック。車輪には duty（10 ms ごと）、しっぽには目標の角度（MG996R は PWM で角度だけを受ける。20 ms ごと）を送る。
センサーは理想で、指令は 1 周期 (10 ms) 遅れて届く。どの値も仮。
"""

import argparse
import functools
import math
import os
import random
import xml.etree.ElementTree as ET
from multiprocessing import Pool

from physlearn.cad import dimension, to_mjcf
from physlearn.robots import SERVOS, _geom, _mujoco, _s, table

MODES = ("none", "fixed", "moving")  # しっぽ無し / 走るときの角度で固定 / サーボで動かす
HOLD = math.radians(30)  # 走るときのしっぽの角度（胴から見て。正は先が上）
STALL, SPEED = SERVOS["tail"]  # MG996R の停動トルク [N·m] と無負荷の角速度 [rad/s]
DT, DELAY = 0.01, 1  # 制御の周期 [s] と、指令が遅れる周期の数
NO_LOAD = 30.0  # 車輪のモーターの無負荷の角速度 [rad/s]（models/diffdrive.xml の 0.05 / 0.0016667）
SERVO_EVERY = 2  # しっぽの角度の指令は 2 周期に 1 回（PWM の 20 ms）
FALL = math.radians(40)  # 釣り合いの角度からこれだけ離れたら「倒れた」
SPEED_BAND = 0.2  # m/s。車輪の速さが指令からこれ以内でなければ失敗
SERVO_GAIN = 10.0  # サーボの中の位置の制御（duty/rad）。角度のずれ 5.7 度で全力。仮
TAIL_RANGE = (math.radians(-45), math.radians(100))  # しっぽの動く範囲
# --tune が選んだゲイン。車輪: (傾き, 角速度, 車輪の速さ)。moving はしっぽの目標の角度の (傾き, 角速度) が続く
GAINS = {
    "none": (5.06, 0.392, 0.0435),
    "fixed": (7.22, 0.663, 0.0497),
    "moving": (5.36, 0.393, 0.0221, 1.47, 0.00132),
}
RANGES = ((1, 40, True), (0.03, 4, True), (0.001, 0.3, True), (-1, 3, False), (-0.05, 0.05, False))


def build(mode="moving", hold=HOLD, stall=STALL, servo_speed=SPEED, length=None, tip=None) -> str:
    """MJCF の文字列。車輪とモーターは基礎編の diffdrive のまま、キャスターを外して胴を縦に起こす。

    stall [N·m]・servo_speed [rad/s] はしっぽのサーボ、length [m]・tip [kg] はしっぽの長さと先のおもり（指定が無ければ寸法表）。
    """
    t = table()
    root = ET.fromstring(to_mjcf())
    chassis = root.find(".//body[@name='chassis']")
    for g in chassis.findall("geom"):
        if g.get("name", "").startswith("caster"):
            chassis.remove(g)
    bx, by, bz, m = (t["しっぽ付きの胴", k] for k in ("body_x", "body_y", "body_z", "mass"))
    chassis.find("geom[@name='body']").attrib.update(size=_s(bx / 2, by / 2, bz / 2), pos=_s(0, 0, bz / 2), mass=_s(m))
    cx, cy, cz, z, m = (t["しっぽ付きの電池", k] for k in ("body_x", "body_y", "body_z", "center_z", "mass"))
    _geom(chassis, "box", m, name="battery", pos=(0, 0, z), size=(cx / 2, cy / 2, cz / 2))
    if mode != "none":
        length = t["しっぽ", "length"] if length is None else length
        pivot = (t["しっぽ", "pivot_x"], 0, t["しっぽ", "pivot_z"])
        _geom(chassis, "box", t["しっぽ", "servo_mass"], name="servo", pos=pivot, size=(0.01, 0.02, 0.02))
        tail = ET.SubElement(chassis, "body", name="tail", pos=_s(*pivot))
        if mode == "moving":
            ET.SubElement(tail, "joint", name="tail", type="hinge", axis="0 1 0", limited="true",
                          range=_s(*map(math.degrees, TAIL_RANGE)))
            # DC モーターと同じ形: トルク = stall * duty - stall / speed * 角速度
            ET.SubElement(root.find("actuator"), "general", name="tail", joint="tail", ctrlrange="-1 1", ctrllimited="true",
                          gainprm=_s(stall), biastype="affine", biasprm=_s(0, 0, -stall / servo_speed))
        else:
            tail.set("euler", _s(0, math.degrees(hold), 0))
        _geom(tail, "capsule", t["しっぽ", "rod_mass"], fromto=(0, 0, 0, -length, 0, 0), size=(0.004,))
        _geom(tail, "sphere", t["しっぽ", "weight_mass"] if tip is None else tip, name="tip", pos=(-length, 0, 0), size=(0.015,))
    return ET.tostring(root, encoding="unicode")


@functools.lru_cache(maxsize=16)
def _model(mode, hold, kw):
    """同じ形のモデルは 1 回だけ作る（探索では何万回も使う）。モデルは書き換えない。"""
    return _mujoco().MjModel.from_xml_string(build(mode, hold, **dict(kw)))


class Robot:
    """1 台ぶんのモデルと状態。θ0 は重心が車軸の真上に来る胴の前傾角。"""

    def __init__(self, mode="moving", gains=None, hold=HOLD, **kw):
        self.mujoco = _mujoco()
        self.mode, self.hold, self.gains = mode, hold, gains or GAINS[mode]
        self.model = m = _model(mode, hold, tuple(sorted(kw.items())))
        self.data = d = self.mujoco.MjData(m)
        self.r = dimension("wheel_radius")
        t = table()
        self.height, self.pivot_z = t["しっぽ付きの胴", "body_z"], t["しっぽ", "pivot_z"]
        self.length = kw.get("length") or t["しっぽ", "length"]
        if mode == "moving":
            self.tail_q = int(m.joint("tail").qposadr[0])
            d.qpos[self.tail_q] = hold
        self.mujoco.mj_forward(m, d)
        ids = [i for i in range(1, m.nbody) if "wheel" not in m.body(i).name]
        com = sum(m.body_mass[i] * d.xipos[i] for i in ids) / sum(m.body_mass[i] for i in ids)
        self.theta0 = math.atan2(-com[0], com[2] - self.r)
        d.qpos[3:7] = (math.cos(self.theta0 / 2), 0, math.sin(self.theta0 / 2), 0)  # 釣り合いの姿勢から始める
        self.mujoco.mj_forward(m, d)
        self.target = hold  # しっぽの目標の角度
        self.count = 0
        self.queue = [(0.0, 0.0, hold)] * DELAY

    def lean(self) -> float:
        """胴の前傾角 [rad]（前へ傾くと正）。"""
        x = self.data.xmat[1]
        return math.atan2(x[2], x[8])

    def control(self, v_ref=0.0):
        d = self.data
        e, rate = self.lean() - self.theta0, float(d.sensor("gyro").data[1])
        omega = 0.5 * float(d.joint("left").qvel[0] + d.joint("right").qvel[0])
        k_lean, k_rate, k_wheel = self.gains[:3]
        # omega / NO_LOAD は逆起電力の打ち消し。無いと車輪の速さのゲインが 1 / NO_LOAD より小さいとき、指令と逆向きに走る
        wheel = max(-1.0, min(1.0, k_lean * e + k_rate * rate + k_wheel * (omega - v_ref / self.r) + omega / NO_LOAD))
        target = self.hold
        if self.mode == "moving":  # 前へ傾くほどしっぽを上げ、反動で胴を起こす
            if self.count % SERVO_EVERY == 0:
                t_lean, t_rate = self.gains[3:]
                target = max(TAIL_RANGE[0], min(TAIL_RANGE[1], self.hold + t_lean * e + t_rate * rate))
            else:
                target = self.queue[-1][2]  # 前の指令のまま
        self.count += 1
        self.queue.append((wheel, wheel, target))
        d.ctrl[0], d.ctrl[1], self.target = self.queue.pop(0)

    def park_angle(self) -> float:
        """胴が鉛直のとき、しっぽの先が床に着く角度 [rad]。"""
        return -math.asin((self.r + self.pivot_z - 0.015) / self.length)  # 0.015 は先の球の半径

    def park_pose(self):
        """胴を立て、しっぽの先を床に着けた姿勢にする。"""
        self.data.qpos[3:7] = (1, 0, 0, 0)
        if self.mode == "moving":
            self.data.joint("tail").qpos = self.park_angle()
        self.mujoco.mj_forward(self.model, self.data)

    def park(self):
        """車輪の制御を切り、しっぽを床に着ける角度に保つ。"""
        self.data.ctrl[:2] = 0
        self.target = self.park_angle()

    def step(self):
        """1 制御周期ぶん進める。角度のサーボの中の位置の制御は、物理の 1 刻みごとに回す。"""
        d = self.data
        for _ in range(round(DT / self.model.opt.timestep)):
            if self.mode == "moving":
                d.ctrl[2] = max(-1.0, min(1.0, SERVO_GAIN * float(self.target - d.qpos[self.tail_q])))
            self.mujoco.mj_step(self.model, d)

    def rise(self) -> bool:
        """しっぽを着いた姿勢から、しっぽで床を押して胴を釣り合いの前傾角の近くまで起こす。→ 届いたか。"""
        self.data.ctrl[:2] = 0
        for n in range(round(1.5 / DT)):
            if self.lean() > self.theta0 - math.radians(3):
                self.queue = [(0.0, 0.0, self.target)] * DELAY
                return True
            self.target = max(TAIL_RANGE[0], self.park_angle() - math.radians(60) * n * DT)  # 60 度/s で押し下げる
            self.step()
        return False

    def push(self, impulse):
        """胴の上端を水平に押す力積 impulse [N·s]（前が正）を、1 周期ぶんの力にして掛ける。0 なら力を消す。"""
        f = impulse / DT
        arm = self.r + self.height * math.cos(self.lean()) - self.data.xipos[1][2]
        self.data.xfrc_applied[1] = (f, 0, 0, 0, f * arm, 0)


    def speed(self) -> float:
        """車輪の回転から読んだ、前向きの速さ [m/s]。"""
        d = self.data
        return 0.5 * float(d.joint("left").qvel[0] + d.joint("right").qvel[0]) * self.r


def trial(mode, gains=None, push=0.0, speed=0.0, seconds=4.0, **kw) -> tuple[bool, float, float]:
    """釣り合いの姿勢から 0.5 s 後に外乱を与える。→ (成功, 傾きのずれの最大 [度], 復帰の時間 [s])。

    push: 胴の上端への力積 [N·s]。speed: この速さ [m/s] へ急発進し、0.5 + 1.5 = 2.0 s で急停止する。
    成功は、倒れず、最後に（急発進のときは急停止の直前にも）車輪の速さが指令から SPEED_BAND 以内。
    復帰の時間は、最後の指令の変化か押しから、傾きが 2 度以内かつ速さが指令から 0.1 m/s 以内に収まるまで。
    """
    robot = Robot(mode, gains, **kw)
    start = 2.0 if speed else 0.5
    peak = last = 0.0
    reached = True
    for n in range(round(seconds / DT)):
        t = n * DT
        goal = speed if 0.5 <= t < 2.0 else 0.0
        robot.control(goal)
        robot.push(push if n == round(0.5 / DT) else 0.0)
        robot.step()
        e, miss = abs(robot.lean() - robot.theta0), abs(robot.speed() - goal)
        if e > FALL:
            return False, math.degrees(e), math.inf
        if t >= 0.5:
            peak = max(peak, e)
        if t >= start and (e > math.radians(2) or miss > 0.1):
            last = t + DT - start
        if speed and n == round(2.0 / DT) - 1:
            reached = miss < SPEED_BAND
    return reached and miss < SPEED_BAND, math.degrees(peak), last


def _largest(ok, step, top) -> float:
    """step ずつ大きくして、最初に失敗する手前の値を返す。成否は単調とは限らないので、二分法は使わない。"""
    for k in range(1, top + 1):
        if not ok(k * step):
            return (k - 1) * step
    return top * step


def push_limit(mode, gains=None, sign=1, step=0.01, top=100, **kw) -> float:
    """それ以下の力積すべてで成功する、最大の力積 [N·s]。sign は押す向き（+1 前、-1 後ろ）。"""
    return _largest(lambda j: trial(mode, gains, push=sign * j, **kw)[0], step, top)


def stand_up(gains=None, seconds=3.0) -> tuple[bool, float]:
    """しっぽを着いて止まった姿勢から、しっぽで起きて釣り合いに移る。→ (立てた, かかった時間 [s])。"""
    robot = Robot("moving", gains)
    robot.park_pose()
    for _ in range(100):
        robot.park()
        robot.step()
    t0 = float(robot.data.time)
    if not robot.rise():
        return False, math.inf
    last = float(robot.data.time) - t0
    for _ in range(round(seconds / DT)):
        robot.control()
        robot.step()
        if abs(robot.lean() - robot.theta0) > FALL:
            return False, math.inf
        if abs(robot.lean() - robot.theta0) > math.radians(2) or abs(robot.speed()) > 0.1:
            last = float(robot.data.time) - t0
    return float(robot.data.time) - t0 - last > 0.5, last


def parked_push_limit(mode, sign, step=0.005, top=300, **kw) -> float:
    """止まった姿勢（車輪の制御なし）で、それ以下の力積すべてで倒れない最大の力積 [N·s]。"""

    def ok(j):
        robot = Robot(mode, **kw)
        robot.park_pose()
        for n in range(300):
            robot.park()
            robot.push(sign * j if n == 100 else 0.0)
            robot.step()
            if abs(robot.lean()) > math.radians(45):
                return False
        return True

    return _largest(ok, step, top)


def simulate(seconds=4.0, stand=1.0, speed=0.3) -> dict:
    """robots.simulate と同じ形の結果。stand 秒しっぽを着いて止まり、しっぽで起きてから speed [m/s] で seconds 秒進む。"""
    robot = Robot("moving")
    robot.park_pose()
    d, m = robot.data, robot.model
    tilt = torque = 0.0

    def watch():
        nonlocal tilt, torque
        tilt = max(tilt, math.degrees(math.acos(min(1.0, d.xmat[1][8]))))
        torque = max(torque, *abs(d.actuator_force))

    for _ in range(round(stand / DT)):
        robot.park()
        robot.step()
        watch()
    x0, y0 = d.qpos[:2]
    height = float(d.subtree_com[1][2])
    start = d.time
    robot.rise()
    while d.time - start < seconds - 1e-9:
        robot.control(speed)
        robot.step()
        watch()
    return {"mass": float(sum(m.body_mass)), "com_height": height, "joints": m.njnt - 1, "forward": float(d.qpos[0] - x0),
            "side": float(d.qpos[1] - y0), "tilt": tilt, "torque": float(torque)}


def report():
    """外乱を同じにして 3 通りを比べる（11 章の表）。"""
    print(f"釣り合いの前傾角 {math.degrees(Robot('moving').theta0):.1f} 度")
    for mode, label in zip(MODES, ("しっぽ無し", "固定", "動かす")):
        _, peak, back = trial(mode, push=0.1)
        _, peak_back, back_back = trial(mode, push=-0.1)
        _, v_peak, v_back = trial(mode, speed=0.3)
        print(f"{label}: 押し 0.1 N·s で {max(peak, peak_back):.1f} 度・{max(back, back_back):.2f} s、"
              f"急発進と急停止 0.3 m/s で {v_peak:.1f} 度・{v_back:.2f} s、"
              f"耐える力積 前 {push_limit(mode, sign=1):.2f} 後 {push_limit(mode, sign=-1):.2f} N·s")
    for mode, label in (("none", "しっぽ無し"), ("moving", "しっぽを着く")):
        print(f"止まっている（{label}、車輪は自由）: 耐える力積 前 {parked_push_limit(mode, 1):.3f} 後 {parked_push_limit(mode, -1):.3f} N·s")
    ok, seconds = stand_up()
    print(f"しっぽを着いた姿勢から立ち上がる: {'できた' if ok else 'できない'}（{seconds:.2f} s）")


def caster(case: str, swing=None, ramp=0.0) -> tuple[float, float]:
    """前の案（flat の後ろにしっぽを足しただけ。キャスターが前後にある）の急発進・急停止。→ (ピッチの最大 [度], 1 s の距離 [m])。

    case は "start" か "stop"（duty 1 → -1）。しっぽは HOLD で構え、swing [rad] を渡すと ramp 秒かけて（0 なら一気に）動かす。
    """
    mujoco = _mujoco()
    t = table()
    root = ET.fromstring(to_mjcf())
    tail = ET.SubElement(root.find(".//body[@name='chassis']"), "body", name="tail", pos="-0.06 0 0.01")
    ET.SubElement(tail, "joint", name="tail", type="hinge", axis="0 1 0")
    _geom(tail, "capsule", t["しっぽ", "rod_mass"], fromto=(0, 0, 0, -t["しっぽ", "length"], 0, 0), size=(0.004,))
    _geom(tail, "sphere", t["しっぽ", "weight_mass"], pos=(-t["しっぽ", "length"], 0, 0), size=(0.015,))
    ET.SubElement(root.find("actuator"), "position", name="tail", joint="tail", kp="20", forcerange="-1.5 1.5")
    model = mujoco.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
    data = mujoco.MjData(model)
    data.joint("tail").qpos = HOLD

    def run(duration, duty, move=False):
        data.ctrl[:] = (duty, duty, HOLD)
        x0, t0, peak = data.qpos[0], data.time, 0.0
        for _ in range(round(duration / model.opt.timestep)):
            if move:
                k = min(1.0, (data.time - t0) / ramp) if ramp else 1.0
                data.ctrl[2] = HOLD + k * (swing - HOLD)
            mujoco.mj_step(model, data)
            peak = max(peak, abs(math.degrees(math.asin(data.xmat[1][6]))))  # xmat[6] は胴の前向き軸の z 成分
        return peak, float(data.qpos[0] - x0)

    run(0.5, 0.0)
    if case == "stop":
        run(1.0, 1.0)
    return run(1.0, 1.0 if case == "start" else -1.0, swing is not None)


def score(job) -> tuple:
    """--tune の目的関数。3 通りとも同じ。耐える力積が大きく、戻りが速く、傾きが小さいほど高い。"""
    mode, gains = job
    limit = min(push_limit(mode, gains, sign, step=0.02, top=50) for sign in (1, -1))
    runs = [trial(mode, gains, push=0.08), trial(mode, gains, push=-0.08), trial(mode, gains, speed=0.3)]
    failed = sum(not ok for ok, _, _ in runs)
    if failed:
        return (limit * 10 - 10 * failed, gains)
    return (limit * 10 - max(back for _, _, back in runs) - max(peak for _, peak, _ in runs) / 20, gains)


def tune(mode, pool, start=None, samples=60, rounds=12, elite=10, seed=1) -> tuple:
    """クロスエントロピー法: samples 組を試し、良い elite 組の平均と散らばりから次の組を作る。→ (score, ゲイン)。

    start を渡すと、そのゲインの周りを狭く探す。
    """
    rng = random.Random(seed)
    ranges = RANGES if mode == "moving" else RANGES[:3]
    ranges = [(math.log(a), math.log(b), True) if log else (a, b, False) for a, b, log in ranges]  # 対数の欄は対数で探す
    if start:
        mean = [math.log(v) if log else v for v, (_, _, log) in zip(start, ranges)]
        std = [(b - a) / 10 for a, b, _ in ranges]
    else:
        mean = [(a + b) / 2 for a, b, _ in ranges]
        std = [(b - a) / 3 for a, b, _ in ranges]
    best = None
    for _ in range(rounds):
        points = [[min(b, max(a, rng.gauss(m, sd))) for (a, b, _), m, sd in zip(ranges, mean, std)] for _ in range(samples)]
        gains = [tuple(math.exp(v) if log else v for v, (_, _, log) in zip(p, ranges)) for p in points]
        results = pool.map(score, [(mode, g) for g in gains])
        order = sorted(range(samples), key=lambda i: results[i], reverse=True)
        best = max(best, results[order[0]]) if best else results[order[0]]
        for k in range(len(ranges)):
            values = [points[i][k] for i in order[:elite]]
            mean[k] = sum(values) / elite
            std[k] = math.sqrt(sum((v - mean[k]) ** 2 for v in values) / elite) + 0.01 * (ranges[k][1] - ranges[k][0])
    return best


def tune_all(pool) -> dict:
    """3 通りを同じ手順で合わせる: 1 段目は全域、2 段目は一番良い所の周り。試す数は 3 通りで同じ。

    moving は、2 段目の出発点の候補に「固定の解 + しっぽのゲイン 0」も入れる（固定とほぼ同じ動き）。
    """
    best = {}
    for mode in MODES:
        first = tune(mode, pool)
        candidates = [first]
        if mode == "moving":
            candidates.append(score((mode, best["fixed"][1] + (0.0, 0.0))))
        candidates.append(tune(mode, pool, start=max(candidates)[1], rounds=6, seed=2))
        best[mode] = max(candidates)
        value, gains = best[mode]
        print(f'    "{mode}": ({", ".join(f"{g:.3g}" for g in gains)}),  # score {value:.2f}', flush=True)
    return best


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m physlearn.tail", description="しっぽ付きのロボットの比較とゲインの探索")
    ap.add_argument("--tune", action="store_true", help="ゲインを探し直して表示する")
    args = ap.parse_args(argv)
    if not args.tune:
        return report()
    _mujoco()
    with Pool(max(1, (os.cpu_count() or 2) // 2)) as pool:
        tune_all(pool)


if __name__ == "__main__":
    main()
