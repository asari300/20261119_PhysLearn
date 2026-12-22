# 02. ボディを設計する（SolidCraft）

## この章でわかること

- 要件から部品の形を決める順番。
- 寸法をパラメーターにして、1 つの設計を 4 足・6 足・8 足に使い回す方法。
- スケッチ、押し出し、穴、角の丸めの順で部品を作る方法。
- 作った部品の質量と慣性を MuJoCo に渡す方法。

基礎は [基礎編 16 章](../textbook/16-enclosure.md) と [SolidCraft の手引き](../cad-mcp.md) にある。
この章の部品は実物を作っていない。**寸法は仮の値**である。メーカーの図面の値を使ったのは、サーボの付属ホーンの寸法（もも・すねのねじ穴の円、側板の穴の径）だけである（4・5 節）。

**このままでは組み立てられない。** 次の 4 つは未設計である。

- 膝（4 節の「膝はまだ組めない」）
- 胴へのサーボの固定（5 節）
- 履帯のスプロケットと、軸を両側で支える部品（5 節）
- 無限軌道の車台の箱

## 1. 要件から形へ

形を描く前に、部品が何をするかを書き出す。要件 1 つにつき、形の特徴が 1 つ決まる。

| 要件 | 形 |
| --- | --- |
| 脚のサーボを左右に留める | 胴の天板に、脚 1 本につき 4 穴を左右に並べる |
| 脚の本数を変えられる | 胴の長さと穴の組の数をパラメーターにする |
| 上半身を載せる | 胴の天板と上半身の底に、同じ間隔の 4 穴を開ける |
| 電池と回路を中に入れる | 胴を中空にする |
| 関節の間をつなぐ | サーボのホーンを留める穴がある板にする |

質量の予算は [01 章](01-requirements.md) で決める。

## 2. 出発点は平たい板

基礎編の取り付け板 [cad/plate_mount.json](../../cad/plate_mount.json) が一番小さい例である。
長方形と円を 1 枚のスケッチに描き、押し出すだけで、穴の開いた板になる。
平たいロボット（`flat`）はこの板を使う。この章では、そこに「角の丸め」「中空」「繰り返し」を足していく。

## 3. パラメーターの決め方

- 変えるかもしれない数は、パラメーターにする（長さ、幅、厚さ、穴の径、脚の本数）。
- 他の値から計算できる数は、式にする。穴の位置は「長さの半分 − 端からの距離」と書く。
- 根拠のない値は、名前を `TBD_` で始める。サーボやモーターが決まったら、そこだけを直す。
- 2 つの部品で合わせる値は、同じ名前にする（`TBD_upper_p` は胴と上半身の両方にある）。

脚型の胴で脚の本数を変えるパラメーターは、次の 2 つだけである。

| ロボット | `torso_l`（胴の長さ） | `n_side`（片側の脚の数） |
| --- | ---: | ---: |
| 4 足 | 240 | 2 |
| 6 足 | 300 | 3 |
| 8 足 | 340 | 4 |

## 4. 作る順番: ももの板

[cad/robot/thigh.json](../../cad/robot/thigh.json) は、次の順でコマンドを並べている。

1. `parameters.add` で寸法を置く。
2. `sketch.create` と `sketch.rectangle.center` で外形を描く。
3. `sketch.circle.center` で両端の穴を 5 個ずつ描く。長方形の内側の円は、押し出すと穴になる。
4. `solid.extrude` で厚さの分だけ押し出す。
5. `solid.fillet` で 4 つの角を丸める（半径 3）。
6. `material.assign` で材料を PLA にする。

![ももの板の三面図](fig/02-thigh.svg)

脚の寸法の「もも 60」は、関節の軸の間隔である（[07 章](07-mujoco.md) のモデルと同じ）。
板の長さは、軸の中心から端までの 11 mm を両側に足して 82 にする（`thigh_l = thigh_joint + 2*thigh_end`）。

