"""発展編の 6 種類のロボットの MJCF を作り、開ループで動かす（寸法と質量は cad/dimensions.csv の「発展編」の行）。

    python -m physlearn.robots cheironoid                  # 質量・重心の高さ・関節の数と、数秒動かした結果
    python -m physlearn.robots cheironoid --mjcf out.xml   # MJCF を書き出す
    python -m physlearn.robots cheironoid --view           # mujoco.viewer で見る（GUI が要る）

tail の車体と制御は tail.py。脚の角度 0 が立った姿勢。ロボット同士の部品はぶつからない（床とだけ接触する）。どの値も仮で、実機は無い。
"""

import argparse
import csv
import math
import xml.etree.ElementTree as ET

from physlearn.cad import TABLE, to_mjcf

LEGS = {"cheironoid": 4, "myrminoid": 6, "arachnoid": 8}
IDS = ("flat", "tail", *LEGS, "erichthonoid")

# 型番と出典は doc/robot/03-circuit-parts.md と doc/research/2026-12-23-robot-parts.md
# 使う所: (sim のトルクの上限 [N·m], 無負荷の角速度 [rad/s])
SERVOS = {
    # 脚と腰: STS3215-C018（LiFe 9.9 V）。上限 1.5 は控えめ。速さは C001 の 6 V の値（C018 は 9.9 V で約 3.9）
    "leg": (1.5, 4.4),
    "arm": (0.23, 10.5),  # 腕: SCS0009（0.1 s/60°）
    "tail": (1.08, 7.0),  # しっぽ: MG996R（0.15 s/60°）
    "track": (0.38, 4.4),  # 履帯は片側 1 個の STS3215-C001 の速度モード。上限 0.38 は控えめ
}
# 立った姿勢を 0 とした関節の動く範囲 [度]。仮。自分の体にぶつからない程度で、今の歩き方は当たらない
JOINT_RANGE = {
    "yaw": (-30, 30), "hip": (-60, 60), "knee": (-45, 90), "waist": (-90, 90),
    "shoulder_pitch": (-150, 60), "shoulder_roll": (-5, 150), "elbow": (-135, 5),
}
LEG_RATED = 0.39  # STS3215-C001 の定格トルク [N·m]（6 V）。長く出し続けてよい目安。選んだ C018 は 0.98（07 章）
SERVO_KP = 20.0  # N·m/rad。仮
TRACK_WHEELS = 5  # 片側の車輪の数（履帯の近似）
THIGH0, SHIN0 = math.radians(30), math.radians(-80)  # 立った姿勢の、ももとすねの水平からの角度

# 歩き方の表: 脚の数 → (接地している時間の割合, 左の脚の位相 前→後, 右の脚の位相 前→後)
GAIT = {
    4: (0.5, (0.0, 0.5), (0.5, 0.0)),  # トロット（対角の 2 本ずつ）。クロールはトルクが上限の近くまで要った（07 章）
    6: (0.5, (0.0, 0.5, 0.0), (0.5, 0.0, 0.5)),  # 三脚
    8: (0.5, (0.0, 0.5, 0.0, 0.5), (0.5, 0.0, 0.5, 0.0)),  # 4 本ずつ交互
}
PERIOD, STRIDE, LIFT = 1.0, 0.04, 0.02  # 1 周期 [s]、歩幅 [m]、足を上げる高さ [m]
TRACK_SPEED = 0.1  # m/s
FLAT_DUTY = 0.6


def table(path=TABLE) -> dict:
    """{(物, item): SI の値}。「発展編」の行だけ。measured があればそれを使う。"""
    scale = {"mm": 1e-3, "g": 1e-3}
    with open(path, newline="", encoding="utf-8") as f:
        return {(r["part"].removeprefix("発展編 "), r["item"]): float(r["measured"] or r["value"]) * scale[r["unit"]]
                for r in csv.DictReader(f) if r["part"].startswith("発展編 ")}


def _s(*v) -> str:
    return " ".join(f"{x:.6g}" for x in v)


