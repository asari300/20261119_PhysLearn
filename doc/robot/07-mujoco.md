# 07. MuJoCo で 6 種類を動かす

## この章でわかること

- MJCF（MuJoCo のモデルの XML）の読み方。
- 6 種類のロボットの MJCF を作る生成器 [robots.py](../../src/physlearn/robots.py) の使い方。
- 6 種類を開ループ（センサーを見ない決まった動き）で動かした結果。
- 脚のサーボにかかるトルクと速さが、選んだ部品の値に収まるか。
- このモデルが実物と違う所。

MuJoCo と 2 輪車の基本は、基礎編の [06 章（Sim2Real）](../textbook/06-sim2real.md)と [16 章（筐体）](../textbook/16-enclosure.md)を見る。
**寸法と質量は仮の値で、実機は作っていない。** 値は [cad/dimensions.csv](../../cad/dimensions.csv) の「発展編」の行から読む。

## 1. MJCF の読み方

`cheironoid` の MJCF の一部（生成器の出力を整形して抜いた。`...` は省略）。

```xml
<option timestep="0.002" integrator="implicitfast" />
<default>
  <joint damping="0.2" armature="0.002" />
  <geom contype="1" conaffinity="0" />
</default>
<worldbody>
  <geom name="floor" type="plane" size="5 5 0.1" conaffinity="1" />
  <body name="base" pos="0 0 0.0686327">
    <freejoint />
    <geom type="box" mass="0.5" size="0.12 0.07 0.02" />
    <body name="l0_coxa" pos="0.1 0.07 0">
      <joint name="l0_yaw" type="hinge" axis="0 0 -1" range="-30 30" />
      <geom type="capsule" mass="0.0733333" fromto="0 0 0 0 0.03 0" size="0.01" />
      ...
<actuator>
  <position name="l0_yaw" joint="l0_yaw" kp="20" forcerange="-1.5 1.5" />
```

| 書き方 | 意味 |
| --- | --- |
| `body` の入れ子 | 部品の親子。子の `pos` は親から見た位置 [m] |
| `freejoint` | 胴が空間を自由に動ける |
| `joint type="hinge"` | 1 軸の回転。`axis` が軸の向き。`range` は動く範囲 [度] |
| `geom` | 形と質量。`box` の `size` は全長の半分 |
| `position` | 目標の角度へ向かうサーボ。`kp` は硬さ、`forcerange` はトルクの上限 [N·m] |
| `velocity` | 目標の角速度へ向かうモーター（履帯の車輪に使う） |

座標は x が前、y が左、z が上。脚型は **関節角がすべて 0 の姿勢が、立った姿勢** になるように作ってある。

## 2. 生成器の使い方

<!-- docs_check: skip 画面を開くコマンドがあり、出力も貼っていない -->
```bash
uv sync --extra mujoco
uv run python -m physlearn.robots cheironoid                  # 表示するだけ
uv run python -m physlearn.robots cheironoid --mjcf out.xml   # MJCF を書き出す（08 章で使う）
uv run python -m physlearn.robots cheironoid --view           # 画面で見る【未確認】
```

`--view` は `mujoco.viewer` の窓を開く。窓の表示は確かめていない【未確認】。

Python からは `build(id)` が MJCF の文字列を返し、`simulate(id)` が結果の辞書を返す。

| id | 作り方 |
| --- | --- |
| `flat` | 基礎編の `cad.to_mjcf()` そのまま |
| `tail` | 2 輪だけで立ち、車輪としっぽのサーボで胴の傾きを保つ（[tail.py](../../src/physlearn/tail.py)、[11 章](11-tail.md)） |
| `cheironoid`・`myrminoid`・`arachnoid` | 1 つの関数。脚の数（4・6・8）だけが違う |
| `erichthonoid` | 車台と、片側 5 個の車輪（履帯の近似） |

