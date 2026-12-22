# 教材の索引

IMU を載せた XIAO と 2 輪車で、Sim2Real (S2R) と Real2Sim (R2S) を学ぶ教材。
コマンドはリポジトリの根で `uv sync` を済ませてから打つ。
実機なしコースを最後まで通すなら、**`uv sync --extra mujoco --extra viz`** で入れる。MuJoCo は 08 章・14 章（MuJoCo の代役の行）・16 章（`python -m physlearn.cad`）が、matplotlib は図を描く `python -m physlearn.plot` が使う。無いと、`mujoco が入っていない` や `No module named 'mujoco'` で止まる。
章のコマンドには `uv run` を付けていないものがある（14 章の `physlearn ...` と `python -m ...`）。`.venv` を有効にしていなければ `command not found: python` になるので、前に `uv run` を付けて打つ。
16 章の `solidcraft-cli` は別に入れる道具で、clone しただけでは入っていない。入れていなければ、その行は読むだけでよい（`uv run python -m physlearn.cad` と `solidcraft_props` は CLI なしで動く）。入れ方は [cad-mcp 3 節](../cad-mcp.md)。

## 章の一覧

「実機」はその章を手を動かして終えるのに部品が要るか。

| 章 | 題 | 内容 | 前提 | 実機 |
| --- | --- | --- | --- | --- |
| [00](00-overview.md) | 全体の地図 | 何を作り、どの順に学ぶか | なし | 不要 |
| [01](01-s2r-r2s.md) | S2R と R2S の考え方 | sim と実機の差をどう埋めるか | 00 | 不要 |
| [02](02-imu.md) | IMU の基礎 | ジャイロと加速度、雑音とバイアス | 00 | 不要（あれば試せる） |
| [03](03-hardware-firmware.md) | 実機をつなぐ | 部品・配線・XIAO のスケッチ・ログ取り | 02 | 要る |
| [04](04-sim.md) | sim を作る | 差動 2 輪・モーターの一次遅れ・IMU のモデル | 01, 02 | 不要 |
| [05](05-real2sim.md) | Real2Sim | ログから時定数・ゲイン・バイアスを同定する | 04 | 不要（実機のログでも可） |
| [06](06-sim2real.md) | Sim2Real | ばらつきの下でゲインを決める | 04, 05 | 不要 |
| [07](07-loop.md) | 輪を 1 周回す | `physlearn loop-demo` で R2S → S2R | 05, 06 | 不要 |
| [08](08-mujoco.md) | MuJoCo で車体を動かす | 物理エンジンの車体を `Plant` として使う | 04 | 不要 |
| [09](09-safety.md) | 安全 | 電池・モーター・ウォッチドッグ・duty の上限 | なし | 実機の前に必読 |
| [10](10-next-steps.md) | 次の一歩 | エンコーダー・ROS 2・強化学習など | 07 | 不要 |
| [11](11-imu-lab.md) | XIAO 単体の IMU 実験 | 静止・積分のドリフト・回転の検算・IMU モデルの R2S | 02 | XIAO だけ（代役の sim でも走る） |
| [12](12-fake-xiao.md) | 偽の XIAO | 擬似端末の偽の XIAO を相手に、実機と同じコマンドでログ取り → 同定 → 閉ループ。診断 `hwcheck` も練習できる | 03, 05 | 不要 |
| [13](13-motor-physics.md) | モーターの物理と Modelica | sim のパラメータが物理のどこから来るか。Modelica のモデル | 04 | 不要（Modelica は任意） |
| [14](14-fit-check.md) | 当てはまり診断 | 同定した sim がログをどれだけ再現するかを数字で見る。何回かの同定からばらつきの幅 `SPREAD` を決め直す | 05 | 不要（実機のログでも可） |
| [15](15-mismatch.md) | パラメータを合わせても残る差 | 式に無い現象（遅延・左右差・向きの差・電池の低下・IMU の位置ずれ）を足した代役 `HardPlant` で 1 周 | 07, 14 | 不要 |
| [16](16-enclosure.md) | 筐体設計 | 寸法の表から sim の値を計算する。SolidCraft で設計し、質量特性を sim に戻す。作った後に測って直す | 03, 04 | 設計は不要、作って測るには要る |
| [90](90-isaac-sim-guide.md) | Isaac Sim / Isaac Lab の手引き | GPU のある環境へ進むとき。**手順は未実行** | 07 | 不要（GPU が要る） |
| [解答集](solutions.md) | 解答集 | 各章の演習の解答（0〜16 章の演習 52 問すべて。手を動かす問は走らせた出力つき） | 各章 | 不要 |
| [用語集](glossary.md) | 用語集 | 出てくる言葉の短い説明 | なし | 不要 |