def _body(parent, name, pos, joint=None, axis=None):
    b = ET.SubElement(parent, "body", name=name, pos=_s(*pos))
    if joint:
        _joint(b, joint, axis)
    return b


def _joint(body, name, axis):
    j = ET.SubElement(body, "joint", name=name, type="hinge", axis=_s(*axis))
    for kind, limit in JOINT_RANGE.items():  # 車輪の名前はどれにも当たらない
        if name == kind or name.endswith("_" + kind):
            j.set("range", _s(*limit))


def _geom(body, type, mass, **kw):
    ET.SubElement(body, "geom", type=type, mass=_s(mass), **{k: v if isinstance(v, str) else _s(*v) for k, v in kw.items()})


def _servo(actuator, joint, kind="leg"):
    force = SERVOS[kind][0]
    ET.SubElement(actuator, "position", name=joint, joint=joint, kp=_s(SERVO_KP), forcerange=_s(-force, force))


def _upper_body(root_body, actuator, t, front, top):
    """4 台で共通の上半身。front は胴の前端の x、top は胴の上面の z（どちらも胴の中心から）。"""
    dx, dy, dz = (t["上半身の胴", k] for k in ("body_x", "body_y", "body_z"))
    torso = _body(root_body, "torso", (front - dx / 2, 0, top), "waist", (0, 0, 1))
    _geom(torso, "box", t["上半身の胴", "mass"], pos=(0, 0, dz / 2), size=(dx / 2, dy / 2, dz / 2))
    r = t["頭", "radius"]
    _geom(torso, "sphere", t["頭", "mass"], pos=(0, 0, dz + r), size=(r,))
    _servo(actuator, "waist")
    up, fore, m = t["腕", "upper"], t["腕", "forearm"], t["腕", "mass"]
    for side, s in (("l", 1), ("r", -1)):
        # 肩はピッチ → ロールの 2 軸（質量の無い中間の body は作れないので、同じ body に関節を 2 つ置く）
        arm = _body(torso, f"{side}_upper_arm", (0, s * (dy / 2 + 0.012), dz - 0.02), f"{side}_shoulder_pitch", (0, 1, 0))
        _joint(arm, f"{side}_shoulder_roll", (s, 0, 0))
        _geom(arm, "capsule", m / 2, fromto=(0, 0, 0, 0, 0, -up), size=(0.01,))
        lower = _body(arm, f"{side}_forearm", (0, 0, -up), f"{side}_elbow", (0, 1, 0))
        _geom(lower, "capsule", m / 2, fromto=(0, 0, 0, 0, 0, -fore), size=(0.01,))
        for j in ("shoulder_pitch", "shoulder_roll", "elbow"):
            _servo(actuator, f"{side}_{j}", "arm")


def _nominal_foot(t):
    """立った姿勢の足先。脚の付け根から (外へ, 上へ) [m]。"""
    l1, l2 = t["脚", "thigh"], t["脚", "shin"]
    return (t["脚", "coxa"] + l1 * math.cos(THIGH0) + l2 * math.cos(SHIN0),
            l1 * math.sin(THIGH0) + l2 * math.sin(SHIN0))


