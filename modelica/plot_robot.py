"""発展編 05 章の計算をまとめて走らせ、表を出し、図を doc/robot/fig/ に書く。

    uv run --extra viz python modelica/plot_robot.py <生成物を置くディレクトリ>

omc（OpenModelica）が要る。一度だけビルドし、条件は実行ファイルの -override で変える。
"""

import csv
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
FIG = HERE.parent / "doc" / "robot" / "fig"
MODELS = {"LegJoint": (1.5, 1500), "LegC001": (1.5, 1500), "LegStagger": (1.5, 1500),
          "TailPitch": (6.0, 3000), "ServoBench": (0.5, 500), "BenchC001": (0.5, 500)}


def tail_dimensions() -> dict[str, float]:
    """cad/dimensions.csv の「発展編 しっぽ…」の行から、TailPitch の寸法と質量（SI）を作る。"""
    with (HERE.parent / "cad" / "dimensions.csv").open(encoding="utf-8") as f:
        v = {(r[0].removeprefix("発展編 "), r[1]): float(r[2]) / 1000 for r in csv.reader(f) if r and r[0].startswith("発展編 しっぽ")}
    body, bat = "しっぽ付きの胴", "しっぽ付きの電池"
    m_servo, xj, hj = v["しっぽ", "servo_mass"], v["しっぽ", "pivot_x"], v["しっぽ", "pivot_z"]
    # (質量, x, z, x の寸法, z の寸法)。胴の下の面が車軸の高さ。サーボは付け根に置いた 20 × 40 mm の箱（tail.py と同じ）
    boxes = [(v[body, "mass"], 0.0, v[body, "body_z"] / 2, v[body, "body_x"], v[body, "body_z"]),
             (v[bat, "mass"], 0.0, v[bat, "center_z"], v[bat, "body_x"], v[bat, "body_z"]),
             (m_servo, xj, hj, 0.02, 0.04)]
    mb = sum(m for m, *_ in boxes)
    xb = sum(m * x for m, x, *_ in boxes) / mb
    hb = sum(m * z for m, _, z, *_ in boxes) / mb
    ib = sum(m * (dx**2 + dz**2) / 12 + m * ((x - xb) ** 2 + (z - hb) ** 2) for m, x, z, dx, dz in boxes)
    # v は全部を 1/1000 した値（mm → m、g → kg）
    return {"mb": mb, "xb": xb, "hb": hb, "Ib": ib, "xj": xj, "hj": hj,
            "l": v["しっぽ", "length"], "mrod": v["しっぽ", "rod_mass"], "mtip": v["しっぽ", "weight_mass"]}


TAIL = tail_dimensions()
CASES_TAIL = {"しっぽなし": dict(mrod=0, mtip=0, active="false"), "固定": dict(active="false"), "振る": {}}


def build(out: Path):
    """MODELS を out にビルドする。"""
    if not shutil.which("omc"):
        sys.exit("omc が無い。OpenModelica を入れる")
    out.mkdir(parents=True, exist_ok=True)
    mos = ['loadModel(Modelica); getErrorString();', f'loadFile("{HERE / "PhysLearnRobot.mo"}"); getErrorString();']
    for m, (stop, n) in MODELS.items():
        mos.append(f'buildModel(PhysLearnRobot.{m}, stopTime={stop}, numberOfIntervals={n}, outputFormat="csv"); getErrorString();')
    (out / "build.mos").write_text("\n".join(mos) + "\n")
    r = subprocess.run(["omc", "build.mos"], cwd=out, capture_output=True, text=True, timeout=600)
    missing = [m for m in MODELS if not (out / f"PhysLearnRobot.{m}").exists()]
    if missing:
        sys.exit(f"ビルドに失敗: {missing}\n{r.stdout}")