上半身は 4 台で共通で、胴の前の端に載せる。関節は腰のヨー 1 つと、腕 3 つ × 2 本（肩のピッチ、肩のロール、肘のピッチ）。頭は動かない。

## 3. 6 種類の結果

アクチュエーターのトルクの上限は `robots.py` の `SERVOS` の 1 か所にある。部品は[03 章](03-circuit-parts.md)で選んだ（出典は[調査](../research/2026-12-23-robot-parts.md)、確認 2026-12-23）。

| 使う所 | 部品 | sim の上限 [N·m] | 無負荷の速さ [rad/s] |
| --- | --- | ---: | ---: |
| 脚・腰 | STS3215-C018（LiFe 9.9 V。定格 0.98 N·m、無負荷は 9.9 V で約 3.9 rad/s） | 1.5 | 4.4 |
| 腕 | SCS0009 | 0.23 | 10.5 |
| しっぽ | MG996R | 1.08 | 7.0 |
| 履帯（片側） | STS3215-C001 の速度モード | 0.38 | 4.4 |

脚・腰の 1.5 と 4.4 は、C018 に決める前の STS3215-C001（6 V）に合わせた値のままにした。上限の 1.5 N·m は控えめな値である。
CLI が出す「定格 0.39」と「無負荷 4.4」も **C001 の 6 V の値** である。

1 秒立たせてから、4 秒進ませた。`tail` の 1 秒は、しっぽを床に着けて止まっている。「傾き」は胴の上向きの軸と鉛直の角度。「トルク」はアクチュエーターが出した大きさの最大。傾きとトルクは、止まっている 1 秒も含む。脚の関節の速さとトルクの二乗平均は、歩いている 4 秒だけを見る。

```
$ uv run python -m physlearn.robots flat
flat: 質量 0.290 kg、重心の高さ 30 mm、関節 2
4 秒動かした: 前へ 2.110 m、横へ -0.000 m、胴の傾きの最大 0.1 度、トルクの最大 0.03 N·m
```

```
$ uv run python -m physlearn.robots cheironoid
cheironoid: 質量 1.980 kg、重心の高さ 96 mm、関節 19
4 秒動かした: 前へ 0.214 m、横へ -0.009 m、胴の傾きの最大 7.3 度、トルクの最大 1.07 N·m
脚の関節: 速さの最大 3.04 rad/s（指令は 2.23、サーボの無負荷は 4.4）、トルクの二乗平均が一番大きい関節 0.47 N·m（定格 0.39）
```

```
$ uv run python -m physlearn.robots myrminoid
myrminoid: 質量 2.420 kg、重心の高さ 91 mm、関節 25
4 秒動かした: 前へ 0.264 m、横へ -0.000 m、胴の傾きの最大 0.5 度、トルクの最大 0.74 N·m
脚の関節: 速さの最大 2.68 rad/s（指令は 2.23、サーボの無負荷は 4.4）、トルクの二乗平均が一番大きい関節 0.47 N·m（定格 0.39）
```

```
$ uv run python -m physlearn.robots arachnoid
arachnoid: 質量 2.860 kg、重心の高さ 88 mm、関節 31
4 秒動かした: 前へ 0.269 m、横へ -0.000 m、胴の傾きの最大 0.5 度、トルクの最大 0.68 N·m
脚の関節: 速さの最大 2.64 rad/s（指令は 2.23、サーボの無負荷は 4.4）、トルクの二乗平均が一番大きい関節 0.38 N·m（定格 0.39）
```

```
$ uv run python -m physlearn.robots erichthonoid
erichthonoid: 質量 1.900 kg、重心の高さ 67 mm、関節 17
4 秒動かした: 前へ 0.396 m、横へ +0.000 m、胴の傾きの最大 0.0 度、トルクの最大 0.08 N·m
```

`tail` の出力は 5 節にある。まとめると次の表になる。

