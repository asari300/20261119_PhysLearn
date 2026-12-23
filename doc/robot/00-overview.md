# 00. 全体の地図

## この章でわかること

- ロボットを設計から実装まで進める順番。
- それぞれの道具が、どの問いに答えるか。
- 6 種類のロボットの名前の由来。
- 自分の目的に合った読む順。

**どのロボットも実機では作っていない。** この章の流れは、紙と計算の上で通したものである。

## 1. 設計の流れ

![要件、形、回路と部品、ブレッドボード、シミュレーション、組み立て、測って直す、の順の図](fig/00-flow.svg)

1. **要件**を数字で決める。何度の坂を登るか、何分動くか（[01 章](01-requirements.md)）。
2. **形**を作る（[02 章](02-body-solidcraft.md)）。
3. **回路と部品**を選ぶ（[03 章](03-circuit-parts.md)）。
4. **ブレッドボード**で部品を 1 つずつ試す（[04 章](04-breadboard.md)）。
5. 組み立てる前に、**計算で確かめる**（05〜08 章）。
6. **組み立てる**（[09 章](09-build.md)）。
7. 実物を**測って**、sim の値を直す。

順番は一方通行ではない。後の段で足りないと分かれば、前の段へ戻る。
たとえば、選んだサーボが重ければ、01 章の質量の見積もりからやり直す。

<details><summary>▶ 深掘り: なぜ組み立てる前に計算するのか</summary>

部品を買って壊してからでは、直すのに金と時間が掛かる。計算なら、値を 1 つ変えてすぐ走らせ直せる。
ただし、計算は入れた値より正しくならない。この教材の寸法と質量は仮の値である。
実物を測って値を入れ直すまで、結果は「設計の見当」にすぎない。

関連: [基礎編 1 章（Sim2Real と Real2Sim）](../textbook/01-s2r-r2s.md)

</details>

## 2. 道具が答える問い

| 問い | 道具 | 渡すもの | 返るもの | 章 |
| --- | --- | --- | --- | --- |
| モーターと電池は足りるか（粗く） | [budget.py](../../src/physlearn/budget.py) | 寸法と質量の表、部品の仕様 | 必要トルク、電流、電圧の下がり、持ち時間 | [01](01-requirements.md) |
| 部品の形と質量はいくつか | SolidCraft | 寸法のパラメーター | 図、STEP、質量と慣性 | [02](02-body-solidcraft.md) |
| 回路は安全に動くか | 部品のデータシート | 電圧、電流 | 部品表、配線、確認表 | [03](03-circuit-parts.md) |
| この部品 1 個は本当に動くか | ブレッドボード、テスター、[配線の道具](../../site/public/breadboard/index.html) | 部品と配線図 | つながりの検査、実物の値 | [04](04-breadboard.md) |
| 電圧はどこまで下がるか。しっぽを振ると車体はどう傾くか | Modelica | 電池、配線、モーターの値 | 時間ごとの電圧、電流、角度 | [05](05-modelica.md) |
| 板は折れないか、どれだけたわむか | 構造解析（gmsh と CalculiX） | STEP、材料、荷重 | 応力、たわみ、固有振動数 | [06](06-structure.md) |
| 体全体は倒れないか、進むか | MuJoCo | MJCF（寸法、質量、関節） | 移動距離、傾き、トルク | [07](07-mujoco.md) |
| 同じモデルを USD にして Isaac Sim で扱えるか | mujoco-usd-converter、Newton、Isaac Sim | MJCF | USD。**Isaac Sim の手順は未実行** | [08](08-isaac-omniverse.md) |

道具の間で渡すのは、主に**数字の表**である。
寸法と質量は [cad/dimensions.csv](../../cad/dimensions.csv) に置く。budget.py、MuJoCo のモデル、Modelica のしっぽの寸法は、ここから読む。
SolidCraft のレシピ、Modelica のほかの値、構造解析の値は、それぞれのファイルに書いてある。表を直しても自動では変わらない。

## 3. 6 種類と名前の由来