def run(out: Path, model: str, **override) -> dict[str, np.ndarray]:
    """ビルド済みのモデルを走らせて、列名 → 配列を返す。失敗したら例外。"""
    if model == "TailPitch":
        # xj・hj は MultiBody が構造を決めるのに使うので -override できない（.mo の既定値が表と同じことは試験が見る）
        override = {k: v for k, v in TAIL.items() if k not in ("xj", "hj")} | override
    res = out / f"{model}.csv"
    res.unlink(missing_ok=True)
    cmd = [f"./PhysLearnRobot.{model}", f"-r={res.name}"]
    if override:
        cmd.append("-override=" + ",".join(f"{k}={v}" for k, v in override.items()))
    r = subprocess.run(cmd, cwd=out, capture_output=True, text=True, timeout=60)
    if r.returncode or "LOG_ASSERT" in r.stdout or "not possible to override" in r.stdout:
        raise RuntimeError(f"{model} {override}: {r.stdout[-2000:]}")
    with res.open() as f:
        rows = list(csv.reader(f))
    a = np.array(rows[1:], float)
    return {n: a[:, i] for i, n in enumerate(rows[0])}


def servo_values(out: Path) -> dict[str, float]:
    """モデルが仕様書から逆算した定数（出力軸で見た値）。"""
    names = ["R", "K", "eta", "tauf", "data.n", "data.Jm"]
    r = subprocess.run(["./PhysLearnRobot.ServoBench", "-r=ServoBench.csv", "-output=" + ",".join(f"stall.{n}" for n in names)],
                       cwd=out, capture_output=True, text=True, timeout=60, check=True)
    line = next(x for x in r.stdout.splitlines() if x.startswith("time="))
    v = dict(p.split("=") for p in line.split(","))
    return {n.removeprefix("data."): float(v[f"stall.{n}"]) for n in names}


def mujoco_values(c: dict[str, float], vbus: float) -> dict[str, float]:
    """MuJoCo の関節と motor に書く値。持ち上げる向き（モーターが駆動する側）で合う。"""
    eta, k, r = c["eta"], c["K"], c["R"]
    return {"armature": eta * c["n"] ** 2 * c["Jm"], "damping": eta * k**2 / r, "frictionloss": c["tauf"],
            "gear": eta * k * vbus / r, "forcerange": eta * k * vbus / r}


def mujoco_leg(c: dict[str, float], N=1, Voc=9.9, Rs=0.0, t_end=1.5):
    """LegJoint と同じ関節を MuJoCo で動かす（Rs は電池と配線の抵抗の和）。時刻・角度・電圧を返す。"""
    import mujoco

    v = mujoco_values(c, Voc)
    m = mujoco.MjModel.from_xml_string(f"""<mujoco><option timestep="0.0002"/><worldbody><body>
      <joint name="j" axis="0 -1 0" armature="{v['armature']}" damping="{v['damping']}" frictionloss="{v['frictionloss']}"/>
      <geom type="sphere" size="0.001" pos="0.06 0 0" mass="0.99"/></body></worldbody>
      <actuator><motor joint="j"/></actuator></mujoco>""")
    d = mujoco.MjData(m)
    d.qpos[0] = -0.5
    t, q, vb = [], [], []
    while d.time < t_end:
        u = float(np.clip(5 * ((-0.5 if d.time < 0.3 else 0.5) - d.qpos[0]) - 0.2 * d.qvel[0], -1, 1))
        # i = (u*vbus - K*w)/R と vbus = Voc - Rs*N*u*i を vbus について解く
        vbus = (Voc + Rs * N * u * c["K"] * d.qvel[0] / c["R"]) / (1 + Rs * N * u**2 / c["R"])
        d.ctrl[0] = mujoco_values(c, vbus)["gear"] * u
        mujoco.mj_step(m, d)
        t.append(d.time), q.append(d.qpos[0]), vb.append(vbus)
    return np.array(t), np.array(q), np.array(vb)


def time_below(d, volt: float) -> float:
    """分岐点の電圧が volt を下回っている時間の合計 [s]。"""
    return float(np.sum(np.diff(d["time"]) * (d["vBus"][:-1] < volt)))


def energy_residual(d) -> float:
    """電池が出した仕事 − 熱 − 蓄えの増分 [J]。0 に近いほどよい。"""
    return float(d["Ein"][-1] - d["Eloss"][-1] - (d["Estore"][-1] - d["Estore"][0]))


