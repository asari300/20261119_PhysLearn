"""発展編 05 章の Modelica モデルを、手計算と比べる。omc が無い環境では飛ばす。"""

import importlib.util
import re
import shutil
from pathlib import Path

import numpy as np
import pytest

pytestmark = pytest.mark.skipif(not shutil.which("omc"), reason="omc (OpenModelica) が無い")

PATH = Path(__file__).resolve().parents[1] / "modelica" / "plot_robot.py"
spec = importlib.util.spec_from_file_location("plot_robot", PATH)
pr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pr)


@pytest.fixture(scope="module")
def out(tmp_path_factory):
    d = tmp_path_factory.mktemp("omc")
    pr.build(d)
    yield d
    shutil.rmtree(d)  # /tmp が小さい環境で生成物（数十 MB）を残さない


@pytest.mark.parametrize("model, tau, istall, speed, i0", [
    ("ServoBench", 30, 2.7, 0.222, 0.18),  # C018 の 12 V の欄
    ("BenchC001", 16.5, 2.0, 0.238, 0.13),  # C001 の 6 V の欄
])
def test_bench_returns_datasheet_values(out, model, tau, istall, speed, i0):
    d = pr.run(out, model)
    assert d["tauOut"][-1] == pytest.approx(tau * 9.80665 / 100, rel=1e-3)
    assert d["stall.ind.i"][-1] == pytest.approx(istall, rel=1e-3)
    assert d["free.fric.w"][-1] == pytest.approx(np.pi / 3 / speed, rel=1e-3)
    assert d["free.ind.i"][-1] == pytest.approx(i0, rel=1e-3)


def test_bench_matches_other_voltage_column(out):
    # C001 の 6 V の欄から作った定数が、仕様書の 7.4 V の欄も 1 割以内で言い当てる
    d = pr.run(out, "BenchC001", vScale=7.4 / 6)
    assert d["tauOut"][-1] == pytest.approx(19.5 * 9.80665 / 100, rel=0.1)
    assert d["stall.ind.i"][-1] == pytest.approx(2.5, rel=0.1)
    assert d["free.fric.w"][-1] == pytest.approx(np.pi / 3 / 0.192, rel=0.1)


@pytest.mark.parametrize("model, voc, r", [("LegJoint", 9.9, 12 / 2.7), ("LegC001", 6.0, 6 / 2.0)])
def test_leg_sag_and_energy(out, model, voc, r):
    for n in (1, 12, 24):
        d = pr.run(out, model, N=n)
        # 目標を変えた直後は速さ 0・duty 1: i = Voc / (R + N*Rs)
        i = voc / (r + n * 0.325)
        early = d["time"] < 0.305  # 後で腕が下がると、逆起電力が足されて電流はもっと増える
        assert d["iBat"][early].max() == pytest.approx(n * i, rel=0.05)  # 少し回り始めている分だけ小さい
        assert d["vBus"][early].min() == pytest.approx(voc - 0.325 * n * i, abs=0.1)
        assert abs(pr.energy_residual(d)) < 1e-3 * d["Ein"][-1]


def test_stagger_keeps_servos_above_4v(out):
    together = pr.run(out, "LegStagger", dt=0)
    staggered = pr.run(out, "LegStagger", dt=0.05)
    assert together["vBus"].min() < 4.0 < staggered["vBus"].min()
    assert pr.time_below(staggered, 4.8) > 0.045  # XIAO 側は、コンデンサー（約 45 ms）では持たない


def test_tail_defaults_match_table():
    text = (pr.HERE / "PhysLearnRobot.mo").read_text(encoding="utf-8")
    model = text[text.index("model TailPitch"):]
    for name, value in pr.TAIL.items():
        default = float(re.search(rf"parameter [\w.]+ {name} = ([-\d.e]+)", model)[1])
        assert default == pytest.approx(value, rel=1e-3), name


def test_tail(out):
    fixed = pr.run(out, "TailPitch", active="false")
    assert fixed["time"][-1] < 1.0  # 倒れて止まる
    swing = pr.run(out, "TailPitch")
    assert swing["time"][-1] > 5.99 and abs(pr.tilt(swing)[-1]) < 0.01
    free = pr.run(out, "TailPitch", swing="true", g=0, theta0=0)
    total, scale = pr.momentum(free)
    assert np.abs(total).max() < 1e-4 * scale


def test_mujoco_matches_modelica(out):
    pytest.importorskip("mujoco")
    c = pr.servo_values(out)
    d = pr.run(out, "LegJoint", N=12, Rwire=0, Rbat=0.325)
    t, q, vbus = pr.mujoco_leg(c, N=12, Rs=0.325)
    assert np.abs(np.interp(d["time"], t, q) - d["arm[1].phi"]).max() < 0.05
    assert vbus.min() == pytest.approx(d["vBus"].min(), rel=0.02)