章のほかに手を動かすときの手引きがある（どれも `doc/` にある）。

| 手引き | 内容 | いつ使うか |
| --- | --- | --- |
| [環境構築](../setup.md) | uv・arduino-cli・WSL2 で USB をつなぐ | 最初 |
| [発注リスト](../shopping-list.md) | 店ごとの品番・価格・在庫、買い方 (A)(B)(C) の合計 | 注文の前 |
| [立ち上げ手順書](../bringup.md) | 届いた日に上から順に通すチェックリスト（段 0〜9）。机上で作ったもので、実機では未確認 | 実機が届いたら |
| [つまずき集](../troubleshooting.md) | 症状から原因・確かめ方・直し方を引く。偽の XIAO で再現した物が多い | 動かないとき |
| [SolidCraft の手引き](../cad-mcp.md) | ブラウザー版・CLI・MCP を `cad/` でつなぐ。16 章の補足 | 筐体を設計するとき |
| 診断ツール `python -m physlearn.hwcheck stream\|axes` | 実機の流れの確認と、IMU の軸の向きの割り出し（モーターは回さない） | 立ち上げの段 1〜3（[bringup](../bringup.md)、[03 章](03-hardware-firmware.md)） |
| 診断ツール `python -m physlearn.docs_check` | 章に貼った出力を走らせ直して比べる | 章を書き換えたとき |

## 読む順番

- 実機なしコース（PC だけ）: 00 → 01 → 02 → 04 → 05 → 06 → 07 → 08 → 11（代役で）→ 12 → 13 → 14 → 15 → 16（設計まで）。最後に 10。演習は [解答集](solutions.md) で答え合わせ。動かないときは [つまずき集](../troubleshooting.md)。
- XIAO 単体コース（買い物は案 (A)、3,250 円）: 00 → 01 → 02 → 09 → 03 の 3.1（部品のうち XIAO）・3.3 書き込み・3.4 WSL2 で USB・3.5 端末で確かめる（手順 1 と、手順 4 の `hwcheck stream`）・3.6 ログを取る（`still` だけ）・3.7 軸の向き（`hwcheck axes`）→ 11。モーターを使う 3.2 配線・3.9 jog と run は飛ばす。静止ログで雑音とバイアスを測り、05 の同定に使う。手順の練習は先に 12 で。立ち上げ手順書の段 1〜3 がこの範囲。つまずいたら [つまずき集](../troubleshooting.md)。
- 車体込みコース（案 (B)、7,375 円。電池・テスター込み）: 00 → 01 → 02 → 09 → 03 → 04 → 05 → 06 → 07 → 12（偽の XIAO で練習）→ [../bringup.md](../bringup.md)（立ち上げ。`hwcheck` を段 1〜3 で使う）→ 14 → 15 → 16。注文の前に [発注リスト](../shopping-list.md)。実機のログで R2S、決めたゲインを実機に戻して S2R。つまずいたら [つまずき集](../troubleshooting.md)。

図は [fig/](fig/README.md) にあり、01・02・04・05・07・08 章に貼ってある。

買うものは [../shopping-list.md](../shopping-list.md)（発注リスト。(A) 3,250 円・(B) 7,375 円・(C) 7,855 円、税込・送料別、JST 2026-12-23 朝の値）。調査の元は [../research/2026-12-23-prices.md](../research/2026-12-23-prices.md) と [../research/2026-11-19-hardware.md](../research/2026-11-19-hardware.md)。
車体は FEETECH の FT-DC-002（秋月 113651）。板は 100 × 80 mm、車輪の直径は 60 mm（説明書）。トレッドは【未確認】で、届いて測る。前に決めた Robo Base ミニキット 2WD（10530）は 2026-12-23 に売り切れた。
実機での動作はまだ誰も確かめていない（2026-11-19 時点）。実機の立ち上げ手順書は [../bringup.md](../bringup.md)（机上で作成）。