def _legs(root_body, actuator, t, n):
    """左右 n/2 本ずつの脚。付け根ヨー → ももピッチ → すねピッチ。正の角度は、足が前へ・上へ・すねが伸びる向き。"""
    name = f"胴 {n}足"
    bx, by = t[name, "body_x"], t[name, "body_y"]
    coxa, l1, l2, m = (t["脚", k] for k in ("coxa", "thigh", "shin", "mass"))
    half = n // 2
    for side, s in (("l", 1), ("r", -1)):
        for i in range(half):
            p = f"{side}{i}"
            x = (bx / 2 - 0.02) * (1 - 2 * i / (half - 1))  # 前から後ろへ等間隔
            hip = _body(root_body, f"{p}_coxa", (x, s * by / 2, 0), f"{p}_yaw", (0, 0, -s))
            _geom(hip, "capsule", m / 3, fromto=(0, 0, 0, 0, s * coxa, 0), size=(0.01,))
            knee = (0, s * l1 * math.cos(THIGH0), l1 * math.sin(THIGH0))
            thigh = _body(hip, f"{p}_thigh", (0, s * coxa, 0), f"{p}_hip", (s, 0, 0))
            _geom(thigh, "capsule", m / 3, fromto=(0, 0, 0, *knee), size=(0.01,))
            foot = (0, s * l2 * math.cos(SHIN0), l2 * math.sin(SHIN0))
            shin = _body(thigh, f"{p}_shin", knee, f"{p}_knee", (s, 0, 0))
            _geom(shin, "capsule", m / 3, fromto=(0, 0, 0, *foot), size=(0.008,))
            _geom(shin, "sphere", 0, pos=foot, size=(0.01,), name=f"{p}_foot")
            for j in ("yaw", "hip", "knee"):
                _servo(actuator, f"{p}_{j}")


def _tracks(root_body, actuator, t):
    """履帯の近似: 片側に TRACK_WHEELS 個の車輪を並べ、全部を同じ速さで回す。"""
    length, width, height, spacing, m = (t["履帯", k] for k in ("length", "width", "height", "track", "mass"))
    r = height / 2
    for side, s in (("l", 1), ("r", -1)):
        for i in range(TRACK_WHEELS):
            p = f"{side}{i}_wheel"
            x = (length / 2 - r) * (1 - 2 * i / (TRACK_WHEELS - 1))
            w = _body(root_body, p, (x, s * spacing / 2, 0), p, (0, 1, 0))
            w.find("joint").set("damping", "0")  # 脚の関節向けの既定の減衰を車輪には掛けない
            _geom(w, "cylinder", m / TRACK_WHEELS, zaxis=(0, 1, 0), size=(r, width / 2))
            force = SERVOS["track"][0] / TRACK_WHEELS  # 片側のモーターのトルクを車輪で等分する
            ET.SubElement(actuator, "velocity", name=p, joint=p, kv="0.2", forcerange=_s(-force, force))


def build(robot_id: str) -> str:
    """MJCF の文字列。robot_id は IDS のどれか。根の body は flat・tail が chassis、他は base。"""
    if robot_id not in IDS:
        raise ValueError(f"{robot_id!r}: {', '.join(IDS)} のどれか")
    if robot_id == "flat":
        return to_mjcf()
    if robot_id == "tail":  # 2 輪で立って釣り合いを取るので、車体も制御も tail.py にある
        from physlearn import tail

        return tail.build()
    t = table()
    root = ET.Element("mujoco", model=robot_id)
    ET.SubElement(root, "option", timestep="0.002", integrator="implicitfast")
    default = ET.SubElement(root, "default")
    ET.SubElement(default, "joint", damping="0.2", armature="0.002")
    ET.SubElement(default, "geom", contype="1", conaffinity="0")  # 床（conaffinity=1）とだけ接触する
    world = ET.SubElement(root, "worldbody")
    ET.SubElement(world, "light", pos="0 0 2")
    ET.SubElement(world, "geom", name="floor", type="plane", size="5 5 0.1", conaffinity="1")
    actuator = ET.SubElement(root, "actuator")
    n = LEGS.get(robot_id)
    name = f"胴 {n}足" if n else "無限軌道の車台"
    bx, by, bz, m = (t[name, k] for k in ("body_x", "body_y", "body_z", "mass"))
    z = 0.01 - _nominal_foot(t)[1] if n else t["履帯", "height"] / 2  # 足（半径 10 mm）か車輪が床に着く高さ
    base = _body(world, "base", (0, 0, z))
    ET.SubElement(base, "freejoint")
    _geom(base, "box", m, size=(bx / 2, by / 2, bz / 2))
    if n:
        _legs(base, actuator, t, n)
    else:
        _tracks(base, actuator, t)
    _upper_body(base, actuator, t, bx / 2, bz / 2)
    return ET.tostring(root, encoding="unicode")


