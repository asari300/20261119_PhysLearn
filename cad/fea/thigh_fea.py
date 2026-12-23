"""ももの板の構造解析（gmsh でメッシュ、CalculiX で解く）。説明は doc/robot/06-structure.md。

股の側のホーンのねじ穴 4 個を固定し、膝の側の 4 個に 4 足トロットの荷重を掛ける。弱い向き（厚さ方向）、
強い向き（幅方向）、片側支持（強い向きの力が板の面からずれた所に掛かり、ねじれる）を、メッシュ 3 段階で解く。
固定の仮定を変えた場合と固有振動数も解き、梁の手計算と並べる。gmsh の Python 版と ccx が要る。

    python cad/fea/thigh_fea.py [板.step] [--svg 図.svg]
"""

import argparse
import math
import subprocess
import tempfile
from pathlib import Path

import gmsh

MASS, G, LEGS_ON_GROUND, MARGIN = 1.98, 9.81, 2, 2.0  # 質量 [kg] は 4 足の全体。動的な余裕 2 倍は仮
P = MASS * G / LEGS_ON_GROUND * MARGIN  # N
E, NU, RHO = 2300.0, 0.35, 1.24e-9  # MPa、-（仮）、t/mm3。E と密度は Prusament PLA の資料
PROBE = 20.0  # 応力を読む点。固定側の軸の中心からの距離 [mm]（ホーンの外）
MESHES = (2.8, 2.1, 1.5)  # 要素の大きさ [mm]
HORN_R, SCREW_R, PCD_R = 19.95 / 2, 1.7, 7.0  # ホーンの半径、ねじ穴の半径、ねじ穴が並ぶ円の半径 [mm]
OFFSET = 20.0  # 片側支持のとき、板の中央の面から力の作用する面までのずれ [mm]。仮
CASES = {"weak": (3, 0.0), "strong": (2, 0.0), "offset": (2, OFFSET)}  # 力の向き（自由度の番号）、板の面からのずれ


def mesh(step, h):
    """2 次の四面体に分ける。返り値は節点、要素、股と膝のねじ穴の節点、上面の三角形、形の寸法。"""
    gmsh.initialize()
    gmsh.option.setNumber("General.Verbosity", 1)
    gmsh.model.occ.importShapes(str(step))
    gmsh.model.occ.synchronize()
    x0, y0, z0, x1, y1, z1 = gmsh.model.getBoundingBox(-1, -1)
    w, t = y1 - y0, z1 - z0
    screws, top, side = [], None, None
    for _, s in gmsh.model.getEntities(2):
        a = gmsh.model.getBoundingBox(2, s)
        if gmsh.model.getType(2, s) == "Cylinder":
            if abs((a[3] - a[0]) / 2 - SCREW_R) < 0.1:  # ねじ穴（角の丸めと中央の穴は半径が違う）
                screws.append(((a[0] + a[3]) / 2, s))
        elif abs(a[2] - z1) < 0.1:
            top = s
        elif abs(a[1] - y1) < 0.1:
            side = s
    hip, knee = [s for x, s in screws if x < 0], [s for x, s in screws if x > 0]
    assert len(hip) == len(knee) == 4, f"ねじ穴が 4 個ずつでない: {len(hip)}, {len(knee)}"
    fix_x = sum(x for x, _ in screws if x < 0) / 4
    load_x = sum(x for x, _ in screws if x > 0) / 4
    # 応力を読む位置に節点を置く（上面は弱い向き用、側面は強い向き用）
    for point, surface in (((fix_x + PROBE, 0, z1), top), ((fix_x + PROBE, y1, (z0 + z1) / 2), side)):
        p = gmsh.model.occ.addPoint(*point)
        gmsh.model.occ.synchronize()
        gmsh.model.mesh.embed(0, [p], 2, surface)
    gmsh.option.setNumber("Mesh.MeshSizeMin", h)
    gmsh.option.setNumber("Mesh.MeshSizeMax", h)
    gmsh.model.mesh.generate(3)
    gmsh.model.mesh.setOrder(2)

    _, conn = gmsh.model.mesh.getElementsByType(11)  # 10 節点の四面体
    elements = [list(map(int, conn[i:i + 10])) for i in range(0, len(conn), 10)]
    for e in elements:
        e[8], e[9] = e[9], e[8]  # gmsh と CalculiX (C3D10) は最後の 2 節点の順が逆
    used = {n for e in elements for n in e}
    tags, xyz, _ = gmsh.model.mesh.getNodes()
    nodes = {int(t_): tuple(xyz[3 * i:3 * i + 3]) for i, t_ in enumerate(tags) if int(t_) in used}

    def on_surface(s):
        return [int(n) for n in gmsh.model.mesh.getNodes(2, s, includeBoundary=True)[0]]

    fix = sorted({n for s in hip for n in on_surface(s)})
    load = sorted({n for s in knee for n in on_surface(s)})
    _, tri = gmsh.model.mesh.getElementsByType(9, top)  # 6 節点の三角形
    triangles = [list(map(int, tri[i:i + 3])) for i in range(0, len(tri), 6)]
    gmsh.finalize()
    dims = dict(length=load_x - fix_x, fix_x=fix_x, load_x=load_x, w=w, t=t, d=2 * SCREW_R, z=(z0 + z1) / 2, z0=z0)
    return nodes, elements, fix, load, triangles, dims