def momentum(d):
    """車軸まわりの角運動量（車体 + しっぽ）を、角度の列から手計算の式で出す。"""
    th, w, ph, dph = d["axle.phi"], d["axle.w"], d["tail.phi"], d["tail.w"]
    mb, xb, hb, ib, xj, hj, lt, mrod, mtip = (TAIL[k] for k in ("mb", "xb", "hb", "Ib", "xj", "hj", "l", "mrod", "mtip"))
    total = (ib + mb * (xb**2 + hb**2)) * w
    spin = w + dph
    for m, s, i in ((mrod, lt / 2, mrod * lt**2 / 12), (mtip, lt, 0.0)):
        x = xj * np.cos(th) - hj * np.sin(th) - s * np.cos(th + ph)
        y = xj * np.sin(th) + hj * np.cos(th) - s * np.sin(th + ph)
        vx = -(xj * np.sin(th) + hj * np.cos(th)) * w + s * np.sin(th + ph) * spin
        vy = (xj * np.cos(th) - hj * np.sin(th)) * w - s * np.cos(th + ph) * spin
        total = total + m * (x * vy - y * vx) + i * spin
    scale = float(np.abs((ib + (mrod + mtip) * lt**2) * w).max())
    return total, scale


def tilt(d) -> np.ndarray:
    """釣り合いの姿勢からの傾き [rad]（はじめの値が theta0 = 0.05）。"""
    return d["axle.phi"] - d["axle.phi"][0] + 0.05


def recoverable(out: Path, lo=0.0, hi=0.4) -> float:
    """しっぽを振って立て直せる、はじめの傾きの上限 [rad]（二分法）。"""
    for _ in range(8):
        mid = (lo + hi) / 2
        d = run(out, "TailPitch", theta0=mid)
        ok = d["time"][-1] > 5.99 and abs(d["axle.phi"][-1] - d["axle.phi"][0] + mid) < 0.05 and abs(d["tail.phi"][-1]) < 1.5
        lo, hi = (mid, hi) if ok else (lo, mid)
    return lo


def heat() -> list[tuple]:
    """巻線の発熱の手計算。行は (状態, 時間の割合, [(トルク, 電流, 平均の発熱) を C001・C018 1.0 Ω・C018 4.4 Ω の順に])。

    電流 = トルク / 仕様書の Kt。C018 の仕様書は端子の抵抗 1.0 Ω と書くが、12 V・2.7 A のストールは 4.4 Ω にあたるので両方で出す。
    """
    kgcm = 9.80665 / 100
    servos = ((8, 2.5, 4, 16.5), (11, 1.0, 10, 30), (11, 12 / 2.7, 10, 30))  # Kt, R, 定格, ストール（C001 は 6 V）
    rows = []
    for name, duty, pick in (("4 本で立つ", 1.0, lambda s: 0.583 / 2), ("トロット（接地が半分）", 0.5, lambda s: 0.583),
                             ("定格", 1.0, lambda s: s[2] * kgcm), ("ストール", 1.0, lambda s: s[3] * kgcm)):
        cells = []
        for s in servos:
            torque = pick(s)
            i = torque / (s[0] * kgcm)
            cells.append((torque, i, i * i * s[1] * duty))
        rows.append((name, duty, cells))
    return rows