def leg_angles(t, x, y):
    """足先を立った姿勢から前へ x、上へ y [m] 動かす関節角（ヨー, もも, すね）。逆運動学。"""
    coxa, l1, l2 = (t["脚", k] for k in ("coxa", "thigh", "shin"))
    out, z = _nominal_foot(t)
    z += y
    r = math.hypot(x, out) - coxa
    c = (r * r + z * z - l1 * l1 - l2 * l2) / (2 * l1 * l2)
    knee = -math.acos(max(-1.0, min(1.0, c)))
    thigh = math.atan2(z, r) - math.atan2(l2 * math.sin(knee), l1 + l2 * math.cos(knee))
    return math.atan2(x, out), thigh - THIGH0, knee - (SHIN0 - THIGH0)


def gait(t, n, time) -> dict:
    """時刻 time [s] の脚の関節の指令 {アクチュエーター名: 角度}。最初の 1 周期は歩幅を 0 から増やす。"""
    duty, *phases = GAIT[n]
    ramp = min(1.0, time / PERIOD)
    cmd, angles = {}, {}  # 同じ位相の脚は同じ角度なので、逆運動学は位相ごとに 1 回
    for side, offsets in zip("lr", phases):
        for i, off in enumerate(offsets):
            if off not in angles:
                p = (time / PERIOD + off) % 1.0
                if p < duty:  # 接地: 足を一定の速さで後ろへ
                    x, y = 0.5 - p / duty, 0.0
                else:  # 振り出し: 足を上げて前へ
                    u = (p - duty) / (1 - duty)
                    x, y = u - 0.5, math.sin(math.pi * u)
                angles[off] = leg_angles(t, ramp * STRIDE * x, ramp * LIFT * y)
            for j, q in zip(("yaw", "hip", "knee"), angles[off]):
                cmd[f"{side}{i}_{j}"] = q
    return cmd


def drive(robot_id, t, time) -> dict:
    """前へ進むための指令 {アクチュエーター名: 値}。書いていないアクチュエーターは 0（姿勢を保つ）。"""
    if robot_id in LEGS:
        return gait(t, LEGS[robot_id], time)
    if robot_id == "erichthonoid":
        w = TRACK_SPEED / (t["履帯", "height"] / 2)
        return {f"{s}{i}_wheel": w for s in "lr" for i in range(TRACK_WHEELS)}
    return {"left": FLAT_DUTY, "right": FLAT_DUTY}


def _mujoco():
    try:
        import mujoco
    except ImportError:
        raise SystemExit("mujoco が入っていない。`uv sync --extra mujoco` で入れる") from None
    return mujoco


def _apply(model, data, cmd):
    for name, v in cmd.items():
        data.actuator(name).ctrl = v


