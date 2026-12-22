import math
import xml.etree.ElementTree as ET

import pytest

from physlearn import tail
from physlearn.robots import IDS, LEGS, SERVOS, build, leg_angles, main, simulate, table

pytest.importorskip("mujoco")

import mujoco  # noqa: E402

UPPER = 0.35 + 0.05 + 2 * 0.1  # 上半身の胴 + 頭 + 腕 2 本 [kg]
MASS = {"flat": 0.29, "tail": 0.25 + 0.1 + 0.055 + 0.02 + 0.05 + 2 * 0.02, "cheironoid": 0.5 + 4 * 0.22 + UPPER,
        "myrminoid": 0.5 + 6 * 0.22 + UPPER, "arachnoid": 0.5 + 8 * 0.22 + UPPER, "erichthonoid": 0.9 + 2 * 0.2 + UPPER}
# 脚は 3 関節 × 本数、上半身は腰 1 + 腕 3 × 2、履帯は車輪 5 × 2
JOINTS = {"flat": 2, "tail": 3, "cheironoid": 19, "myrminoid": 25, "arachnoid": 31, "erichthonoid": 17}


@pytest.mark.parametrize("rid", IDS)
def test_mass_and_joints(rid):
    m = mujoco.MjModel.from_xml_string(build(rid))
    assert sum(m.body_mass) == pytest.approx(MASS[rid], rel=1e-4)
    assert m.njnt - 1 == JOINTS[rid] and m.nu == JOINTS[rid]
    feet = [m.geom(i).name for i in range(m.ngeom) if m.geom(i).name.endswith("_foot")]
    assert len(feet) == LEGS.get(rid, 0)


@pytest.mark.parametrize("rid", IDS)
def test_stands_and_walks_forward(rid):
    r = simulate(rid, seconds=2.0, stand=2.0)
    assert r["tilt"] < (45 if rid == "tail" else 15)  # 倒れていない（tail は前傾して走る）
    # tail は 2 秒のうち約 1 秒を起き上がりに使う
    assert r["forward"] > {"flat": 0.5, "tail": 0.1, "erichthonoid": 0.08}.get(rid, 0.08)
    assert abs(r["side"]) < 0.05


@pytest.mark.parametrize("side", ["l", "r"])
def test_leg_angles_move_foot_as_commanded(side):
    assert leg_angles(table(), 0, 0) == pytest.approx((0, 0, 0), abs=1e-9)
    m = mujoco.MjModel.from_xml_string(build("cheironoid"))
    d = mujoco.MjData(m)
    mujoco.mj_kinematics(m, d)
    before = d.geom(f"{side}0_foot").xpos.copy()
    for joint, q in zip(("yaw", "hip", "knee"), leg_angles(table(), 0.02, 0.01)):
        d.joint(f"{side}0_{joint}").qpos = q
    mujoco.mj_kinematics(m, d)
    assert d.geom(f"{side}0_foot").xpos - before == pytest.approx((0.02, 0, 0.01), abs=1e-6)


def test_servo_limits_and_gait_speed():
    for rid in IDS[2:]:
        m = mujoco.MjModel.from_xml_string(build(rid))
        for i in range(m.njnt):
            name = m.joint(i).name
            if name and not name.endswith("_wheel"):  # サーボの関節は範囲を持ち、立った姿勢 (0) を含む
                assert m.jnt_limited[i] and m.jnt_range[i][0] < 0 < m.jnt_range[i][1], name
        limit = {m.actuator(i).name: m.actuator_forcerange[i][1] for i in range(m.nu)}
        assert limit["waist"] == 1.5 and limit["l_elbow"] == 0.23
        if rid == "erichthonoid":
            assert sum(v for k, v in limit.items() if k.startswith("l") and k.endswith("_wheel")) == pytest.approx(0.38)
        else:
            r = simulate(rid, seconds=2.0)
            assert r["cmd_speed"] < SERVOS["leg"][1] and r["speed"] < SERVOS["leg"][1]


def test_tail_balances_and_stands_up():
    for mode in tail.MODES:
        ok, peak, back = tail.trial(mode, push=0.05)
        assert ok and back < 2.0, mode
    assert not tail.trial("fixed", gains=(0, 0, 0), push=0.05)[0]  # 制御なしでは倒れる（比較が空振りでない）
    assert tail.stand_up()[0]
    assert tail.parked_push_limit("moving", 1) > tail.parked_push_limit("none", 1)  # しっぽは止まるときの支え


def test_caster_tail_start_swung_at_once_pitches_more():
    assert tail.caster("start")[0] < 5
    assert tail.caster("start", math.radians(15))[0] > 10  # 11 章の「前の案」の結果


def test_main_writes_mjcf(tmp_path):
    out = tmp_path / "a.xml"
    main(["arachnoid", "--mjcf", str(out)])
    assert ET.parse(out).getroot().get("model") == "arachnoid"


def test_unknown_id():
    with pytest.raises(ValueError):
        build("centaur")