すね（`shin.json`）は、膝の側だけに同じ 5 穴がある。膝の軸から足先の丸の中心までが 90 である。板の先端は、そこからさらに 11 出る。

### ホーンに合わせた穴

脚のサーボは STS3215-C018 を勧めている（[03 章](03-circuit-parts.md)）。付属のホーンは、軸にはめる金属の円盤である。
C018 の資料（[仕様書](https://akizukidenshi.com/goodsaffix/STS3215-C018.pdf) 2023-07-20 版の 6〜7 ページ）と C001 の資料（[仕様書](https://akizukidenshi.com/goodsaffix/STS3215-C001%20SEPC.pdf) 2020-04-10 版の 6〜7 ページ）を比べた。本体の外形の寸法と、出力側・反対側の 2 枚のホーンの寸法は、同じだった（確認日 2026-12-23）。

| 板の特徴 | 値 | 出どころ |
| --- | --- | --- |
| ホーンを留めるねじの穴 | φ3.4 を 4 個。直径 14 の円の上 | 円の径と M3 は図面。穴径は仮 |
| 中央の穴 | φ6.5 | ホーンを軸に留める M3 のねじの頭を逃がす。仮 |
| 軸の中心から板の端まで | 11 | ホーンの半径 9.975 より大きくする。仮 |
| 幅 | 22 | ホーンの外径 19.95 より大きくする。仮 |

どの穴のまわりにも、肉が 2 mm 以上残る。穴の位置の寸法は、`horn_pcd`・`TBD_screw_d`・`TBD_center_d` の 3 つを変えて直す。

板は、出力側と反対側の 2 枚で挟むことを勧める。理由と質量の見積もりは [06 章](06-structure.md) 9 節にある。2 枚で挟む組み立ては、まだ設計していない。

### 2 枚で挟むと脚が重くなる

2 枚で挟むと、脚 1 本の板は 39.2 g になり、骨組みの仮の 40 g をほぼ使い切る。共通の仮の値（脚 1 本 220 g）は変えていない。
骨組みが 60 g になった場合（脚 1 本 240 g）を、並べて計算した。

| 脚の数 | 脚 1 本 [g] | 全体 [kg] | 一番重い脚 [N] | 股の静的トルク [N·m] | 歩行中のストール [N·m] | 余裕（目標 2.5 倍） |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 220 | 1.98 | 9.71 | 0.583 | 2.158 | 3.70 |
| 4 | 240 | 2.06 | 10.10 | 0.606 | 2.152 | 3.55 |
| 6 | 220 | 2.42 | 11.87 | 0.712 | 2.073 | 2.91 |
| 6 | 240 | 2.54 | 12.46 | 0.748 | 2.063 | 2.76 |
| 8 | 220 | 2.86 | 10.26 | 0.616 | 1.987 | 3.23 |
| 8 | 240 | 3.02 | 10.73 | 0.644 | 1.974 | 3.07 |

240 g でも、**余裕が 2.5 倍を割る脚は無い**。一番小さいのは 6 足の 2.76 倍である。静的トルクは、どれも C018 の定格 0.98 N·m より小さい。
240 g にするなら、[09 章](09-build.md) の温度の試験の重りも重くする（4 足 1.03 kg、6 足 1.27 kg、8 足 1.09 kg）。

式の出どころは [budget.py](../../src/physlearn/budget.py) で、仮定は [01 章](01-requirements.md) にある。

- 静的トルク = 一番重い脚が受ける力 × もも 0.06 m（`heaviest_load` と `leg_torque`）。
- 歩行中のストール = C018 の 12 V のストール 2.94 N·m × (9.9 V − 平均の電流 × 0.325 Ω) ÷ 12 V（`average_current` と `stall_at`）。
- 余裕 = 歩行中のストール ÷ 静的トルク。

<details><summary>▶ 深掘り: 表を作り直すコード</summary>

リポジトリの根で走らせる。表の数字は 2026-12-23 にこのコードで出した。

```bash
uv run python - <<'EOF'
from physlearn import budget as b
from physlearn.robots import LEGS, table

for rid, n in LEGS.items():
    for g in (220, 240):
        t = table()
        t["脚", "mass"] = g / 1000  # 表の値は変えず、ここだけで置き換える
        tau = b.leg_torque(rid, t)
        stall = b.stall_at(b.C018, b.LIFE_3S[0] - b.average_current(rid, t) * b.R_SUPPLY)
        print(n, g, f"{b.mass(rid, t):.2f} {b.heaviest_load(rid, t):.2f} {tau:.3f} {stall:.3f} {stall / tau:.2f}")
EOF
```

</details>

### 膝はまだ組めない

**今の CAD のままでは、膝を組み立てられない。** 1 個のサーボは、本体を一方の板に固定し、ホーンをもう一方の板に留める。今のももとすねは、膝の端がどちらもホーン用の穴である。
本体のねじ穴（図面の 8-PA2.0）の位置は、図面に寸法が無い。推測の位置に穴は作らない。次の順で進める。

**手順 1. 測る。** [09 章](09-build.md) の「脚 1 本分の C018 を 3 個だけ先に買う」段で、届いたサーボをノギスで測る。

![STS3215 で測る箇所](fig/02-servo-measure.svg)

図の穴の位置は、図面を縮尺で読んだ仮の値である。

| 記号 | 測る所 | 仮の値 [mm] | 表に書く item |
| --- | --- | ---: | --- |
| A | 出力軸の面: 軸の中心から、近いねじ穴 | 8.4 | `case_screw_near` |
| B | 出力軸の面: 軸の中心から、遠いねじ穴 | 29 | `case_screw_far` |
| C | 出力軸の面: 左右の穴の間隔 | 17.5 | `case_screw_span` |
| D | 反対の軸の面: 軸の中心から、近いねじ穴 | 8.1 | `back_screw_near` |
| E | 反対の軸の面: 軸の中心から、遠いねじ穴 | 32.8 | `back_screw_far` |
| F | 反対の軸の面: 左右の穴の間隔 | 不明 | `back_screw_span` |
| G | 本体の出力側の面から、付けたホーンの外の面まで | 不明 | `horn_face_out` |
| H | 本体の反対側の面から、付けたホーンの外の面まで | 不明 | `horn_face_back` |

図に無いが、次も確かめる。

- ねじ穴の内径と深さ。どの長さの PA2.0 の自攻ねじが使えるか。
- ホーンが 2 枚とも箱に入っているか。ホーンを板に留める M3 のねじの長さは足りるか。
- コネクターの位置と、線が出る向き。
- **履帯の側板は、本体をねじ 2 本だけで留める。** 側板の駆動は C001 なので、C001 を買ったら A〜C を測る。側板に仮止めしてホーンを手で回し、本体が動かないかを見る。動くなら、本体を押さえる帯を足す（未設計）。

穴の中心は直接測れない。2 つの穴の内側の端どうしと、外側の端どうしを測って、平均する。軸の中心は、軸の外側の端まで測って、半径（出力軸 2.95、反対の軸 3）を足す。

**手順 2. 表に入れる。** [cad/dimensions.csv](../../cad/dimensions.csv) の `measured` 欄に入れる。
C018 の行はまだ無いので、部品名を「発展編 STS3215-C018」、item を上の表の名前にして行を足し、`value` と `measured` の両方に測った値を書く。`unit` は `mm`、`source` は `assumed` にする。
C001 を測った値は、今ある「発展編 STS3215-C001」の行の `measured` 欄に入れる。

**手順 3. 膝の端を作り替える。** [cad/robot/thigh.json](../../cad/robot/thigh.json) の膝の端の 5 穴を、本体を留める穴に置き換える。
本体は、軸から長い方の端まで約 35 mm ある。ももの側へ向けると、サーボの質量が股に近くなるので、ももに持たせるのがよい（筆者の判断。解いていない）。
2 枚で挟むときの板の間隔は、G + 29 + H になる。

**手順 4. 回し直す。** `cad/expected.csv` の手計算の値を直し、`cad/robot/thigh.step` を書き出し直して、`bash cad/check.sh` を通す。
[06 章](06-structure.md) の構造解析も回し直す。`cad/fea/thigh_fea.py` は両端に φ3.4 の穴が 4 個ずつある前提なので、膝の端の固定と荷重の付け方も直す。

走らせるコマンドと、STEP の書き出しは次のとおり。出来た [cad/robot/thigh.step](../../cad/robot/thigh.step) は [06 章](06-structure.md) の構造解析で使う。原点は板の下面の中心で、長さが x、幅が y、厚さが z である。

```bash
solidcraft-cli run cad/robot/thigh.json --param-check strict --out cad/robot/thigh.step
```

## 5. 6 種類に広げる

| ロボット | 使うレシピ（`cad/robot/`） |
| --- | --- |
| `flat` | [cad/plate_mount.json](../../cad/plate_mount.json) |
| `tail` | plate_mount と `tail_mount.json` |
| `cheironoid`（4 足） | `leg_torso.json`、`thigh.json`、`shin.json`、`upper_torso.json` |
| `myrminoid`（6 足） | 同上に `legs6.json` を重ねる |
| `arachnoid`（8 足） | 同上に `legs8.json` を重ねる |
| `erichthonoid`（無限軌道） | `track_side.json`、`upper_torso.json`（車台の箱は未設計） |

`tail_mount.json` の 2 穴は、`plate_mount.json` の穴の位置とまだ合わせていない。
この取付部は水平の板に付ける形である。[11 章](11-tail.md)の縦の胴に合うかは確かめていない。

全部を走らせて、外形・体積・質量を表にする。

```bash
OUT=$(mktemp -d)
for p in thigh shin leg_torso upper_torso tail_mount track_side; do
  solidcraft-cli run cad/robot/$p.json --param-check strict --quiet --save $OUT/$p.sc --json-out $OUT/$p.json
done
for n in 6 8; do
  solidcraft-cli run cad/robot/legs$n.json --in $OUT/leg_torso.sc --param-check strict --quiet --save $OUT/legs$n.sc --json-out $OUT/legs$n.json
done
OUT=$OUT python3 - <<'EOF'
import json, os
for n in "thigh shin leg_torso legs6 legs8 upper_torso tail_mount track_side".split():
    b = json.load(open(f"{os.environ['OUT']}/{n}.json"))["bodies"][0]
    size = " x ".join(f"{hi - lo:g}" for lo, hi in zip(b["bbox"]["min"], b["bbox"]["max"]))
    print(f"{n:12s} {size:16s} {b['volume_mm3']:10.1f} mm3 {b['mass_g']:7.2f} g")
EOF
```

```
thigh        82 x 22 x 4          6629.1 mm3    8.22 g
shin         112 x 22 x 4         9162.5 mm3   11.36 g
leg_torso    240 x 140 x 40     146735.0 mm3  181.95 g
legs6        300 x 140 x 40     177549.4 mm3  220.16 g
legs8        340 x 140 x 40     198034.3 mm3  245.56 g
upper_torso  80 x 100 x 140     130600.5 mm3  161.94 g
tail_mount   30 x 30 x 34         7014.3 mm3    8.70 g
track_side   230 x 40 x 4        33587.0 mm3   41.65 g
```

4 足の胴の殻は約 182 g である。胴の予算 500 g は電池と回路を含むので、それらに使えるのは約 318 g になる。

### 脚型の胴（4・6・8 足で共通）

![脚型の胴の寸法図](fig/02-leg-torso.svg)

`leg_torso.json` の順番は「押し出す → 縦の角を丸める → 下の面を開けて中空にする（`solid.shell`）→ 天板に穴」である。
脚 1 本分の 4 穴を 1 回だけ作り、`solid.pattern.rectangular` で前後に `n_side` 個、左右に 2 個へ増やす。
間隔は式 `(torso_l - 2*hip_end)/(n_side - 1)` なので、長さと本数を変えると自動で並び直る。
6 足と 8 足は、`parameters.change` を 1 行だけ書いた `legs6.json`・`legs8.json` を重ねて作る。

### すね・しっぽの取付部・履帯の側板

![すね・しっぽの取付部・履帯の側板](fig/02-shin-tail-track.svg)

- すねと側板の外形は、両端が丸い長穴の形（スロット）から作る。
- しっぽの取付部は、直方体 2 つを足して L 字にし、円柱で穴を引く。スケッチは使わない。
- 側板の転輪の穴は、直方体 1 つと円柱 2 つで長穴を 1 つ作り、`roller_n` 個に増やす。

**端の脚の穴と、関節の軸は別の位置である。** `leg_torso.json` は端の脚の穴の中心を胴の端から 25 mm、側面の内側 14 mm に置く。
[07 章](07-mujoco.md) のモデルは、付け根の関節の軸を端から 20 mm、胴の側面の上に置く。上半身の前端も、CAD は胴の前端の 5 mm 内側、モデルは面をそろえている。
天板の 4 穴（間隔 20 × 10）は、付け根の台座を留めるための物である。**サーボの本体を留める穴ではない。** 本体は 45.23 × 24.73 あり、この間隔には合わない。
付け根のサーボの本体の固定は、**未設計**である。軸の位置はその設計で決まるので、そのとき CAD とモデルの両方をそろえる。

### 上半身の胴

![上半身の胴の寸法図](fig/02-upper-torso.svg)

箱の角を丸め、上の面を開けて中空にする。肩の穴は、左右の壁を貫く 1 本の円柱を引いて開ける。
腕と頭は [12 章](12-upper-body.md) で扱う。

### 履帯の側板: サーボの取り付けと張りの調整

履帯は STS3215-C001 で回す（[03 章](03-circuit-parts.md) 7 節）。側板の片方の端（駆動の端）にサーボの本体をねじで留め、外側に出る軸にスプロケットを付ける。
寸法は Feetech の図面から [cad/dimensions.csv](../../cad/dimensions.csv) の「発展編 STS3215-C001」の行に写した（[仕様書](https://akizukidenshi.com/goodsaffix/STS3215-C001%20SEPC.pdf) 2020-04-10 版の 6〜7 ページ、確認日 2026-12-23）。

| 側板の特徴 | 値 | 出どころ |
| --- | --- | --- |
| ホーンを通す穴 | φ20.55（ホーン φ19.95 + 0.6） | ホーンの径は図面。すきまは仮 |
| 本体を留める 2 穴（φ2.4） | 軸から 29、間隔 17.5 | **図面に寸法が無い。縮尺で読んだ仮の値** |
| 転輪の軸の長穴 | 幅 3.4、上下に 6 | 仮。下げると履帯が張る |

- スプロケットは、ホーンの M3 のねじ穴 4 個（直径 14 の円の上）に留める。スプロケットは設計していない。
- 反対側の軸（φ6、4.1 出る）は車体の内側を向く。両側で支える部品は設計していない。
- 本体には、軸から約 8.4 の所にもねじ穴が 2 つある。その穴は使わない。ホーンの穴との間の肉が約 0.65 mm しか残らず、印刷すると割れるからである。2 本で本体が動かないかは、実物で確かめる。
- 秋月は 2025 年末から形が少し変わったと知らせている（[03 章](03-circuit-parts.md)）。図面はそれより前の版なので、実物を測る。

<details><summary>▶ 深掘り: パラメーターを変えても壊れない書き方</summary>

**値はレシピを書き換えず、`parameters.change` で変える。**
角の丸めや中空化は、対象の辺や面を「座標の数」で指定する。この数は式にできない。
レシピの `thigh_joint` を 60 から 72 に直接書き換えて走らせると、丸める辺が見つからずに止まる。

```
error: step 22 (solid.fillet): invalid parameters for `solid.fillet`: [41, 11, 2] is where 2 edges meet: give a point along one edge, such as its midpoint
```

作った後に変えると、指定した辺は形に追いかけて動く。

```bash
echo '{"commands":[{"command":"parameters.change","params":{"changes":{"thigh_joint":"72"}}}]}' > change.json
solidcraft-cli run cad/robot/thigh.json --quiet --save thigh.sc
solidcraft-cli run change.json --in thigh.sc --out thigh72.step
```

手元では、長さが 94、体積が 7685.1 mm3 になった。軸の穴の中心は x = ±72/2 = ±36 に動く式である。

**スロットの端の点には式を書けない。**
`sketch.slot.center_to_center` の `p0`・`p1` は数だけを受ける（`describe_command` の説明に "An expression, a point's id or a snap is not taken." とある）。
`shin.json` は数で描いてから、`sketch.dimension` で端の位置に `shin_l` を結び付けている。
中心線が水平であることも、`sketch.constraint.horizontal_vertical` で固定する。

**変えた後は、体積だけで判断しない。** 左右対称の部品は、穴がずれても体積と重心が変わらないことがある。
寸法図と穴の位置を見比べる。

関連: [SolidCraft の手引き](../cad-mcp.md)

</details>

<details><summary>▶ 深掘り: GUI や MCP で同じ部品を作る</summary>

コマンド名（`solid.extrude` など）は、GUI の操作や MCP の `execute` と同じものを指す。
この章の部品は CLI だけで作った。GUI と MCP でこのレシピを開くことは【未実行】。
MCP の `open` はコマンド列の JSON を開けない。`solidcraft-cli run cad/robot/thigh.json --save thigh.design.json` で設計 JSON にしてから開く。
MCP が開けるフォルダーは登録時に許可した所だけである。詳しくは [SolidCraft の手引き](../cad-mcp.md)。

画像の書き出し（`solidcraft-cli snapshot`）は、GPU の無いこの PC では 45 秒待っても返らなかった。この章の図は、寸法を SVG に書き起こした物である。

</details>

## 6. 取付穴と逃げ

- **通し穴はネジより大きくする。** M3 のネジには直径 3.4 の穴を置いた（仮）。
- **ネジの頭と工具が入る場所を残す。** 脚の穴は側面の内側から 14 mm に置いた。実物で確かめていない。
- **配線の逃げ**は、まだ描いていない。サーボが決まったら、コネクターが通る穴を足す。
- **サーボの穴は実物で確かめていない。** ももとすねの穴は図面のホーンに合わせた。印刷の前に、実物のホーンを当てる。

## 7. 3D プリントの向きと公差

Prusa の設計の手引きは、次の 3 つを述べている（[Modeling with 3D printing in mind](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135)、確認日 2026-12-23）。

- FFF の印刷物は、向きによって強さが違う。力を受ける部品は、強さを考えて向きを決める。
- Prusa の機械の精度は「少なくとも 0.2 mm」である。
- 動く部品のすきまは、最初は 0.3 mm 以上にするとよい。

これをこの章の部品に当てはめると次のようになる（筆者の判断。印刷はしていない）。

| 部品 | 置き方 | 理由 |
| --- | --- | --- |
| もも・すね・側板 | 平らに寝かせる | 長さの方向が層の中に入る |
| 脚型の胴 | 天板を下にする | 支えなしで壁が立つ |
| 上半身の胴 | 底を下にする | 同上。横向きの肩の穴は形が崩れやすいので、後でドリルを通す |
| しっぽの取付部 | 側面を下にする | L 字の角が層の境目で割れにくい |

大きさにも上限がある。例えば Original Prusa MK4S の造形範囲は 250 × 210 × 220 mm である（[製品ページ](https://www.prusa3d.com/product/original-prusa-mk4s-3d-printer-5/)、確認日 2026-12-23）。
4 足の胴（240 mm）は入る。6 足（300 mm）と 8 足（340 mm）は入らないので、分割するか、大きい機械や板の加工を使う。分割の設計はしていない。

<details><summary>▶ 深掘り: 公差は試し刷りで決める</summary>

穴は、設計した径より小さく仕上がることがある。どれだけ小さくなるかは、機械・材料・設定で変わる【未確認】。
本番の前に、3.2・3.4・3.6 の穴を並べた小さい板を刷り、M3 のネジが通る径を選ぶ。
選んだ値を `TBD_screw_d` に入れて作り直す。

</details>

## 8. 質量特性を MuJoCo に渡す

手順は 3 つである。

1. `assembly.mass_properties` を走らせて JSON にする。
2. [src/physlearn/solidcraft_props.py](../../src/physlearn/solidcraft_props.py) で読み、単位を kg・m にする。
3. MJCF の `<inertial>` に書く。

```bash
OUT=$(mktemp -d)
solidcraft-cli run cad/robot/thigh.json --quiet --save $OUT/thigh.sc
solidcraft-cli run cad/plate_mass.json --in $OUT/thigh.sc --results --json-out $OUT/thigh.mass.json
uv run python -m physlearn.solidcraft_props $OUT/thigh.mass.json
```

```
質量 0.00822008 kg（8.2201 g）
重心 [m] -1.8045e-18 +6.9561e-19 +2.0000e-03
慣性 [kg m^2] +3.5765e-07 +7.0459e-23 +5.5898e-23
慣性 [kg m^2] +7.0459e-23 +4.3325e-06 -2.8536e-24
慣性 [kg m^2] +5.5898e-23 -2.8536e-24 +4.6683e-06
Izz 4.6683e-06 kg m^2、回転半径 23.83 mm
```

MJCF の `fullinertia` は、Ixx Iyy Izz Ixy Ixz Iyz の順で書く（[MuJoCo XML Reference](https://mujoco.readthedocs.io/en/stable/XMLreference.html#body-inertial-fullinertia)、確認日 2026-12-23）。

```python
import sys
import mujoco
from physlearn.solidcraft_props import load

p = load(sys.argv[1])  # kg, m, kg m^2
I = p.inertia
full = (I[0][0], I[1][1], I[2][2], I[0][1], I[0][2], I[1][2])  # MuJoCo の fullinertia の順
inertial = f'<inertial pos="{" ".join(f"{v:.6g}" for v in p.com)}" mass="{p.mass:.6g}" fullinertia="{" ".join(f"{v:.6g}" for v in full)}"/>'
print(inertial)
m = mujoco.MjModel.from_xml_string(f'<mujoco><worldbody><body name="thigh"><freejoint/>{inertial}</body></worldbody></mujoco>')
print(f"MuJoCo が読んだ質量 {m.body_mass[1]:.6g} kg、主慣性 {m.body_inertia[1]}")
```

この内容を `to_mjcf.py` に保存し、`uv run python to_mjcf.py $OUT/thigh.mass.json` で走らせた出力。

```
<inertial pos="-1.80449e-18 6.95612e-19 0.002" mass="0.00822008" fullinertia="3.57648e-07 4.33254e-06 4.66827e-06 7.04594e-23 5.58978e-23 -2.85361e-24"/>
MuJoCo が読んだ質量 0.00822008 kg、主慣性 [4.66827e-06 4.33254e-06 3.57648e-07]
```

注意が 2 つある。

- これは**板だけ**の値である。脚にはサーボの質量が加わる。足し合わせは [07 章](07-mujoco.md) で扱う。
- 重心は部品の設計の原点から測った値である。MJCF の body の原点と違うなら、ずれを足す。

## 9. STEP・STL・MJCF・USD の使い分け

| 形式 | 中身 | 使い先 |
| --- | --- | --- |
| STEP | 正確な面の形 | 構造解析（[06 章](06-structure.md)）、他の CAD |
| STL | 三角形の集まり。単位を持たない（[STL](https://en.wikipedia.org/wiki/STL_(file_format))） | 3D プリント、MuJoCo の見た目と衝突の形 |
| MJCF | 物体・関節・質量の記述 | MuJoCo（[07 章](07-mujoco.md)） |
| USD | シーン全体の記述 | Isaac Sim・Omniverse（[08 章](08-isaac-omniverse.md)） |

SolidCraft は STEP と STL を書き出せる。MJCF と USD は直接は書き出さない。

- 出力ファイルの拡張子で形式が決まる。`--out thigh.stl` で STL になる。
- この章の STL は mm の数値である。MuJoCo は m で使うので、`<mesh scale="0.001 0.001 0.001">` を付ける（[scale 属性](https://mujoco.readthedocs.io/en/stable/XMLreference.html#asset-mesh-scale)、確認日 2026-12-23）。
- USD は `metersPerUnit` が書かれていないと cm とみなす（[OpenUSD](https://openusd.org/release/api/group___usd_geom_linear_units__group.html)、確認日 2026-12-23）。変換のときに単位を確かめる。

```bash
solidcraft-cli run cad/robot/thigh.json --quiet --out thigh.stl
```

STL は約 790 KB になった。リポジトリには、ももの STEP だけを置く。他は上のコマンドで作る。

## 確かめ方

手で計算した値と CAD の値を比べる。ももの板の体積は次の式になる。

```
体積 = 長さ×幅×厚さ − 角の丸めで減る分 − 中央の穴 2 つ − ねじ穴 8 つ
     = 82×22×4 − 4×(1 − π/4)×3²×4 − 2×π×3.25²×4 − 8×π×1.7²×4
     = 7216 − 30.90 − 265.46 − 290.53 = 6629.1 mm3
```

8 個の形（5 節の表）を手で計算して比べた。体積と質量は一致した。z 軸まわりの慣性（Izz）の差は 0.04 % 以内だった。

## 演習

1. ももの関節の間隔を 72 にしたい。板の長さはいくつになるか。そのときの体積はいくつか。

<details><summary>答え</summary>

`thigh_l = thigh_joint + 2×11` なので、94。
体積は 94×22×4 − 30.90 − 265.46 − 290.53 = 7685.1 mm3。
深掘りの `change.json` で変えると、同じ値になる。

</details>

2. 片側 5 本（10 足）の胴を作るには、何を変えるか。

<details><summary>答え</summary>

`parameters.change` で `n_side` を 5 にする。穴が重ならないように `torso_l` も長くする。
脚の間隔は `(torso_l − 50)/(n_side − 1)` になる。10 足は走らせていない。

</details>

3. 4 足の胴の壁を 2.4 から 1.6 にすると、質量はおよそ何 g 減るか。

<details><summary>答え</summary>

質量の大部分は天板と壁なので、ほぼ厚さに比例する。182 g の約 3 分の 1、約 60 g 減る。
正確な値は `wall` を変えて走らせて確かめる。薄くした胴がたわまないかは [06 章](06-structure.md) で調べる。

</details>

## 確かめていないこと

- 印刷も組み立てもしていない。公差と層の向きの判断は、実物で確かめていない。
- **膝が組めない。** 続きの手順は 4 節にある。2 枚で挟む組み立ても未設計である。
- サーボの本体を留める穴は、図面に寸法が無い。脚の付け根と膝の本体の固定は未設計である。側板の 2 穴は縮尺で読んだ仮の値である。
- 胴・上半身・しっぽの取付部の穴は仮の値で、サーボの図面と合わせていない。
- ホーンが購入する品に 2 枚とも入っているかは確かめていない。
- 部品どうしの干渉、脚が胴に当たらないかは調べていない。
- 胴の下のふた、配線の穴、無限軌道の車台、頭と腕は設計していない。
- GUI とブラウザー版で、このレシピを操作していない。