| id | 質量 [kg] | 重心の高さ [mm] | 関節 | 4 秒で前へ [m] | 傾きの最大 [度] | トルクの最大 [N·m] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `flat` | 0.290 | 30 | 2 | 2.110 | 0.1 | 0.03 |
| `tail` | 0.515 | 79 | 3 | 0.739 | 27.6 | 0.27 |
| `cheironoid` | 1.980 | 96 | 19 | 0.214 | 7.3 | 1.07 |
| `myrminoid` | 2.420 | 91 | 25 | 0.264 | 0.5 | 0.74 |
| `arachnoid` | 2.860 | 88 | 31 | 0.269 | 0.5 | 0.68 |
| `erichthonoid` | 1.900 | 67 | 17 | 0.396 | 0.0 | 0.08 |

`flat`・`tail` と他の 4 台は、モーターも指令の意味も違うので、距離を速さの優劣として比べない。
`tail` の傾きが大きいのは、前へ傾いて走るためである。4 秒の最初の約 0.7 秒は、しっぽで起き上がるのに使う。
### 脚のサーボの熱と速さ

定格トルクは、続けて出してよい目安である。CLI は C001（6 V）の定格 0.39 N·m と比べる。選んだ C018 の定格は 0.98 N·m である。

| id | トルクの二乗平均が一番大きい関節 [N·m] | C001 の定格 0.39 との比 | C018 の定格 0.98 との比 |
| --- | ---: | ---: | ---: |
| `cheironoid` | 0.47 | 1.2 倍 | 0.48 倍 |
| `myrminoid` | 0.47 | 1.2 倍 | 0.48 倍 |
| `arachnoid` | 0.38 | 0.97 倍 | 0.39 倍 |

- **C001 では、4 足と 6 足が定格を超え、8 足も余裕が無い。** 長く歩かせると熱くなる危険がある。C018 を選んだ理由の 1 つである。
- [01 章](01-requirements.md)の静的な見積もりでも、4 足のトロットは接地中に 0.583 N·m、二乗平均で 0.41 N·m になる。
- **C018 の定格の余裕は未確認である。** データシートの値どうしが合わず、発熱が C001 とほとんど変わらない可能性がある（[03 章](03-circuit-parts.md)の深掘り）。
- この sim は温度を計算しない。実機では短い時間だけ歩かせて、サーボから温度と電流を読む。熱いときは止めて休ませる。

関節の速さは、指令が最大 2.23 rad/s、実際の動きが最大 3.04 rad/s だった。C001 の 4.4 rad/s と C018 の約 3.9 rad/s より小さいので、歩容の周期と歩幅は変えていない。
ただし余裕は小さい。03 章の見積もりでは、歩行中に電圧が 8.1 V へ下がると C018 は約 3.2 rad/s になる（仮）。無負荷の速さはトルクを出していないときの値で、負荷があるときはもっと遅い。sim のサーボには速さの上限を入れていない。

## 4. 歩き方

足ごとに、1 周期（1 秒）の中の位置（位相）をずらすだけの表で決める。学習も最適化もしない。

| 脚の数 | 歩き方 | 接地している割合 | 同時に上げる脚 |
| ---: | --- | ---: | --- |
| 4 | トロット | 0.5 | 対角の 2 本 |
| 6 | 三脚歩容 | 0.5 | 3 本 |
| 8 | 交互歩容 | 0.5 | 4 本 |

接地している脚の足先は、胴から見て一定の速さで後ろへ動く。上げている脚は前へ戻る。
歩幅は 40 mm なので、滑らなければ速さは 40 mm ÷ 0.5 秒 = 0.08 m/s になる。
6 足と 8 足は 4 秒で 0.264〜0.269 m 進んだ（最初の 1 周期は歩幅を 0 から増やしている）。

4 足は対角の 2 本で支える。重心は胴の中心より 24 mm 前にあり、対角の線の上に無い。そのため胴が 7 度ほど傾く。6 足と 8 足は、いつも 3 本以上が重心の周りを囲むので 1 度も傾かない。

<details><summary>▶ 深掘り: 足先の位置から関節角を出す（逆運動学）</summary>

