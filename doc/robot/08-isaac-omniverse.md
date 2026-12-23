# 08. Isaac Sim と Omniverse へ持って行く

> **Isaac Sim と Isaac Lab の手順は未実行である。** 作業 PC（WSL2、GPU 無し、RAM 7 GiB）は要件を満たさない。
> この章で実際に走らせたのは、GPU の要らない部分だけである。
> MJCF の書き出し、Isaac Sim 6.3.0 の importer が中で使う変換器（`mujoco-usd-converter` 0.11.0）、OpenUSD、CPU で動かす Newton。
> どのロボットも実機では作っていない。版は 2026-12-23 に確かめた。

## この章でわかること

- USD というファイル形式。
- 6 種類の MJCF を USD に変える手順。
- 読み込んだ後に必ず見る点。
- MuJoCo と同じ指令で動かして比べる方法と、差の原因の分け方。

[基礎編 90 章](../textbook/90-isaac-sim-guide.md)は 2 輪車と `Plant` の境界を扱う。MJCF の中身は [07 章](07-mujoco.md)を見る。

## 1. 何を使うか

| 物 | 2026-12-23 の版 | 役割 | ライセンス |
| --- | --- | --- | --- |
| [Isaac Sim](https://github.com/isaac-sim/IsaacSim/releases/tag/v6.3.0) | 6.3.0（12 月 18 日） | 画面とセンサーのある sim。物理の既定は PhysX | ソースは Apache-2.0。実行に要る部品は別の条件（深掘り） |
| [Isaac Lab](https://github.com/isaac-sim/IsaacLab/releases/tag/v3.1.0) | 3.1.0（12 月 19 日） | 多数のロボットを並列に動かして学習する | BSD-3-Clause |
| [Newton](https://github.com/newton-physics/newton/releases/tag/v1.9.0) | 1.9.0 | 新しい物理エンジン。ソルバーの 1 つが MuJoCo Warp | Apache-2.0 |
| [OpenUSD](https://github.com/PixarAnimationStudios/OpenUSD/releases) | 26.11.1（pip の `usd-core` は 26.11） | ファイル形式と読み書きのライブラリ | この章では調べていない |

Isaac Sim 6.3.0 の最小の要件は次のとおり（[要件](https://docs.isaacsim.omniverse.nvidia.com/latest/installation/requirements.html)、確認 2026-12-23）。

| 項目 | 最小 | 推奨（Good） |
| --- | --- | --- |
| OS | Ubuntu 24.04 / 26.04 か Windows 11。WSL2 の記載は無い | 同じ |
| GPU | GeForce RTX 4080（VRAM 16 GB） | RTX 5080（16 GB） |
| RAM | 32 GB | 64 GB |
| ストレージ | SSD 50 GB | SSD 500 GB |
| ドライバー | Linux 595.58.03、Windows 595.97 | 同じ |

RT コアの無い GPU（A100、H100）は使えない（同じページ）。

Isaac Sim の物理は PhysX が既定である。Newton は切り替えて使う実験的な扱いになる（[Newton Physics Backend](https://docs.isaacsim.omniverse.nvidia.com/latest/physics/newton_physics.html)、確認 2026-12-23）。
Isaac Lab 3.1 は、Isaac Sim（Kit）を通す実行の道を非推奨にし、3.2 で消すと予告している（[3.1.0 のリリース](https://github.com/isaac-sim/IsaacLab/releases/tag/v3.1.0)、確認 2026-12-23）。
学習だけが目的なら、Isaac Sim を入れずに Newton を使う道を先に調べる。

## 2. USD とは

USD（OpenUSD）は 3D の場面を書く形式である。覚える言葉は 4 つ。

| 言葉 | 意味 |
| --- | --- |
| stage | 開いた場面の全体 |
| prim | 場面の中の 1 つの物。`/robot/base` のような道で指す |
| layer | 1 つのファイル。何枚も重ねて stage を作る |
| schema | prim に足す意味。物理は `UsdPhysics`（剛体、質量、関節、駆動） |

剛体 2 つと回転関節 1 つの USD を作って読む。Isaac Sim は要らない。

```bash
uv run --no-project --python 3.12 --with usd-core==26.11 python -c '
import math
from pxr import Usd, UsdGeom, UsdPhysics

stage = Usd.Stage.CreateNew("build/isaac/pendulum.usda")
UsdGeom.SetStageUpAxis(stage, "Z")
UsdGeom.SetStageMetersPerUnit(stage, 1.0)
stage.SetDefaultPrim(UsdGeom.Xform.Define(stage, "/robot").GetPrim())
for name, mass in (("base", 0.5), ("arm", 0.1)):
    link = UsdGeom.Cube.Define(stage, f"/robot/{name}")
    link.GetSizeAttr().Set(0.05)
    UsdPhysics.RigidBodyAPI.Apply(link.GetPrim())
    UsdPhysics.CollisionAPI.Apply(link.GetPrim())
    UsdPhysics.MassAPI.Apply(link.GetPrim()).CreateMassAttr(mass)
joint = UsdPhysics.RevoluteJoint.Define(stage, "/robot/hinge")
joint.CreateBody0Rel().SetTargets(["/robot/base"])
joint.CreateBody1Rel().SetTargets(["/robot/arm"])
joint.CreateAxisAttr("Y")
joint.CreateLowerLimitAttr(-90)
joint.CreateUpperLimitAttr(90)
drive = UsdPhysics.DriveAPI.Apply(joint.GetPrim(), "angular")
drive.CreateStiffnessAttr(20 * math.pi / 180)
stage.Save()

stage = Usd.Stage.Open("build/isaac/pendulum.usda")
for p in stage.Traverse():
    print(p.GetPath(), p.GetTypeName())
j = UsdPhysics.RevoluteJoint(stage.GetPrimAtPath("/robot/hinge"))
k = UsdPhysics.DriveAPI(j.GetPrim(), "angular").GetStiffnessAttr().Get()
print(f"範囲 {j.GetLowerLimitAttr().Get():.0f} 〜 {j.GetUpperLimitAttr().Get():.0f} 度、硬さ {k:.3f} N·m/度")
'
```

```text
/robot Xform
/robot/base Cube
/robot/arm Cube
/robot/hinge PhysicsRevoluteJoint
範囲 -90 〜 90 度、硬さ 0.349 N·m/度
```

**USD の関節の角度は度で書く。** MuJoCo が中で使うのはラジアンである。
駆動の硬さも「1 度あたり」になる。20 N·m/rad は 20 × π / 180 = 0.349 N·m/度と書く（[UsdPhysics](https://openusd.org/release/api/usd_physics_page_front.html)、確認 2026-12-23）。

<details><summary>▶ 深掘り: 層と参照</summary>

USD は、元のファイルを書き換えずに値を上書きできる。1 台のファイルを何度も呼び出すこともできる。
上の例の `pendulum.usda` を使う。

```bash
uv run --no-project --python 3.12 --with usd-core==26.11 python -c '
from pxr import Usd, UsdGeom, UsdPhysics

# 上書きの層: pendulum.usda を下に敷いて、腕の質量だけ変える
top = Usd.Stage.CreateNew("build/isaac/tuned.usda")
top.GetRootLayer().subLayerPaths.append("./pendulum.usda")
top.SetDefaultPrim(top.GetPrimAtPath("/robot"))
UsdPhysics.MassAPI(top.GetPrimAtPath("/robot/arm")).GetMassAttr().Set(0.2)
top.Save()

# 参照: 同じロボットを 3 台並べる
world = Usd.Stage.CreateNew("build/isaac/world.usda")
for i in range(3):
    xform = UsdGeom.Xform.Define(world, f"/World/env{i}")
    xform.GetPrim().GetReferences().AddReference("./tuned.usda")
    xform.AddTranslateOp().Set((i * 0.5, 0, 0))
world.Save()

for label, path, prim in (("元の層", "pendulum", "/robot/arm"), ("上書き", "tuned", "/robot/arm"), ("参照先の 3 台目", "world", "/World/env2/arm")):
    stage = Usd.Stage.Open(f"build/isaac/{path}.usda")
    print(f"{label}: {UsdPhysics.MassAPI(stage.GetPrimAtPath(prim)).GetMassAttr().Get():.1f} kg")
'
```

```text
元の層: 0.1 kg
上書き: 0.2 kg
参照先の 3 台目: 0.2 kg
```

importer が作る USD も層に分かれる。物理の値を直すときは、元の層を書き換えず、上に層を重ねる。
そうすると MJCF から作り直しても、直した値が残る。
重ね方の強さの順は [USD の用語集](https://openusd.org/release/glossary.html)の LIVRPS を見る。

</details>

<details><summary>▶ 深掘り: MuJoCo 自身の USD 書き出し</summary>

MuJoCo には `mujoco.usd.exporter` がある（このリポジトリの 4.0.1 で確かめた）。これは**動きを録画する**ための書き出しで、物理の定義は入らない。
下は `cheironoid` を 10 コマ書き出した結果である。剛体も関節も 0 個になる。画面の無いこの PC では EGL で動いた。

```bash
uv run --extra mujoco --with usd-core==26.11 --with pillow python -c '
import contextlib, io, os
os.environ["MUJOCO_GL"] = "egl"
import mujoco
from mujoco.usd import exporter
from pxr import Usd, UsdPhysics
from physlearn.robots import build

m = mujoco.MjModel.from_xml_string(build("cheironoid"))
d = mujoco.MjData(m)
with contextlib.redirect_stdout(io.StringIO()):
    e = exporter.USDExporter(model=m, output_directory="anim", output_directory_root="build/isaac")
    for _ in range(10):
        mujoco.mj_step(m, d, nstep=20)
        e.update_scene(data=d)
    e.save_scene(filetype="usda")
stage = Usd.Stage.Open("build/isaac/anim/frames/frame_10.usda")
prims = list(stage.Traverse())
body = sum(p.HasAPI(UsdPhysics.RigidBodyAPI) for p in prims)
joint = sum(p.IsA(UsdPhysics.Joint) for p in prims)
print(f"剛体 {body}、関節 {joint}")
'
```

```text
剛体 0、関節 0
```

sim に持って行くときは、次の節の変換器を使う。

</details>

## 3. MJCF を USD に変える

まず 6 種類の MJCF と、4 秒ぶんの指令を書き出す。指令を書き出すのは、後で別の物理エンジンに同じ物を与えるためである。
`tail` は 2 輪で立つので、毎周期の制御（[tail.py](../../src/physlearn/tail.py)）が要る。決まった指令の列では動かせないので、指令は書き出さない。
1 台の MJCF だけなら `python -m physlearn.robots cheironoid --mjcf out.xml` で書き出せる。

```bash
uv run --extra mujoco python -c '
import json
from pathlib import Path
from physlearn import robots as R

out = Path("build/isaac")
out.mkdir(parents=True, exist_ok=True)
t = R.table()
for i in R.IDS:
    (out / f"{i}.xml").write_text(R.build(i), encoding="utf-8")
    if i != "tail":
        (out / f"{i}.json").write_text(json.dumps([R.drive(i, t, k * 0.002) for k in range(2000)]), encoding="utf-8")
    print(f"{i}: MJCF を書いた" + ("" if i == "tail" else "。指令も書いた"))
'
```

```text
flat: MJCF を書いた。指令も書いた
tail: MJCF を書いた
cheironoid: MJCF を書いた。指令も書いた
myrminoid: MJCF を書いた。指令も書いた
arachnoid: MJCF を書いた。指令も書いた
erichthonoid: MJCF を書いた。指令も書いた
```

次に USD へ変える。Isaac Sim 6.3.0 の MJCF importer は、中で `mujoco-usd-converter` を呼ぶ（[importer のソース](https://github.com/isaac-sim/IsaacSim/blob/v6.3.0/source/extensions/isaacsim.asset.importer.mjcf/isaacsim/asset/importer/mjcf/impl/converter.py)、確認 2026-12-23）。
この変換器は pip で入り、GPU が要らない。版は Isaac Sim 6.3.0 が固定している 0.11.0 に合わせる（[pip_newton.toml](https://github.com/isaac-sim/IsaacSim/blob/v6.3.0/deps/pip_newton.toml)、確認 2026-12-23）。

```bash
uv run --no-project --python 3.12 --with mujoco-usd-converter==0.11.0 python -c '
import mujoco_usd_converter

for i in ("flat", "tail", "cheironoid", "myrminoid", "arachnoid", "erichthonoid"):
    mujoco_usd_converter.Converter(layer_structure=False).convert(f"build/isaac/{i}.xml", f"build/isaac/usd/{i}")
    print(f"{i}: USD を書いた")
'
```

```text
flat: USD を書いた
tail: USD を書いた
cheironoid: USD を書いた
myrminoid: USD を書いた
arachnoid: USD を書いた
erichthonoid: USD を書いた
```

`lights are not supported` と `sensors are not supported` の警告が出る。光とセンサー（IMU）は USD に移らない。

**importer は、この後にさらに処理を足す。** PhysX 向けの駆動を付ける、関節をまとめる、ファイルの層を分ける、などである。
その部分は Isaac Sim が無いと走らないので、この章では走らせていない。

## 4. Isaac Sim に読み込む【未実行】

入れ方は 3 つある（[入れ方](https://docs.isaacsim.omniverse.nvidia.com/latest/installation/install_workstation.html)、確認 2026-12-23）。

- 配布の zip を展開して `./post_install.sh`、`./isaac-sim.sh`。
- pip（Python 3.12）: `pip install "isaacsim[all,extscache]==6.3.0.0" --extra-index-url https://pypi.nvidia.com`（[pip の手順](https://docs.isaacsim.omniverse.nvidia.com/latest/installation/install_python.html)）。
- コンテナ（Linux だけ）。

最初に互換チェッカー（`isaac-sim.compatibility_check.sh`）を走らせる。

**GUI**（[MJCF Importer](https://docs.isaacsim.omniverse.nvidia.com/latest/importer_exporter/ext_isaacsim_asset_importer_mjcf.html)、確認 2026-12-23）

1. **File > Import** で `cheironoid.xml` を選ぶ。
2. **Base Type** は Source のまま（胴が自由に動く）。
3. **Allow Self-Collision** は切ったまま（この MJCF は床とだけ接触する）。
4. **Import Scene** を入れる。時間刻みなどの設定が移る。
5. **Import** を押す。

**Python**（Isaac Sim の中で実行する。名前は 6.3.0 のソースで確かめた）

```python
from isaacsim.asset.importer.mjcf import MJCFImporter, MJCFImporterConfig

config = MJCFImporterConfig(mjcf_path="/abs/build/isaac/cheironoid.xml", usd_path="/abs/build/isaac/sim")
print(MJCFImporter(config).import_mjcf())  # /abs/build/isaac/sim/cheironoid/cheironoid.usda
```

同じことをする付属のスクリプトもある。

<!-- docs_check: skip 未実行。Isaac Sim / Isaac Lab が要る -->
```sh
./python.sh standalone_examples/api/isaacsim.asset.importer.mjcf/mjcf_import.py --mjcf /abs/cheironoid.xml --usd-path /abs/out
```

**Isaac Lab** にも変換の道具がある（[convert_mjcf.py](https://github.com/isaac-sim/IsaacLab/blob/v3.1.0/scripts/tools/convert_mjcf.py)、確認 2026-12-23）。IsaacLab の checkout の中で実行する。

<!-- docs_check: skip 未実行。Isaac Sim / Isaac Lab が要る -->
```sh
uv run python scripts/tools/convert_mjcf.py /abs/cheironoid.xml /abs/out/cheironoid.usd --import-physics-scene
```

<details><summary>▶ 深掘り: URDF の場合</summary>

`robots.py` は URDF を書き出さない。CAD などから URDF を作った場合の入口だけを書く。

- GUI は同じ **File > Import**。Python は `isaacsim.asset.importer.urdf` の `URDFImporter` と `URDFImporterConfig`（[URDF Importer](https://docs.isaacsim.omniverse.nvidia.com/latest/importer_exporter/ext_isaacsim_asset_importer_urdf.html)、確認 2026-12-23）。
- 付属のスクリプト `urdf_import.py` には `--merge-fixed-joints`、`--joint-drive-type`、`--override-joint-stiffness` などがある（[ソース](https://github.com/isaac-sim/IsaacSim/blob/v6.3.0/source/standalone_examples/api/isaacsim.asset.importer.urdf/urdf_import.py)、確認 2026-12-23）。
- 回転の速度の上限は、rad/s から度/s に直される（URDF Importer の文書）。
- Isaac Lab は `scripts/tools/convert_urdf.py` を使う。

</details>

## 5. 読み込んだ後に必ず見る点

画面で形が出ても、合っているとは限らない。次を確かめる。

| 見る点 | 見方 | このロボットで起きること |
| --- | --- | --- |
| 単位と上の軸 | stage の `metersPerUnit`、`upAxis` | 1 m、Z。MJCF と同じ |
| 質量と慣性 | 各 body の Mass。合計を 07 章の表と比べる | 足の球と `flat` のキャスターは質量 0 と書かれる |
| 関節の軸と範囲 | 1 つずつ正の指令を出して、動く向きを見る | 車輪以外の関節にある（車輪には無い） |
| 同じ body の 2 関節 | 肩の軸が 2 つとも残っているか | 6 台中 4 台にある |
| ゲインの単位 | Drive の Stiffness は「1 度あたり」 | kp 20 は 0.349 になるはず |
| 指令の種類 | Drive が付いたか。付かなければ指令が効かない | 車輪の `general` は Drive にならない |
| 接触 | 摩擦の値、自己衝突の有無 | `flat` のキャスターの摩擦 0 の指定は PhysX に移らない（推定） |
| 床と原点 | 床がロボットの USD の中にある。胴の起点は原点より上 | 何台も並べる前に床を消す |

変換した USD は、GPU が無くても数えられる。

```bash
uv run --no-project --python 3.12 --with mujoco-usd-converter==0.11.0 python -c '
import glob
from collections import Counter
from pxr import Usd, UsdGeom, UsdPhysics

def mass_of(p):
    return UsdPhysics.MassAPI(p).GetMassAttr().Get() if p.HasAPI(UsdPhysics.MassAPI) else 0

def counted(p):  # body に質量があれば、その下の形の質量は数えない（USD の決まり）
    q = p.GetParent()
    while not p.HasAPI(UsdPhysics.RigidBodyAPI) and q:
        if q.HasAPI(UsdPhysics.RigidBodyAPI):
            return mass_of(q) == 0
        q = q.GetParent()
    return True

for rid in ("flat", "tail", "cheironoid", "myrminoid", "arachnoid", "erichthonoid"):
    stage = Usd.Stage.Open(glob.glob(f"build/isaac/usd/{rid}/*.usdc")[0])
    prims = list(stage.Traverse())
    mass = sum(mass_of(p) for p in prims if counted(p))
    joints = [UsdPhysics.RevoluteJoint(p) for p in prims if p.IsA(UsdPhysics.RevoluteJoint)]
    limited = sum(abs(j.GetLowerLimitAttr().Get()) < 1e30 for j in joints)
    double = sum(n > 1 for n in Counter(str(j.GetBody1Rel().GetTargets()) for j in joints).values())
    zero = sum(p.HasAPI(UsdPhysics.CollisionAPI) and p.HasAPI(UsdPhysics.MassAPI) and mass_of(p) == 0 and p.GetName() != "floor" for p in prims)
    kind = Counter()
    for p in prims:
        if p.GetTypeName() == "MjcActuator":
            bias = p.GetAttribute("mjc:biasPrm").Get()
            general = p.GetAttribute("mjc:ctrlLimited").Get() == "true"
            kind["general" if general else "position" if bias[1] else "velocity"] += 1
    kinds = "、".join(f"{k} {v}" for k, v in kind.items())
    print(f"{rid}: {mass:.3f} kg、{UsdGeom.GetStageUpAxis(stage)} 上、関節 {len(joints)}（範囲あり {limited}、2 軸の body {double}）、質量 0 の形 {zero}、指令 {kinds}")

stage = Usd.Stage.Open(glob.glob("build/isaac/usd/cheironoid/*.usdc")[0])
j = next(p for p in stage.Traverse() if p.GetName() == "l0_hip" and p.IsA(UsdPhysics.RevoluteJoint))
damping = j.GetAttribute("newton:damping").Get()
armature = j.GetAttribute("newton:armature").Get()
print(f"l0_hip: newton:damping {damping:.5f}、newton:armature {armature:.3f}")
'
```

```text
flat: 0.290 kg、Z 上、関節 2（範囲あり 0、2 軸の body 0）、質量 0 の形 2、指令 general 2
tail: 0.515 kg、Z 上、関節 3（範囲あり 1、2 軸の body 0）、質量 0 の形 0、指令 general 3
cheironoid: 1.980 kg、Z 上、関節 19（範囲あり 19、2 軸の body 2）、質量 0 の形 4、指令 position 19
myrminoid: 2.420 kg、Z 上、関節 25（範囲あり 25、2 軸の body 2）、質量 0 の形 6、指令 position 25
arachnoid: 2.860 kg、Z 上、関節 31（範囲あり 31、2 軸の body 2）、質量 0 の形 8、指令 position 31
erichthonoid: 1.900 kg、Z 上、関節 17（範囲あり 7、2 軸の body 2）、質量 0 の形 0、指令 velocity 10、position 7
l0_hip: newton:damping 0.00349、newton:armature 0.002
```

読み取れること。

- 合計の質量は、`robots.simulate()` が返す質量と同じ（[07 章](07-mujoco.md)）。
- MJCF の `damping="0.2"` は `newton:damping` 0.00349 になった。0.2 × π / 180 で、度あたりの値に直されている。
- `general` はモーターの式（duty から逆起電力の分を引いてトルクを出す）で、`flat` の車輪と、`tail` の車輪としっぽにある。

**質量 0 に注意する。** USD の `physics:mass` は「0 でなければ、その値を質量にする」と定義されている（`UsdPhysicsMassAPI` の属性の説明）。
0 は「指定なし」なので、エンジンが形と密度（既定 1000 kg/m³）から質量を足す可能性がある（[UsdPhysics](https://openusd.org/release/api/usd_physics_page_front.html)、確認 2026-12-23）。
半径 10 mm の球なら 1 個 4.2 g である。PhysX がどう扱うかは確かめていない【未確認】。

<details><summary>▶ 深掘り: Isaac Sim 6.3.0 の importer が PhysX 向けに書く値</summary>

以下は 6.3.0 の[変換のソース](https://github.com/isaac-sim/IsaacSim/blob/v6.3.0/source/extensions/isaacsim.asset.importer.utils/isaacsim/asset/importer/utils/impl/mjc_to_physx_conversion_utils.py)を読んだ結果である（確認 2026-12-23）。走らせてはいない。

| MJCF | PhysX 向けの Drive | この章のロボットの値 |
| --- | --- | --- |
| `position` | stiffness = kp × π / 180、damping = kv × π / 180、maxForce = forcerange | 0.349、0、脚と腰 1.5・腕 0.23 |
| `velocity` | stiffness = 0、damping = kv × π / 180 | 0、0.00349、maxForce 0.076 |
| `general`（`ctrllimited="true"`） | 警告を出して、駆動の値を書かない | `flat` と `tail` は指令を受けない |

`general` の関節を PhysX で動かすときは、毎ステップで自分でトルクを計算して与える（ω は rad/s）。
車輪は `τ = 0.05 × duty − 0.0016667 × ω`。`tail` のしっぽは `τ = 1.08 × duty − (1.08 / 7.0) × ω`。

**6.2 以前は結果が違う。** ゲインが度に直されず 57.3 倍になる不具合と、関節の減衰などが PhysX に移らない不具合が報告された。
6.3 で直したと回答されている（[#857](https://github.com/isaac-sim/IsaacSim/issues/857)、[#856](https://github.com/isaac-sim/IsaacSim/issues/856)、確認 2026-12-23）。古い版で作った USD は作り直す。
ただし 6.3.0 のソースで `physxJointAxis` を書く所は、D6 にまとめた関節だけに見える。
1 軸の関節で `newton:damping` と `newton:armature` が PhysX に効くかは、画面か API で確かめる【未確認】。

</details>

## 6. 同じ指令で動かして比べる

### 6.1 CPU の Newton で（実行済み）

Newton は NVIDIA の GPU が無くても CPU で動いた。3 節の USD を読み込み、書き出した指令を与える。
版は Isaac Sim 6.3.0 の固定に合わせる。初回はダウンロード（数百 MB）と、カーネルのコンパイルで数分かかる。

1 秒立たせてから 4 秒進ませる。[07 章](07-mujoco.md)の測り方と同じである。

```bash
uv run --no-project --python 3.12 --with "newton[sim]==1.9.0" --with mujoco-core==4.1.0 --with mujoco-warp==4.1.0 --with newton-usd-schemas==0.9.0 --with usd-exchange==3.1.0 python -c '
import glob, json, math
import newton, warp as wp

wp.config.log_level = wp.LOG_WARNING

def run(rid, label, cpu=True, self_collide=False, wrong=False):
    b = newton.ModelBuilder()
    newton.solvers.SolverMuJoCo.register_custom_attributes(b)
    b.add_usd(glob.glob(f"build/isaac/usd/{rid}/*.usdc")[0], enable_self_collisions=self_collide)
    m = b.finalize(device="cpu")
    solver = newton.solvers.SolverMuJoCo(m, use_mujoco_cpu=cpu, njmax=500, nconmax=100)
    s0, s1, c = m.state(), m.state(), m.control()
    newton.eval_fk(m, m.joint_q, m.joint_qd, s0)
    acts = [p.rsplit("/", 1)[-1] for p in m.mujoco.actuator_target_label]
    joints = [p.rsplit("/", 1)[-1] for p in m.joint_label]
    direct = m.mujoco.ctrl_source.numpy() == newton.solvers.SolverMuJoCo.CtrlSource.CTRL_DIRECT
    q0, qd0, mode = m.joint_q_start.numpy(), m.joint_qd_start.numpy(), m.joint_target_mode.numpy()
    ctrl, tq, tqd = c.mujoco.ctrl.numpy(), c.joint_target_q.numpy(), c.joint_target_qd.numpy()
    base = next(i for i, p in enumerate(m.body_label) if p.endswith(("/base", "/chassis")))
    commands = json.load(open(f"build/isaac/{rid}.json"))
    tilt = 0.0
    for k in range(2500):
        for name, v in (commands[k - 500] if k >= 500 else {}).items():
            a, j = acts.index(name), joints.index(name)
            if wrong or direct[a]:  # general は ctrl に書く
                ctrl[a] = v
            elif mode[qd0[j]] == newton.JointTargetMode.VELOCITY:
                tqd[qd0[j]] = v
            else:
                tq[q0[j]] = v
        solver.step(s0, s1, c, None, 0.002)
        s0, s1 = s1, s0
        q = s0.body_q.numpy()[base]  # x, y, z, qx, qy, qz, qw
        tilt = max(tilt, math.degrees(math.acos(min(1.0, 1 - 2 * (q[3] ** 2 + q[4] ** 2)))))
        if k == 499:
            x0, y0 = q[0], q[1]
    x, y = q[0] - x0, q[1] - y0
    print(f"{rid}（{label}）: 前へ {x:.3f} m、横へ {abs(y):.3f} m、傾き {tilt:.1f} 度、接触の組 {m.shape_contact_pair_count}")

for rid in ("flat", "cheironoid", "myrminoid", "arachnoid", "erichthonoid"):
    run(rid, "MuJoCo")
run("cheironoid", "MuJoCo Warp", cpu=False)
run("cheironoid", "自己衝突あり", self_collide=True)
run("cheironoid", "指令の書き先を間違えた", wrong=True)
'
```

```text
flat（MuJoCo）: 前へ 2.111 m、横へ 0.000 m、傾き 0.0 度、接触の組 5
cheironoid（MuJoCo）: 前へ 0.214 m、横へ 0.009 m、傾き 7.3 度、接触の組 23
myrminoid（MuJoCo）: 前へ 0.264 m、横へ 0.000 m、傾き 0.5 度、接触の組 31
arachnoid（MuJoCo）: 前へ 0.269 m、横へ 0.000 m、傾き 0.5 度、接触の組 39
erichthonoid（MuJoCo）: 前へ 0.396 m、横へ 0.000 m、傾き 0.0 度、接触の組 17
cheironoid（MuJoCo Warp）: 前へ 0.214 m、横へ 0.009 m、傾き 7.3 度、接触の組 23
cheironoid（自己衝突あり）: 前へ 0.213 m、横へ 0.011 m、傾き 7.3 度、接触の組 247
cheironoid（指令の書き先を間違えた）: 前へ 0.000 m、横へ 0.000 m、傾き 0.2 度、接触の組 23
```

`MuJoCo` と `MuJoCo Warp` は、Newton の中のソルバーの名前である。[07 章の表](07-mujoco.md)の「前へ」と比べる。

- **この組み合わせでは、変換しても動きはほぼ同じだった。** 指令を書き出した 5 台の「前へ」は、07 章との差が 3 mm 以内だった。MJCF の値が USD を通って残り、ソルバーが MuJoCo の系統だからである。
- **指令の書き先を間違えると、エラーも出ずに動かない。** Newton は `position` の指令を `joint_target_q` で受け、`general` の指令を `mujoco.ctrl` で受ける。
- 自己衝突を入れると接触の組が大きく増える。この指令では、結果はあまり変わらなかった。

この比較は PhysX の結果ではない。Isaac Sim の既定の PhysX では、次の節の差が出うる。

### 6.2 Isaac Sim で【未実行】

4 節で作った USD に、同じ指令を与える下書きである。API の名前は 6.3.0 のソースで確かめたが、走らせていない。
prim の道は、読み込んだ後の Stage の窓で確かめて直す。

```python
from isaacsim import SimulationApp

app = SimulationApp({"headless": True})

import json

import isaacsim.core.experimental.utils.app as app_utils
import isaacsim.core.experimental.utils.stage as stage_utils
from isaacsim.core.experimental.prims import Articulation
from isaacsim.core.simulation_manager import SimulationManager

stage_utils.create_new_stage()
stage_utils.add_reference_to_stage("/abs/build/isaac/sim/cheironoid/cheironoid.usda", "/World/robot")
SimulationManager.setup_simulation(dt=0.002, device="cpu")
robot = Articulation("/World/robot/Geometry/base")  # articulation root の道
app_utils.play()
commands = json.load(open("/abs/build/isaac/cheironoid.json"))
dofs = robot.get_dof_indices(list(commands[0]))
for k in range(2500):
    if k >= 500:
        robot.set_dof_position_targets(list(commands[k - 500].values()), dof_indices=dofs)
    SimulationManager.step()
    if k in (499, 2499):
        print(robot.get_world_poses()[0].numpy()[0])
app.close()
```

`erichthonoid` は履帯の 10 関節だけを `set_dof_velocity_targets` に変え、腕と腰の 7 関節は位置の指令のままにする。`flat` の車輪は `set_dof_efforts` に変える。`tail` は [tail.py](../../src/physlearn/tail.py) の制御を移す必要がある。

## 7. 差の原因を切り分ける

PhysX と MuJoCo の結果がずれたら、次の順で 1 つずつ確かめる。

1. **静止**: 指令なしで立つか。高さと傾きを比べる。違えば、質量・慣性・起点・床を見る。
2. **空中で 1 関節**: 胴を固定し、1 関節だけ角度を変える。違えば、軸の向き・ゲインの単位・トルクの上限・減衰・armature を見る。
3. **床の上で同じ指令**: 違いが残れば接触である。摩擦、時間刻み、ソルバーの繰り返し回数を見る。

「この違いはどれだけ効くか」は、手元の MuJoCo で先に試せる。MJCF を 1 か所だけ壊して動かす。

```bash
uv run --extra mujoco python -c '
import math
from physlearn.robots import build, simulate

def show(rid, label, xml):
    r = simulate(rid, xml=xml)
    d, a = r["forward"], r["tilt"]
    print(f"{rid}（{label}）: 前へ {d:.3f} m、傾き {a:.1f} 度")

x = build("flat")
show("flat", "そのまま", x)
show("flat", "キャスターに摩擦", x.replace("condim=\"1\" priority=\"1\"", ""))
x = build("cheironoid")
show("cheironoid", "そのまま", x)
show("cheironoid", "関節の減衰なし", x.replace("damping=\"0.2\" ", ""))
show("cheironoid", "kp が 57.3 倍", x.replace("kp=\"20\"", f"kp=\"{20 * 180 / math.pi:.0f}\""))
x = build("arachnoid")
foot = 1000 * 4 / 3 * math.pi * 0.01 ** 3
show("arachnoid", "そのまま", x)
show("arachnoid", "足の球に密度ぶんの質量", x.replace("type=\"sphere\" mass=\"0\"", f"type=\"sphere\" mass=\"{foot:.5f}\""))
'
```

```text
flat（そのまま）: 前へ 2.110 m、傾き 0.1 度
flat（キャスターに摩擦）: 前へ 0.140 m、傾き 0.2 度
cheironoid（そのまま）: 前へ 0.214 m、傾き 7.3 度
cheironoid（関節の減衰なし）: 前へ 0.205 m、傾き 8.8 度
cheironoid（kp が 57.3 倍）: 前へ 0.194 m、傾き 7.9 度
arachnoid（そのまま）: 前へ 0.269 m、傾き 0.5 度
arachnoid（足の球に密度ぶんの質量）: 前へ 0.269 m、傾き 0.5 度
```

**一番大きいのはキャスターの摩擦だった。** 2.11 m が 0.14 m になった。
PhysX では、摩擦 0 の物理マテリアルをキャスターに付け、`frictionCombineMode` を `min` にする。
PhysX の既定は 2 つの値の平均である。2 つのモードが違うときは、番号の大きい方（平均より min）が使われる（[PxCombineMode](https://nvidia-omniverse.github.io/PhysX/physx/5.6.1/_api_build/structPxCombineMode.html)、[PxMaterial](https://nvidia-omniverse.github.io/PhysX/physx/5.1.0/_build/physx/latest/class_px_material.html)、確認 2026-12-23）。

kp が 57.3 倍でも歩く距離の差は小さい。トルクの上限 1.5 N·m で切られるためと考える（推定）。
**結果が似ていても、ゲインが合っている証拠にはならない。** 手順 2 で関節を直接見る。

<details><summary>▶ 深掘り: PhysX と MuJoCo の接触の違い</summary>

| 項目 | MuJoCo | PhysX |
| --- | --- | --- |
| 考え方 | 柔らかい接触。最適化の問題として解く（[Computation](https://mujoco.readthedocs.io/en/stable/computation/index.html)） | 繰り返しで解く。TGS と PGS の 2 つのソルバー（[Rigid Body Dynamics](https://nvidia-omniverse.github.io/PhysX/physx/5.6.1/docs/RigidBodyDynamics.html)） |
| 硬さや当たり方の指定 | `solref`、`solimp` | 反復の回数、`contactOffset`、`restOffset`（[接触の設定](https://nvidia-omniverse.github.io/PhysX/physx/5.6.1/docs/AdvancedCollisionDetection.html)） |
| 2 つの摩擦の合わせ方 | 大きい方（`priority` が同じとき。[07 章](07-mujoco.md)） | 既定は平均 |
| 円柱 | そのまま解く | 凸の網目で近似する設定がある（[Colliders](https://docs.omniverse.nvidia.com/kit/docs/omni_physics/latest/dev_guide/rigid_bodies_articulations/collision.html)） |

出典の確認はすべて 2026-12-23。

変換した USD には `newton:contactStiffness = 2500`、`newton:contactDamping = 100` が書かれていた。
MJCF の `solref` の既定 [0.02, 1] から出る値（1 / 0.02² と 2 / 0.02）と一致する。
この 2 つは PhysX の対応表に無い。時間刻み（`newton:timeStepsPerSecond`）と自己衝突（`newton:selfCollisionEnabled`）は PhysX に移ると書かれている（[Newton Schema](https://docs.omniverse.nvidia.com/kit/docs/omni_physics/latest/dev_guide/schemas/newtonSchema.html)、確認 2026-12-23）。

</details>

## 8. ロボットごとの引っかかり

「変換した USD」の列はこの PC で確かめた。「PhysX」の列は文書かソースを読んだだけで、走らせていない。

| MJCF の要素 | 使うロボット | 変換した USD | PhysX（Isaac Sim 6.3.0） |
| --- | --- | --- | --- |
| `position` | 脚型 3 台と `erichthonoid` | `MjcActuator` が残る | 度あたりの Drive になる（ソース） |
| `velocity` | `erichthonoid` | 同上 | damping だけの Drive になる（ソース） |
| `general` | `flat`、`tail` | 同上。Newton で動いた | Drive にならない（ソース） |
| 同じ body に関節 2 つ（肩） | 脚型 3 台と `erichthonoid` | 回転関節 2 つ | importer が D6 にまとめる（文書）。動きは【未確認】 |
| 足の球（質量 0） | 脚型 3 台 | `physics:mass = 0` | 密度から質量が足される可能性【未確認】 |
| キャスター（`condim="1"`） | `flat` | `mjc:condim` は残るが、摩擦は 1 | 摩擦 1 で引きずる可能性【推定】 |
| `contype` と `conaffinity` | 脚型 3 台と `erichthonoid` | **移らない** | 自己衝突は既定で切（ソース）。入れると部品どうしが当たる |
| 円柱の車輪（履帯の近似） | `erichthonoid` | `Cylinder` | 車輪に使える（文書）。凸の近似にするかを確かめる |
| `timestep`、`implicitfast` | 脚型 3 台と `erichthonoid` | `PhysicsScene` に残る | 時間刻みは移る。積分の指定は移らない |
| 床の `plane` | 全部 | **ロボットの USD の中にある** | 並列に並べる前に MJCF から消す |
| 光と、IMU のセンサー | 光は脚型と `erichthonoid`、センサーは `flat`・`tail` | 移らない（警告） | Isaac Sim の IMU センサーを別に付ける |
| 関節の範囲（`range`） | 車輪以外の関節 | 上下限が度で入る | `UsdPhysics` の上下限として移る見込み【未確認】。値は仮なので、実物の可動範囲に合わせて直す |

ロボット別に、一番先に見る所は次のとおり。

- `flat`: 車輪の指令（`general`）とキャスターの摩擦。
- `tail`: 2 輪で立つので、制御が無いと倒れる。IMU を付け、車輪としっぽのトルクを自分で計算して与える。制御の周期と遅れを [tail.py](../../src/physlearn/tail.py) にそろえる。
- `cheironoid`: 足の接触と摩擦。対角の 2 本で立つので、差が傾きに出やすい。
- `myrminoid`、`arachnoid`: 回転関節が多い（25、31）。名前の順と軸を表にして比べる。
- `erichthonoid`: 車輪 10 個の接触。旋回は近似の影響が大きい（[07 章](07-mujoco.md)）。

<details><summary>▶ 深掘り: Isaac Lab で並列に学習する（脚型の歩行へ進むとき）</summary>

07 章の歩き方は決まった動きで、センサーを見ない。凹凸や外からの力に耐えるには、観測から関節の指令を出す方策を学習する。

まず付属の歩行の課題を 1 つ動かす（【未実行】。課題の名前は 3.1.0 の[ソース](https://github.com/isaac-sim/IsaacLab/blob/v3.1.0/source/isaaclab_tasks/isaaclab_tasks/core/velocity/config/anymal_d/__init__.py)で確かめた）。

<!-- docs_check: skip 未実行。Isaac Sim / Isaac Lab が要る -->
```sh
git clone --branch v3.1.0 --depth 1 https://github.com/isaac-sim/IsaacLab.git
cd IsaacLab
uv run isaaclab train --rl_library rsl_rl --task Isaac-Velocity-Flat-AnymalD physics=newton_mjwarp
```

自分のロボットを足すときに決める物は次のとおり。

1. 読み込んだ USD と、関節ごとの硬さ・減衰・トルクの上限。
2. 観測（IMU、関節の角度と速度、速度の指令）。実機で測れる物だけにする。
3. 報酬（指令の速度に合う、傾かない、トルクが小さい）と、打ち切る条件（胴が床に着く）。
4. ばらつかせる値（質量、摩擦、ゲイン、遅れ）。これが Sim2Real の備えになる（[基礎編 06 章](../textbook/06-sim2real.md)）。

Newton を使う学習は CUDA の使える NVIDIA GPU が要る。画面を出さなければ RT コアは要らない。
既定の CUDA 13 の組は Turing 世代以降が必要（[Isaac Lab の入れ方](https://isaac-sim.github.io/IsaacLab/v3.1.0/source/isaaclab/installation.html)、確認 2026-12-23）。

</details>

<details><summary>▶ 深掘り: GPU を借りるか、買うか</summary>

先に、GPU が何に要るかを分ける。

| したいこと | 要る物 |
| --- | --- |
| USD を作って中を調べる、CPU の Newton で 1 台を動かす | この PC（実行した） |
| Newton で並列に学習する（画面なし） | CUDA の使える NVIDIA GPU |
| Isaac Sim の画面、カメラ、RTX のセンサー | RT コアのある GPU、VRAM 16 GB 以上 |

借りる場合。公式の[クラウドの案内](https://docs.isaacsim.omniverse.nvidia.com/latest/installation/install_cloud.html)には NVIDIA Brev、AWS、Azure、GCP などがある（確認 2026-12-23）。

- Brev の手順は L40S を 1 枚選び、6.3.0 のコンテナを動かし、ブラウザーで見る（[Brev の手順](https://docs.isaacsim.omniverse.nvidia.com/latest/installation/install_advanced_cloud_setup_brev.html)、確認 2026-12-23）。
- **映像の配信には認証も暗号化も無い。** ポート（49100、47998、8210）は自分の IP にだけ開ける（同じページ）。
- Brev は動かした時間で課金する。停止中はストレージ代だけで、削除すると課金は止まる（[GPU Instances](https://docs.nvidia.com/brev/concepts/gpu-instances)、確認 2026-12-23）。
- L40S の時間単価は、今回は確かめられなかった。Brev の画面で見る。

買う場合は、RTX 4080 以上、RAM 32 GB 以上（推奨 64 GB）の Ubuntu 24.04 か Windows 11 の PC が要る。

決め方: 「時間単価 × 使う時間 + ストレージ代」が本体の値段に近づくまでは借りる。

</details>

<details><summary>▶ 深掘り: 今の Omniverse の構成とライセンス</summary>

- **Omniverse Launcher は無くなった。** 2025 年 10 月 1 日から使えない。Nucleus Workstation と Nucleus Cache も同じ。Isaac Sim を動かすのに Nucleus は要らない（[入れ方の文書](https://docs.isaacsim.omniverse.nvidia.com/latest/installation/install_workstation.html)、確認 2026-12-23）。
- Omniverse のアプリは **Kit** という土台の上に作る。USD Composer、USD Explorer、USD Viewer などは [kit-app-template](https://github.com/NVIDIA-Omniverse/kit-app-template) のひな形から自分でビルドする（確認 2026-12-23）。
- Isaac Sim も Kit のアプリである。zip、pip、コンテナで直接入れる。
- Isaac Sim のソースは Apache-2.0。Kit SDK は NVIDIA Omniverse License、付属の 3D モデルは Isaac Sim Asset License（[LICENSE](https://github.com/isaac-sim/IsaacSim/blob/v6.3.0/LICENSE)、確認 2026-12-23）。
- 社内の研究開発は無料。Isaac Sim を Kit ごと第三者に配る・サービスとして出すには NVIDIA AI Enterprise のライセンスが要る（[License FAQ](https://docs.isaacsim.omniverse.nvidia.com/latest/common/license-faq.html)、確認 2026-12-23）。

</details>

## 確かめ方

<!-- docs_check: skip この章の検査そのもの -->
```bash
uv sync --all-extras
uv run python -m physlearn.docs_check doc/robot/08-isaac-omniverse.md --mujoco
```

この章の `text` のブロックを走らせ直して比べる。ネットワークが要る（初回は数百 MB を取る）。
Isaac Sim の手順は、この検査に含まれない。

## 演習

1. `cheironoid.xml` の `kp="20"` を `kp="10"` にして変換すると、USD のどの値が変わるか。PhysX の Drive の stiffness はいくつになるはずか。
   <details><summary>答え</summary>

   `MjcActuator` の `mjc:gainPrm` の先頭が 10、`mjc:biasPrm` の 2 番目が −10 になる。PhysX の stiffness は 10 × π / 180 = 0.175 N·m/度。

   </details>

2. `arachnoid` の足の球 8 個に密度 1000 kg/m³ の質量が足されると、合計はいくつになるか。歩きは変わるか。
   <details><summary>答え</summary>

   球 1 個は 4/3 × π × 0.01³ × 1000 = 4.2 g。8 個で 34 g 増え、2.860 kg が約 2.894 kg になる。7 節の結果では、歩く距離も傾きも表示の桁では変わらなかった。

   </details>

3. 5 節の表の「床と原点」で、床を消さずに 100 台を 1 つの場面に並べると何が起きるか。
   <details><summary>答えの考え方</summary>

   2 節の参照の例と同じように、ロボットの USD の中身が全部 100 回呼ばれる。床も 100 枚でき、同じ高さに重なる。接触が重複し、計算が増える。場面に床を 1 枚だけ置き、ロボットの USD からは消す。

   </details>

## 確かめていないこと

- Isaac Sim と Isaac Lab は入れていない。4 節、6.2 節、`sh` のコマンドは【未実行】。
- importer が足す処理（PhysX の Drive、D6 への統合、層の分割）は、ソースと文書を読んだだけである。
- PhysX で、質量 0 の球、`mjc:condim`、肩の 2 軸、1 軸の関節の減衰と armature がどう扱われるか。
- CPU の Newton の比較は、MuJoCo の系統のソルバーだけである。Newton の他のソルバー（XPBD など）は比べていない。
- Isaac Sim の IMU センサーの付け方と、座標の向き。
- クラウドの料金と、実際の起動。
- 調べた内容の一覧は[調査の記録](../research/2026-12-23-isaac-omniverse.md)。