def simulate(robot_id, seconds=4.0, stand=1.0, xml=None) -> dict:
    """stand 秒立たせてから seconds 秒進ませる。距離は前向き (x) と横 (y)、傾きは胴の上向き軸と鉛直の角度。

    傾きとトルクの最大は立たせている間も含む。xml を渡すと、build(robot_id) の代わりにそれを動かす（値を変えて比べる用）。
    tail は制御が要るので tail.simulate に任せる（xml は使えない）。
    """
    if robot_id == "tail":
        from physlearn import tail

        return tail.simulate(seconds, stand)
    mujoco = _mujoco()
    model = mujoco.MjModel.from_xml_string(xml or build(robot_id))
    data = mujoco.MjData(model)
    t = table()
    tilt = torque = speed = cmd_speed = 0.0
    # 脚の関節（脚型だけ）のアクチュエーターと自由度の番号。トルクの二乗は歩いている間だけ足す
    legs = [i for i in range(model.nu) if model.actuator(i).name[1:2].isdigit() and robot_id in LEGS]
    dofs = [int(model.joint(model.actuator(i).name).dofadr[0]) for i in legs]
    square, steps, last = 0.0, 0, {}

    def run(duration, moving):
        nonlocal tilt, torque, speed, cmd_speed, square, steps, last
        start = data.time
        while data.time - start < duration - 1e-9:
            if moving:
                cmd = drive(robot_id, t, data.time - start)
                if legs and last:
                    cmd_speed = max(cmd_speed, max(abs(cmd[k] - last[k]) for k in cmd) / model.opt.timestep)
                last = cmd
                _apply(model, data, cmd)
            mujoco.mj_step(model, data)
            if moving and legs:
                speed = max(speed, float(abs(data.qvel[dofs]).max()))
                square = square + data.actuator_force[legs] ** 2
                steps += 1
            tilt = max(tilt, math.degrees(math.acos(min(1.0, data.xmat[1][8]))))
            torque = max(torque, *abs(data.actuator_force))

    run(stand, False)
    mujoco.mj_forward(model, data)
    height = float(data.subtree_com[1][2])
    x0, y0 = data.qpos[:2]
    run(seconds, True)
    out = {"mass": float(sum(model.body_mass)), "com_height": height, "joints": model.njnt - 1,
           "forward": float(data.qpos[0] - x0), "side": float(data.qpos[1] - y0),
           "tilt": tilt, "torque": float(torque)}
    if legs:  # speed・cmd_speed は脚の関節の角速度の最大、rms は二乗平均が一番大きい関節の値
        out.update(speed=speed, cmd_speed=cmd_speed, rms=float(math.sqrt(max(square) / steps)))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m physlearn.robots", description="発展編のロボットを MuJoCo で動かす")
    ap.add_argument("id", choices=IDS)
    ap.add_argument("--mjcf", metavar="FILE", help="MJCF を書き出して終わる")
    ap.add_argument("--view", action="store_true", help="mujoco.viewer で見る")
    args = ap.parse_args(argv)
    if args.mjcf:
        with open(args.mjcf, "w", encoding="utf-8") as f:
            f.write(build(args.id))
        print(f"{args.mjcf} に {args.id} の MJCF を書いた")
        return
    if args.view:
        return view(args.id)
    r = simulate(args.id)
    print(f"{args.id}: 質量 {r['mass']:.3f} kg、重心の高さ {r['com_height'] * 1000:.0f} mm、関節 {r['joints']}")
    print(f"4 秒動かした: 前へ {r['forward']:.3f} m、横へ {r['side']:+.3f} m、胴の傾きの最大 {r['tilt']:.1f} 度、"
          f"トルクの最大 {r['torque']:.2f} N·m")
    if args.id in LEGS:
        print(f"脚の関節: 速さの最大 {r['speed']:.2f} rad/s（指令は {r['cmd_speed']:.2f}、サーボの無負荷は {SERVOS['leg'][1]}）、"
              f"トルクの二乗平均が一番大きい関節 {r['rms']:.2f} N·m（定格 {LEG_RATED}）")
    if args.id == "tail":
        from physlearn import tail

        tail.report()


def view(robot_id):
    mujoco = _mujoco()
    import time

    import mujoco.viewer

    robot = None
    if robot_id == "tail":  # 立たせ続けるのに毎周期の制御が要る
        from physlearn import tail

        robot = tail.Robot()
        model, data = robot.model, robot.data
    else:
        model = mujoco.MjModel.from_xml_string(build(robot_id))
        data = mujoco.MjData(model)
    t = table()
    with mujoco.viewer.launch_passive(model, data) as v:
        while v.is_running():
            tic = time.monotonic()
            if robot:
                robot.control(0.3 if data.time > 1.0 else 0.0)
            elif data.time > 1.0:
                _apply(model, data, drive(robot_id, t, data.time - 1.0))
            mujoco.mj_step(model, data, nstep=5)
            v.sync()
            time.sleep(max(0.0, 5 * model.opt.timestep - (time.monotonic() - tic)))


if __name__ == "__main__":
    main()