def figures(legs: dict, sweep: dict, tails: dict):
    """legs: 名前 → 時間の結果。sweep: 名前 → (サーボの数, 電圧の最小)。tails: 名前 → 時間の結果。"""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": ["DejaVu Sans", "Droid Sans Fallback"], "svg.hashsalt": "physlearn"})
    color = ["#257de0", "#f47230", "#00b894", "#6a4ce2"]
    FIG.mkdir(parents=True, exist_ok=True)

    def panel(ax, ylabel):
        ax.set_ylabel(ylabel)
        ax.grid(color="#dddddd", lw=0.6)
        ax.spines[["top", "right"]].set_visible(False)

    def floor(ax, x):
        ax.axhline(4.0, color="#666666", lw=1, ls="--")
        ax.text(x, 4.05, "4 V: サーボの電圧の下限", ha="right", va="bottom", fontsize=8, color="#666666")

    fig, axes = plt.subplots(3, 1, sharex=True, figsize=(7, 7))
    for (name, d), c, ls in zip(legs.items(), color, ["-", "-", "--", "-"]):
        for ax, key in zip(axes, ("vBus", "iBat", "arm[1].phi")):
            ax.plot(d["time"], d[key], color=c, lw=2, ls=ls, label=name)
    for ax, lab in zip(axes, ("分岐点の電圧 [V]", "電池の電流 [A]", "関節の角度（最初の組）[rad]")):
        panel(ax, lab)
    axes[0].legend(frameon=False)
    floor(axes[0], 1.5)
    axes[-1].set_xlabel("時刻 [s]")
    axes[-1].set_xlim(0.2, 1.5)
    fig.tight_layout()
    fig.savefig(FIG / "05-leg-sag.svg", metadata={"Date": None})

    fig, ax = plt.subplots(figsize=(7, 4))
    for (name, (n, v)), c, marker in zip(sweep.items(), color, ["o", "s"]):
        ax.plot(n, v, color=c, lw=2, marker=marker, ms=8, label=name)
        ax.annotate(f"{v[-1]:.2f} V", (n[-1], v[-1]), textcoords="offset points", xytext=(6, -3), fontsize=9)
    panel(ax, "分岐点の電圧の最小 [V]")
    ax.set_xlabel("同時に動き出すサーボの数")
    ax.set_xticks([1, 4, 8, 12, 18, 24])
    ax.set_xlim(0, 27)
    floor(ax, 27)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / "05-servo-compare.svg", metadata={"Date": None})

    fig, axes = plt.subplots(2, 1, sharex=True, figsize=(7, 5))
    for (name, d), c, ls in zip(tails.items(), color, ["-", "--", "-"]):
        axes[0].plot(d["time"], np.degrees(tilt(d)), color=c, lw=2, ls=ls, label=name)
        axes[1].plot(d["time"], np.degrees(d["tail.phi"]), color=c, lw=2, ls=ls, label=name)
    panel(axes[0], "釣り合いからの傾き [度]")
    panel(axes[1], "しっぽの角度 [度]")
    axes[0].legend(frameon=False)
    axes[1].set_xlabel("時刻 [s]")
    axes[1].set_xlim(0, 2)
    fig.tight_layout()
    fig.savefig(FIG / "05-tail.svg", metadata={"Date": None})