脚は「付け根ヨー、ももピッチ、すねピッチ」の 3 自由度。足先を前へ x、外へ r の位置に置きたいとする。

1. ヨー = atan2(x, r)。脚の面を足先の方へ向ける。
2. 脚の面の中の水平距離 = √(x² + r²) − 付け根の長さ。
3. 残りは、もも L1 とすね L2 の 2 本の棒の問題になる。余弦定理で膝の角度を出す。
4. ももの角度 = 足先の方向 − 膝が曲がった分の角度。

実装は `leg_angles()`。試験 [test_robots.py](../../tests/test_robots.py) が、指令どおりに足先が動くことを左右で確かめる。

ヨーだけを振って歩くと、足先は円弧を描き、接地中に横へ引きずる。逆運動学を使うと足先がまっすぐ後ろへ動く。

関連: [13 章](13-cheironoid.md)

</details>

<details><summary>▶ 深掘り: 4 足はなぜクロールでなくトロットにしたか</summary>

クロールは 1 本ずつ上げる歩き方で、いつも 3 本が接地する。安定しそうに見えるので、先に試した。

```
$ uv run python -c '
from physlearn import robots as R
for name, g in (("クロール", (0.75, (0.5, 0.75), (0.0, 0.25))), ("トロット", (0.5, (0.0, 0.5), (0.5, 0.0)))):
    R.GAIT[4] = g
    r = R.simulate("cheironoid")
    d, a, q = r["forward"], r["tilt"], r["torque"]
    print(f"{name}: 前へ {d:.3f} m、傾き {a:.1f} 度、トルク {q:.2f} N·m")
'
クロール: 前へ 0.104 m、傾き 7.6 度、トルク 1.43 N·m
トロット: 前へ 0.214 m、傾き 7.3 度、トルク 1.07 N·m
```

この機体では、クロールは上限 1.5 N·m の近くまでトルクを使い、進みも半分だった。上半身が前に載っているためと考えられる（切り分けはしていない）。重心を 3 本の足の内側へ移す動き（胴を揺らす）を足せば変わる可能性がある。それは作っていない。

</details>

## 5. しっぽ

`tail` は前後のキャスターを外し、2 輪だけで立つ。止まるときはしっぽの先を床に着けて 3 点で支える。走るときは上げて、車輪と一緒に胴の傾きを保つ。
止まるときの支えにはなるが、走っている間にしっぽを振る効果は小さい。設計と比べ方は [11 章](11-tail.md)にある。前の案（キャスター付きの車体にしっぽを足す）が効かなかった理由も 11 章にある。

```
$ uv run python -m physlearn.robots tail
tail: 質量 0.515 kg、重心の高さ 79 mm、関節 3
4 秒動かした: 前へ 0.739 m、横へ -0.000 m、胴の傾きの最大 27.6 度、トルクの最大 0.27 N·m
釣り合いの前傾角 17.9 度
しっぽ無し: 押し 0.1 N·s で 8.8 度・0.78 s、急発進と急停止 0.3 m/s で 5.7 度・0.50 s、耐える力積 前 0.12 後 0.12 N·s
固定: 押し 0.1 N·s で 4.2 度・0.60 s、急発進と急停止 0.3 m/s で 4.2 度・0.51 s、耐える力積 前 0.19 後 0.19 N·s
動かす: 押し 0.1 N·s で 4.4 度・0.72 s、急発進と急停止 0.3 m/s で 3.8 度・0.36 s、耐える力積 前 0.19 後 0.21 N·s
止まっている（しっぽ無し、車輪は自由）: 耐える力積 前 0.000 後 0.000 N·s
止まっている（しっぽを着く、車輪は自由）: 耐える力積 前 0.140 後 0.765 N·s
しっぽを着いた姿勢から立ち上がる: できた（0.71 s）
```

## 6. 履帯の近似と限界