def deck(nodes, elements, fix, load, dims, case):
    """CalculiX の入力。case は CASES の名前か "freq"（固有振動数）。"""
    ref, rot = max(nodes) + 1, max(nodes) + 2
    lines = ["*NODE, NSET=Nall"] + [f"{n}, {x:.9g}, {y:.9g}, {z:.9g}" for n, (x, y, z) in nodes.items()]
    lines += ["*ELEMENT, TYPE=C3D10, ELSET=Eall"]
    lines += [f"{i}, " + ", ".join(map(str, e[:8])) + f",\n{e[8]}, {e[9]}" for i, e in enumerate(elements, 1)]
    lines += ["*NSET, NSET=Fix"] + [f"{n}," for n in fix]
    if case != "freq":  # 膝のねじ穴はホーンで 1 つにつながる剛体とし、軸の上の参照節点に力を掛ける
        axis, offset = CASES[case]
        at = f"{dims['load_x']}, 0, {dims['z'] + offset}"
        lines += ["*NSET, NSET=Load"] + [f"{n}," for n in load]
        lines += ["*NODE", f"{ref}, {at}", f"{rot}, {at}", f"*RIGID BODY, NSET=Load, REF NODE={ref}, ROT NODE={rot}",
                  "*NSET, NSET=Ref", f"{ref}, {rot}"]
    lines += ["*MATERIAL, NAME=PLA", "*ELASTIC", f"{E}, {NU}", "*DENSITY", f"{RHO}",
              "*SOLID SECTION, ELSET=Eall, MATERIAL=PLA", "*BOUNDARY", "Fix, 1, 3", "*STEP"]
    if case == "freq":
        lines += ["*FREQUENCY", "3"]
    else:
        lines += ["*STATIC", "*CLOAD", f"{ref}, {axis}, {-P:.6g}", "*NODE PRINT, NSET=Ref", "U", "*EL FILE", "S"]
    return "\n".join(lines + ["*END STEP", ""]), ref, rot


def solve(text, job, folder):
    (folder / f"{job}.inp").write_text(text)
    r = subprocess.run(["ccx", job], cwd=folder, capture_output=True, text=True)
    if "Job finished" not in r.stdout:
        raise SystemExit(f"ccx が失敗した: {job}\n{r.stdout[-2000:]}")


def read_frd(path):
    """{"STRESS": {節点: (sxx, syy, szz, sxy, syz, szx)}}"""
    out, block = {}, None
    for line in path.read_text().splitlines():
        if line.startswith(" -4"):
            block = out.setdefault(line.split()[1], {})
        elif line.startswith(" -3"):
            block = None
        elif line.startswith(" -1") and block is not None:
            block[int(line[3:13])] = tuple(float(line[i:i + 12]) for i in range(13, len(line), 12))
    return out