def main(out: Path):
    build(out)

    for model in ("ServoBench", "BenchC001"):
        d = run(out, model)
        print("台上試験 %s: ストール %.3f N m %.3f A、無負荷 %.3f rad/s %.3f A" % (
            "C018" if model == "ServoBench" else "C001",
            d["tauOut"][-1], d["stall.ind.i"][-1], d["free.fric.w"][-1], d["free.ind.i"][-1]))
    d = run(out, "BenchC001", vScale=7.4 / 6)
    print("C001 の定数で 7.4 V: ストール %.3f N m %.3f A、無負荷 %.3f rad/s（仕様書の欄は 1.912、2.5、5.454）" % (
        d["tauOut"][-1], d["stall.ind.i"][-1], d["free.fric.w"][-1]))
    c = servo_values(out)
    print("C018 の逆算した定数: R %(R).3f ohm、K %(K).4f V s/rad、効率 %(eta).3f、一定の摩擦 %(tauf).3f N m" % c)

    rs, ns = 0.325, [1, 4, 8, 12, 18, 24]
    servos = {"C001・6 V": ("LegC001", 6.0, 6 / 2.0), "C018・9.9 V": ("LegJoint", 9.9, c["R"])}
    runs = {name: [run(out, model, N=n) for n in ns] for name, (model, _, _) in servos.items()}
    print("\n| サーボと電池 | 同時の数 | 手計算 [V] | 動き始め [V] | 全体の最小 [V] | 電流の最大 [A] | XIAO の 5V ピンの最小 [V] | 1.5 s の角度 [rad] | 収支の残り [J] |")
    for name, (_, voc, r) in servos.items():
        for n, d in zip(ns, runs[name]):
            print("| %s | %d | %.2f | %.2f | %.2f | %.1f | %.2f | %.3f | %.0e |" % (
                name, n, voc * r / (r + n * rs), d["vBus"][d["time"] < 0.305].min(), d["vBus"].min(),
                d["iBat"].max(), d["vXiao"].min(), d["arm[1].phi"][-1], abs(energy_residual(d))))

    print("\n| 24 個を 3 組に分ける: ずれ [s] | 分岐点の電圧の最小 [V] | 電流の最大 [A] | 最後の組の 1.5 s の角度 [rad] | XIAO の 5V ピンの最小 [V] | 4.8 V を下回る時間 [s] |")
    stagger = {}
    for dt in (0.0, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.4):
        d = stagger[dt] = run(out, "LegStagger", dt=dt)
        print("| %.3f | %.2f | %.1f | %.3f | %.2f | %.2f |" % (
            dt, d["vBus"].min(), d["iBat"].max(), d["arm[3].phi"][-1], d["vXiao"].min(), time_below(d, 4.8)))

    print("\n| 状態 | 時間の割合 | C001 2.5 Ω: N m, A, W | C018 1.0 Ω: N m, A, W | C018 4.4 Ω: N m, A, W |")
    for name, duty, cells in heat():
        print("| %s | %.0f %% | %s |" % (name, duty * 100, " | ".join("%.2f, %.2f, %.2f" % x for x in cells)))

    eq = np.arctan((TAIL["mrod"] * (TAIL["xj"] - TAIL["l"] / 2) + TAIL["mtip"] * (TAIL["xj"] - TAIL["l"]))
                   / (TAIL["mb"] * TAIL["hb"] + (TAIL["mrod"] + TAIL["mtip"]) * TAIL["hj"]))
    print("\nしっぽ付きの釣り合いの姿勢 %.1f 度（手計算）" % np.degrees(eq))

    print("\n| しっぽ | 0.5 rad を超えた時刻 [s] | 6 s の傾き [度] | 6 s のしっぽ [度] | しっぽの角度の範囲 [度] | しっぽの最大の速さ [rad/s] |")
    tails = {}
    for name, ov in CASES_TAIL.items():
        d = tails[name] = run(out, "TailPitch", **ov)
        fell = d["time"][-1] < 5.99
        ph = np.degrees(d["tail.phi"])
        print("| %s | %s | %s | %s | %.0f 〜 %.0f | %.2f |" % (
            name, "%.2f" % d["time"][-1] if fell else "倒れない", "-" if fell else "%.2f" % np.degrees(tilt(d)[-1]), "-" if fell else "%.1f" % ph[-1],
            ph.min(), ph.max(), np.abs(d["tail.w"]).max()))
    r = recoverable(out)
    print("立て直せる傾きの上限 %.3f rad（%.1f 度）" % (r, np.degrees(r)))

    d = run(out, "TailPitch", swing="true", g=0, theta0=0)
    total, scale = momentum(d)
    print("重力なし: しっぽ %.1f 度、車体 %.1f 度、角運動量の最大 %.1e（片方の大きさ %.1e）kg m^2/s" % (
        np.degrees(d["tail.phi"][-1]), np.degrees(d["axle.phi"][-1]), np.abs(total).max(), scale))

    low = runs["C018・9.9 V"][ns.index(12)]["vBus"].min()
    print("\n| MuJoCo の値 | 9.9 V | %.1f V（12 個が同時に動いた谷） |" % low)
    hi, lo = mujoco_values(c, 9.9), mujoco_values(c, low)
    for key in hi:
        print("| %s | %.4f | %.4f |" % (key, hi[key], lo[key]))

    try:
        print("\n| MuJoCo との比較 | 角度の差の最大 [rad] | 電圧の最小 MuJoCo / Modelica [V] |")
        for name, n, r in (("抵抗なし・1 個", 1, 0.0), ("抵抗あり・12 個", 12, rs)):
            d = run(out, "LegJoint", N=n, Rbat=r, Rwire=0)
            t, q, vb = mujoco_leg(c, n, Rs=r)
            print("| %s | %.4f | %.2f / %.2f |" % (name, np.abs(np.interp(d["time"], t, q) - d["arm[1].phi"]).max(), vb.min(), d["vBus"].min()))
    except ImportError:
        print("mujoco が無いので比較を飛ばす（uv sync --extra mujoco）")

    c018 = runs["C018・9.9 V"]
    figures({"1 個": c018[ns.index(1)], "12 個・同時": c018[ns.index(12)], "24 個・同時": c018[ns.index(24)],
             "24 個・3 組を 0.1 s ずつ": stagger[0.1]},
            {name: (ns, [d["vBus"].min() for d in ds]) for name, ds in runs.items()}, tails)


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "omc-out").resolve())