| id | 名前 | 由来 |
| --- | --- | --- |
| `flat` | 平たいロボット | 形のまま |
| `tail` | しっぽ付き | 形のまま |
| `cheironoid` | ケイローノイド（4 足） | ギリシャ神話の[ケイローン](https://en.wikipedia.org/wiki/Chiron)。[ケンタウロス](https://en.wikipedia.org/wiki/Centaur)（人の上半身と馬の脚）の 1 人 |
| `myrminoid` | ミュルミノイド（6 足） | ギリシャ神話の[ミュルミドーン](https://en.wikipedia.org/wiki/Myrmidons)（蟻から人になった、という話のある一族）と、ギリシャ語の [μύρμηξ（myrmex、蟻）](https://en.wiktionary.org/wiki/%CE%BC%CF%8D%CF%81%CE%BC%CE%B7%CE%BE)。蟻の脚は 6 本 |
| `arachnoid` | アラクノイド（8 足） | ギリシャ語の arachne（蜘蛛）。神話の[アラクネー](https://en.wikipedia.org/wiki/Arachne)は蜘蛛に変えられる |
| `erichthonoid` | エリクトノイド（無限軌道） | ギリシャ神話のエリクトニオス |

語尾の「-oid」は「〜のような形の物」を表す。

**「エリクトノイド」は、この教材で付けた名前**である。一般の用語ではない。
エリクトニオスは、アテナイの伝説の王とされる（[アポロドーロス 3.14.6](https://www.theoi.com/Text/Apollodorus3.html)の英訳、確認日 2026-12-23）。由来にした話は 2 つある。

- 脚が蛇だった、と伝える話がある。蛇のように地面を進む下半身に、履帯を重ねた。
- 四頭立ての戦車を最初に作った、とされる。

出典は、ヒュギーヌス『天文詩』2.13 の[英訳（ToposText）](https://topostext.org/work/207)と、ウェルギリウス『農耕詩』3 巻 113 行の[原文](https://www.thelatinlibrary.com/vergil/geo3.shtml)（確認日 2026-12-23）。
同じ『天文詩』には、蛇の姿そのもので生まれた、という話も載っている。神話は伝える人によって違う。

## 4. 読む順

### まず動かしたい

1. `uv sync --extra mujoco`
2. [07 章](07-mujoco.md)で 6 種類を走らせる。
3. [10 章](10-flat.md)で基準の 1 台を見直す。
4. 気に入った 1 台の章（11〜16）へ進む。

### 設計を学びたい

[01](01-requirements.md) → [02](02-body-solidcraft.md) → [03](03-circuit-parts.md) → [04](04-breadboard.md) → [05](05-modelica.md) → [06](06-structure.md) → [07](07-mujoco.md) → [08](08-isaac-omniverse.md) → [09](09-build.md) の順に読む。
その後、[10 章](10-flat.md)と、作りたい 1 台の章を読む。

### 気になる所だけ

| 知りたいこと | 読む所 |
| --- | --- |
| サーボはどれを買えばよいか | [03 章](03-circuit-parts.md)の 5 節 |
| 配線を間違えずに試したい | [04 章](04-breadboard.md) |
| しっぽはバランスに効くのか | [11 章](11-tail.md) |
| 脚の数で何が変わるか | [13](13-cheironoid.md)・[14](14-myrminoid.md)・[15](15-arachnoid.md) 章 |
| 上半身を載せると何が難しくなるか | [12 章](12-upper-body.md) |
| 履帯はなぜ曲がりにくいか | [16 章](16-erichthonoid.md) |

各章は、本文だけで流れが分かるように書いた。細かい話は「▶ 深掘り」を開いて読む。

## 5. 基礎編との関係

[基礎編](../textbook/README.md)は、2 輪車 1 台で Sim2Real と Real2Sim を 1 周する。**同じ車の動きを、sim と実物で合わせる**話である。
発展編は、**何を作るかを自分で決める**話である。形、部品、脚の数を選ぶ。

| 基礎編の物 | 発展編での使い方 |
| --- | --- |
| 2 輪車（[16 章](../textbook/16-enclosure.md)の筐体） | [10 章](10-flat.md)の `flat`。MuJoCo のモデルは同じ物 |
| [8 章](../textbook/08-mujoco.md)の MuJoCo | [07 章](07-mujoco.md)で 6 種類に広げる |
| [13 章](../textbook/13-motor-physics.md)のモーターの式 | [03](03-circuit-parts.md)・[05](05-modelica.md) 章の土台 |
| [9 章](../textbook/09-safety.md)の安全 | [09 章](09-build.md)で脚型の注意を足す |

基礎編をまだ読んでいなくても、発展編の 00〜08 章は読める。実物を作る前には、基礎編の 9 章を読む。

## 確かめ方

6 種類のモデルが手元で作れることを確かめる。

```bash
uv sync --extra mujoco
uv run python -m physlearn.robots cheironoid
```

出力の読み方は [07 章](07-mujoco.md)にある。

## 演習

1. 「4 足で歩くと電池が何分持つか」を知りたい。最初にどの道具を使うか。

<details><summary>答え</summary>

budget.py（01 章）。粗い見積もりがすぐ出る。電圧の下がり方まで見たいときは Modelica（05 章）を使う。

</details>

2. 「ももの板を薄くしたい」。どの道具で何を確かめるか。

<details><summary>答え</summary>

SolidCraft で厚さを変えて STEP を書き出し、構造解析でたわみと応力を見る。質量が変わるので、寸法の表と MuJoCo のモデルにも反映する。

</details>

3. MuJoCo で歩けた。実物も歩けると言えるか。

<details><summary>答え</summary>

言えない。寸法、質量、サーボの硬さ、床の摩擦は仮の値である。実物を測って値を直すまでは、見当にすぎない。

</details>

## 確かめていないこと

- どのロボットも作っていない。流れを最後まで通した例は無い。
- Isaac Sim の手順は走らせていない（08 章）。
- 名前の由来は、英訳とラテン語の原文の 2 つを読んだ。ギリシャ語の原典は読んでいない。