def displacement(path, node):
    """.dat の *NODE PRINT の表から、節点の変位 (ux, uy, uz)。"""
    for f in (line.split() for line in path.read_text().splitlines()):
        if len(f) == 4 and f[0] == str(node):
            return tuple(map(float, f[1:]))
    raise SystemExit(f"節点 {node} の変位が {path.name} に無い")


def frequencies(path):
    """.dat の固有値の表から周波数 [Hz]。"""
    text = path.read_text().split("E I G E N V A L U E   O U T P U T")[1].split("P A R T I C I P A T I O N")[0]
    return [float(f[3]) for f in (line.split() for line in text.splitlines()) if len(f) == 5 and f[0].isdigit()]


def von_mises(s):
    xx, yy, zz, xy, yz, zx = s
    return math.sqrt(((xx - yy) ** 2 + (yy - zz) ** 2 + (zz - xx) ** 2) / 2 + 3 * (xy * xy + yz * yz + zx * zx))


def beam(dims, case):
    """片持ち梁の手計算: 先端のたわみ、読み取り点の曲げ応力、一番内側のねじ穴の所の公称応力（穴を引いた断面）。"""
    w, t, d, L = dims["w"], dims["t"], dims["d"], dims["length"]
    if case == "weak":
        c, inertia, net = t / 2, w * t ** 3 / 12, (w - d) * t ** 3 / 12
    else:
        c, inertia, net = w / 2, t * w ** 3 / 12, t * (w ** 3 - d ** 3) / 12
    return P * L ** 3 / (3 * E * inertia), P * (L - PROBE) * c / inertia, P * (L - PCD_R) * c / net


def twist(dims, length):
    """幅 w・厚さ t の板を長さ length だけねじったときの角度 [度]（薄い長方形の断面の式）。"""
    w, t = dims["w"], dims["t"]
    j = (1 - 0.63 * t / w) * w * t ** 3 / 3
    return math.degrees(P * OFFSET * length / (E / (2 * (1 + NU)) * j))