MuJoCo に履帯を作る代わりに、片側に直径 70 mm の車輪を 5 個並べ、全部を同じ目標の速さで回す。片側のモーター（STS3215-C001 の速度モード）のトルクの上限 0.38 N·m は 5 個で等分する。指令の 2.86 rad/s は、無負荷の 4.4 rad/s より小さい。

実物の履帯と違う所は次のとおり。

- ベルトが無い。車輪の間の段差や隙間の越え方は、実物と違う。
- 張力、ベルトの伸び、転がり抵抗、脱輪が無い。
- 車輪は円柱なので、床との接触は車輪ごとの点になる。実物は面で触れる。
- 車輪どうしは機械的につながっていない。速さは別々のモーターが合わせる。

<details><summary>▶ 深掘り: その場旋回は滑る。車輪の数で値が変わる</summary>

左右を逆に回すと、滑らなければ角速度は 2 × 0.1 m/s ÷ 0.16 m = 1.25 rad/s。履帯は横に滑らないと曲がれないので、実際は小さくなる。

```
$ uv run python -c '
import math, mujoco
from physlearn import robots as R
for n in (2, 5, 9):
    R.TRACK_WHEELS = n
    m = mujoco.MjModel.from_xml_string(R.build("erichthonoid"))
    d = mujoco.MjData(m)
    for i in range(n):
        d.actuator(f"l{i}_wheel").ctrl, d.actuator(f"r{i}_wheel").ctrl = -0.1 / 0.035, 0.1 / 0.035
    yaw = []
    for _ in range(4):
        mujoco.mj_step(m, d, nstep=500)
        yaw.append(math.atan2(d.xmat[1][3], d.xmat[1][0]))
    print(f"車輪 {n} 個: 旋回 {(yaw[-1] - yaw[0]) / 3:.2f} rad/s")
'
車輪 2 個: 旋回 0.43 rad/s
車輪 5 個: 旋回 0.60 rad/s
車輪 9 個: 旋回 0.65 rad/s
```

近似の細かさで答えが変わる。**旋回の値は、実物を測って合わせないと使えない。**
直進は 2・5・9 個のどれでも、ほぼ指令どおりだった。

関連: [16 章](16-erichthonoid.md)

</details>

## 7. 接触・時間刻み・ゲイン

<details><summary>▶ 深掘り: 接触の扱い</summary>

