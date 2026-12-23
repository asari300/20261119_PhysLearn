"""発展編の見積もり（physlearn.budget）。値は cad/dimensions.csv の「発展編」の行から。"""

from pathlib import Path

import pytest

from physlearn import budget
from physlearn.robots import IDS, LEGS, table

CHAPTER = Path(__file__).parents[1] / "doc" / "robot" / "01-requirements.md"


def test_heaviest_leg_by_hand():
    t = table()
    # 4 足は対角の 2 本で半分ずつ。6 足の中脚は片側に 1 本なので半分。8 足の値は 15 章の計算
    assert budget.heaviest_load("cheironoid", t) == pytest.approx(1.98 * 9.81 / 2)
    assert budget.heaviest_load("myrminoid", t) == pytest.approx(2.42 * 9.81 / 2)
    assert budget.heaviest_load("arachnoid", t) == pytest.approx(10.26, abs=0.01)
    assert budget.leg_torque("myrminoid", t) == pytest.approx(0.712, abs=0.001)


def test_bus_voltage_matches_modelica_hand_calculation():
    # 05 章の深掘り: 6 V、0.325 Ω、1・4・12 個
    for n, volts in ((1, 5.41), (4, 4.19), (12, 2.61)):
        assert budget.bus_voltage(n, 6.0, 0.325, budget.C001) == pytest.approx(volts, abs=0.005)


def test_chosen_parts_have_margin_under_load():
    t = table()
    for rid in IDS:
        static, part, battery = budget.drive(rid, t)
        current = budget.average_current(rid, t)
        volts = battery[0] - current * budget.R_SUPPLY
        assert static * budget.MARGIN <= budget.stall_at(part, volts), rid
        assert budget.minutes(current, battery) > (30 if rid in ("flat", "tail") else 15), rid
        if rid in LEGS:
            assert static <= part.rated, rid
    for name, torque, servo in budget.joints(t):
        assert torque * budget.MARGIN <= servo.stall, name


def test_chapter_shows_the_real_output(capsys):
    budget.main()
    assert capsys.readouterr().out in CHAPTER.read_text(encoding="utf-8")