def stress_svg(path, nodes, triangles, stress, peak):
    """上面のミーゼス応力の図。色は薄い青（0）から濃い青（peak 以上は同じ色）。"""
    def color(v):
        f = min(v / peak, 1.0)
        a, b = (239, 246, 255), (8, 48, 107)
        return "#" + "".join(f"{round(p + (q - p) * f):02x}" for p, q in zip(a, b))

    xs, ys = [p[0] for p in nodes.values()], [p[1] for p in nodes.values()]
    x0, y0, w, h = min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w + 8:g} {h + 19:g}" width="{(w + 8) * 8:g}" '
           f'height="{(h + 19) * 8:g}" role="img" aria-label="ももの板の上面のミーゼス応力（弱い向きの曲げ）">',
           '<rect width="100%" height="100%" fill="#fff"/>']
    for tri in triangles:
        v = sum(von_mises(stress[n]) for n in tri) / 3
        pts = " ".join(f"{nodes[n][0] - x0 + 4:.2f},{h - (nodes[n][1] - y0) + 2:.2f}" for n in tri)
        out.append(f'<polygon points="{pts}" fill="{color(v)}" stroke="{color(v)}" stroke-width="0.05"/>')
    for i in range(6):
        out.append(f'<rect x="{4 + i * 8}" y="{h + 6}" width="8" height="3" fill="{color(peak * i / 5)}"/>')
        out.append(f'<text x="{8 + i * 8}" y="{h + 13}" font-size="3" text-anchor="middle" font-family="sans-serif">'
                   f'{peak * i / 5:.0f}</text>')
    out.append(f'<text x="4" y="{h + 17}" font-size="3" font-family="sans-serif">単位は MPa。左が股の側、右が膝の側</text></svg>')
    Path(path).write_text("\n".join(out) + "\n", encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", nargs="?", default=Path(__file__).resolve().parent.parent / "robot" / "thigh.step")
    ap.add_argument("--svg", help="弱い向きの上面の応力の図を書く（真ん中のメッシュ）")
    args = ap.parse_args(argv)

    results = {case: [] for case in CASES}
    clamp, freq = {}, None
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)

        def static(nodes, elements, fix, load, dims, case):
            """解いて、力を掛けた点のたわみ [mm] と軸まわりのねじれ [度] を返す。応力は case.frd に残る。"""
            text, ref, rot = deck(nodes, elements, fix, load, dims, case)
            solve(text, case, folder)
            dat = folder / f"{case}.dat"
            return -displacement(dat, ref)[CASES[case][0] - 1], math.degrees(displacement(dat, rot)[0])

        for h in MESHES:
            nodes, elements, fix, load, triangles, dims = mesh(args.step, h)
            for case in CASES:
                d, angle = static(nodes, elements, fix, load, dims, case)
                stress = read_frd(folder / f"{case}.frd")["STRESS"]
                point = (dims["fix_x"] + PROBE, 0, dims["z"] + dims["t"] / 2) if case == "weak" else \
                    (dims["fix_x"] + PROBE, dims["w"] / 2, dims["z"])
                probe = min(nodes, key=lambda n: math.dist(nodes[n], point))
                peak = max(nodes, key=lambda n: von_mises(stress[n]))
                results[case].append((h, len(nodes), d, abs(angle), stress[probe][0], von_mises(stress[peak]), nodes[peak]))
                if case == "weak" and h == MESHES[1] and args.svg:
                    stress_svg(args.svg, nodes, triangles, stress, 40)
            if h == MESHES[1]:  # 固定の仮定の比較と固有振動数は、真ん中のメッシュで 1 回だけ
                face = [n for n, p in nodes.items() if abs(p[2] - dims["z0"]) < 1e-6
                        and math.dist(p[:2], (dims["fix_x"], 0)) <= HORN_R]
                clamp = {case: static(nodes, elements, sorted(set(fix) | set(face)), load, dims, case)[0] for case in CASES}
                solve(deck(nodes, elements, fix, load, dims, "freq")[0], "freq", folder)
                freq = frequencies(folder / "freq.dat")

    print(f"軸の間隔 {dims['length']:g} mm、幅 {dims['w']:g}、厚さ {dims['t']:g}。荷重 {P:.2f} N、片側支持のずれ {OFFSET:g} mm")
    titles = {"weak": "弱い向き（厚さ方向に曲げる）", "strong": "強い向き（幅方向に曲げる）",
              "offset": "片側支持（強い向きの力が板の面から外れる。曲げ + ねじれ）"}
    for case, title in titles.items():
        print(f"\n{title}")
        print("要素[mm]  節点数  たわみ[mm]  ねじれ[度]  読み取り点の応力[MPa]  最大ミーゼス[MPa]  最大の位置 (x, y)")
        for h, n, d, a, s, m, at in results[case]:
            print(f"{h:7.1f} {n:8d} {d:10.3f} {a:10.2f} {s:18.2f} {m:18.1f}      ({at[0]:.1f}, {at[1]:.1f})")
        d_mid, d_fine = results[case][-2][2], results[case][-1][2]
        assert abs(d_fine / d_mid - 1) < 0.02, f"{case}: たわみが収束していない {d_mid} -> {d_fine}"
        if case == "offset":
            inner = dims["length"] - 2 * PCD_R
            print(f"ねじれの手計算   {twist(dims, inner):.2f} 度（ねじ穴の間 {inner:g} mm）〜 "
                  f"{twist(dims, dims['length']):.2f} 度（軸の間 {dims['length']:g} mm）")
        else:
            delta, sigma, net = beam(dims, case)
            print(f"梁の手計算        {delta:10.3f} {'':10s} {sigma:18.2f}   内側のねじ穴の所の公称応力 {net:.1f}")
            # 自己点検: 穴から離れた点の応力が梁の手計算（力の釣り合い）と合う
            assert abs(results[case][-1][4] / sigma - 1) < 0.1, f"{case}: 読み取り点の応力が手計算と合わない {results[case][-1][4]} / {sigma}"
        print(f"股の面もホーンに押さえられるとした場合のたわみ {clamp[case]:.3f} mm")
    print("\n固有振動数（股のねじ穴だけを固定、おもりなし）[Hz]  " + "  ".join(f"{v:.1f}" for v in freq))


if __name__ == "__main__":
    main()