- MuJoCo の接触は「柔らかい」接触で、少しめり込んで力が出る（[Computation](https://mujoco.readthedocs.io/en/stable/computation/index.html)、確認 2026-12-23）。
- 2 つの geom がぶつかるのは、片方の `contype` ともう片方の `conaffinity` に共通のビットがあるとき（同じページ）。この生成器は、ロボットの geom を `conaffinity="0"`、床を `conaffinity="1"` にする。**ロボットは床とだけぶつかり、脚・腕・胴はすり抜ける。** 腕が胴に当たる指令を出しても、sim は止めない。
- 2 つの geom の `priority` が同じなら、摩擦は大きい方が使われる。高い方があれば、その値が使われる（[Modeling の Contact parameters](https://mujoco.readthedocs.io/en/stable/modeling.html#contact-parameters)、確認 2026-12-23）。摩擦係数の既定値は 1（[XML Reference](https://mujoco.readthedocs.io/en/stable/XMLreference.html#body-geom-friction)、確認 2026-12-23）。

床の摩擦を下げると、4 足の進む距離が変わる。

```
$ uv run python -c '
from physlearn.robots import build, simulate
for mu in ("0.3", "0.6", "1.0"):
    x = build("cheironoid").replace("name=\"floor\"", f"name=\"floor\" priority=\"1\" friction=\"{mu}\"")
    d = simulate("cheironoid", xml=x)["forward"]
    print(f"床の摩擦 {mu}: 前へ {d:.3f} m")
'
床の摩擦 0.3: 前へ 0.284 m
床の摩擦 0.6: 前へ 0.255 m
床の摩擦 1.0: 前へ 0.214 m
```

摩擦が小さい方が遠くへ進んだ。足が滑れる方が、傾いて引っかかる損が小さいためと推定する（確かめていない）。摩擦は実物の床で変わるので、この値は信用しすぎない。

</details>

<details><summary>▶ 深掘り: 時間刻みとサーボのゲイン</summary>

```
$ uv run python -c '
from physlearn.robots import build, simulate
x = build("cheironoid")
for key, base, values in (("timestep", "0.002", ("0.0005", "0.001", "0.002", "0.005", "0.01")), ("kp", "20", ("5", "10", "20", "50"))):
    for v in values:
        r = simulate("cheironoid", xml=x.replace(f"{key}=\"{base}\"", f"{key}=\"{v}\""))
        d, a, q = r["forward"], r["tilt"], r["torque"]
        print(f"{key}={v}: 前へ {d:.3f} m、傾き {a:.1f} 度、トルク {q:.2f} N·m")
'
timestep=0.0005: 前へ 0.212 m、傾き 7.4 度、トルク 1.06 N·m
timestep=0.001: 前へ 0.212 m、傾き 7.4 度、トルク 1.06 N·m
timestep=0.002: 前へ 0.214 m、傾き 7.3 度、トルク 1.07 N·m
timestep=0.005: 前へ 0.219 m、傾き 7.4 度、トルク 1.09 N·m
timestep=0.01: 前へ 0.227 m、傾き 7.5 度、トルク 1.15 N·m
kp=5: 前へ 0.169 m、傾き 5.3 度、トルク 0.66 N·m
kp=10: 前へ 0.207 m、傾き 6.7 度、トルク 0.81 N·m
kp=20: 前へ 0.214 m、傾き 7.3 度、トルク 1.07 N·m
kp=50: 前へ 0.222 m、傾き 7.7 度、トルク 1.47 N·m
```

- **時間刻み**: 0.0005 と 0.002 の差は 1 % ほど。0.002（[既定値](https://mujoco.readthedocs.io/en/stable/XMLreference.html#option-timestep)、確認 2026-12-23）で足りる。値を変えて結果が大きく動くときは、刻みが粗いと疑う。
- **積分の方法**: 脚型と履帯は `implicitfast` にした。MuJoCo の文書が勧める方法である（[Computation](https://mujoco.readthedocs.io/en/stable/computation/index.html)、確認 2026-12-23）。`flat` と `tail` は基礎編の MJCF のままで、指定していない。
- **kp**: 大きいほど指令の角度に近づき、トルクが増える。実物のサーボの硬さは分からないので、20 は仮の値。**必要トルクは kp で 2 倍以上変わる。** サーボを選ぶときは、この表を幅として読む。
- `damping="0.2"` と `armature="0.002"`（歯車とモーターの慣性の分）も仮の値。表のトルクは、サーボが出した分だけで、`damping` の抵抗は含まない。

関連: [03 章](03-circuit-parts.md)、[05 章](05-modelica.md)

</details>

<details><summary>▶ 深掘り: 関節の抵抗をサーボの仕様から逆算した値にする</summary>

`damping="0.2"` と `armature="0.002"` は置いただけの値である。[05 章](05-modelica.md)で STS3215-C001 の仕様から逆算すると、`armature` は 0.0081、`damping` は 0.37、`frictionloss`（動く向きと逆にかかる一定の抵抗）は 0.11 になる。この値で 4 足と 6 足を走らせて比べた。

```
$ uv run python -c '
from physlearn.robots import build, simulate
for rid in ("cheironoid", "myrminoid"):
    base = build(rid)
    spec = base.replace("damping=\"0.2\" armature=\"0.002\"", "damping=\"0.37\" armature=\"0.0081\" frictionloss=\"0.11\"")
    for name, x in (("置いた値", base), ("逆算した値", spec)):
        r = simulate(rid, xml=x)
        d, v, q, s = r["forward"], r["speed"], r["torque"], r["rms"]
        print(f"{rid} {name}: 前へ {d:.3f} m、速さ {v:.2f} rad/s、トルクの最大 {q:.2f}・二乗平均 {s:.2f} N·m")
'
cheironoid 置いた値: 前へ 0.214 m、速さ 3.04 rad/s、トルクの最大 1.07・二乗平均 0.47 N·m
cheironoid 逆算した値: 前へ 0.216 m、速さ 2.60 rad/s、トルクの最大 1.31・二乗平均 0.64 N·m
myrminoid 置いた値: 前へ 0.264 m、速さ 2.68 rad/s、トルクの最大 0.74・二乗平均 0.47 N·m
myrminoid 逆算した値: 前へ 0.259 m、速さ 2.66 rad/s、トルクの最大 1.36・二乗平均 0.60 N·m
```

- 進む距離はほとんど変わらない。
- **トルクは増える。** 二乗平均は 0.60〜0.64 N·m で、C001 の定格 0.39 N·m の 1.5 倍を超える（C018 の定格 0.98 N·m の内側）。最大は上限 1.5 N·m に近づく。
- 3 節の表は置いた値の結果である。熱と余裕は、この表より悪い方に見ておく。
- 逆算した値も実物で測っていない。実物が届いたら、同定（[基礎編 05 章](../textbook/05-real2sim.md)の考え方）で決める。

関連: [05 章](05-modelica.md)、[03 章](03-circuit-parts.md)

</details>

## 確かめ方

<!-- docs_check: skip 検査そのもののコマンド -->
```bash
uv run pytest tests/test_robots.py
uv run python -m physlearn.docs_check doc/robot/07-mujoco.md --mujoco
```

1 つ目は、6 種類が読み込めること、質量が寸法の表の合計と合うこと、関節と脚の数、倒れずに前へ進むことを確かめる。2 つ目は、この章に貼った出力を走らせ直して比べる。

## 演習

1. `cad/dimensions.csv` の「発展編 上半身の胴」の質量を 2 倍にすると、4 足のトルクの最大はどうなるか。予想してから走らせ、値を元に戻せ。
   <details><summary>答えの考え方</summary>

   上半身は胴の前に載るので、前の脚の荷重が増える。重心も前へ寄る。静的なトルクはおよそ荷重に比例する。全体の質量は 1.98 → 2.33 kg（約 1.18 倍）だが、前の脚はそれより増える。実測の値は自分で確かめる。

   </details>

2. 6 足の 1 周期を 1 秒から 0.5 秒にすると、速さは 2 倍になるか。`physlearn.robots` の `PERIOD` を変えて確かめよ。
   <details><summary>答えの考え方</summary>

   滑らず、サーボが指令に追いつけば 2 倍になる。速くするほど、サーボの遅れと足の滑りで 2 倍から外れる。実物のサーボには最高速度の限界もあるが、この MJCF には入っていない。

   </details>

3. 履帯の車輪を 5 個から 9 個にすると、直進の速さは変わるか。旋回はどうか。
   <details><summary>答え</summary>

   直進は変わらない。旋回は 6 節の深掘りのとおり、0.60 → 0.65 rad/s と少し変わる。

   </details>

## 確かめていないこと

- 実機は作っていない。どの結果も実物と比べていない。
- `--view` の窓の表示は確かめていない【未確認】。
- サーボの速度の限界、遅れ、バックラッシュ、温度、電池の電圧降下は入っていない。
- 脚・腕・胴の衝突は切ってある。部品が当たらないかは、この sim では分からない。
- 関節の範囲（`robots.py` の `JOINT_RANGE`）は仮の値で、部品の形から確かめていない。今の歩き方は端に当たらず、範囲の有無で結果は変わらない。
- 腕と腰は 0 の姿勢で止めたまま。腕を動かしたときの安定は見ていない。
- 凹凸のある床、坂、旋回する歩き方は試していない（旋回は履帯だけ）。
