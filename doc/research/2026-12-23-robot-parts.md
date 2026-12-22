# 発展編のロボットの部品: 仕様と価格・在庫（S134、担当 circuit）

調べた日は JST 2026-12-23、時刻は 06:20〜07:20。部品は 1 つも買っていない。**この一覧は発注リストではない**（今日買う物は [shopping-list.md](../shopping-list.md)）。
使う側は [01 章](../robot/01-requirements.md)、[03 章](../robot/03-circuit-parts.md)、[budget.py](../../src/physlearn/budget.py)。

## 読み方

- 秋月の商品ページとスイッチサイエンスは、Playwright（Chromium、ヘッドレス）で開いて本文を読んだ。ページの間は 4 秒空けた。ログインと CAPTCHA は出なかった。
- 06:40 より後の追加分は、curl（ページの間は 3 秒）と WebFetch、ウェブ検索で調べた。ログインと CAPTCHA は出なかった。
- データシートは PDF を取得して読んだ。
- 「（検索結果）」の行は、商品ページではなく秋月の検索結果の一覧の値。
- 価格は税込。送料は含まない。

## 秋月電子通商

URL はどの行も `https://akizukidenshi.com/catalog/g/g<コード>/`。

| コード | 品名 | 価格 [円] | 在庫 | 通販購入可能数 | 時刻 |
| --- | --- | ---: | --- | --- | --- |
| [117342](https://akizukidenshi.com/catalog/g/g117342/) | XIAO nRF52840 Sense | 3,120 | 在庫あり | 252 | 06:31 |
| [131540](https://akizukidenshi.com/catalog/g/g131540/) | シリアルバスサーボドライバーボード for XIAO（Seeed 105990190） | 1,680 | 在庫あり | 181 | 06:36 |
| [131227](https://akizukidenshi.com/catalog/g/g131227/) | シリアルバスサーボドライバーボード（Waveshare 25514） | 1,480 | 在庫あり | 155 | 06:22 |
| [116312](https://akizukidenshi.com/catalog/g/g116312/) | FEETECH STS3215-C001（7.4V、1:345） | 3,200 | 在庫あり | 398 | 06:21 |
| [131131](https://akizukidenshi.com/catalog/g/g131131/) | FEETECH STS3215-C044（1:191） | 2,980 | 在庫あり | 70 | 06:23 |
| [131132](https://akizukidenshi.com/catalog/g/g131132/) | FEETECH STS3215-C046（1:147） | 3,200 | 在庫あり | 287 | 06:23 |
| [130969](https://akizukidenshi.com/catalog/g/g130969/) | FEETECH STS3215-C018（12V、30kg・cm） | 3,580 | 在庫あり | 178 | 06:21（検索結果） |
| [131664](https://akizukidenshi.com/catalog/g/g131664/) | FEETECH SCS0009-C001 | 1,720 | 在庫あり | 269 | 06:23 |
| [112534](https://akizukidenshi.com/catalog/g/g112534/) | Tower Pro MG996R | 1,780 | 在庫あり | 608 | 06:23 |
| [108761](https://akizukidenshi.com/catalog/g/g108761/) | Tower Pro SG90 | 650 | 在庫あり | 2966 | 06:23 |
| [113227](https://akizukidenshi.com/catalog/g/g113227/) | Tower Pro MG90S | 1,540 | 在庫あり | 519 | 06:23 |
| [110350](https://akizukidenshi.com/catalog/g/g110350/) | PCA9685 16ch キット（AE-PCA9685） | 1,100 | 在庫僅少 | 3 セット | 06:23 |
| [132202](https://akizukidenshi.com/catalog/g/g132202/) | Mini-SPOX ポスト 3P（定格 3 A） | 30 | 在庫あり | 2476 | 06:35 |
| [129378](https://akizukidenshi.com/catalog/g/g129378/) | ギアードモーター 6V 1:63（20D） | 4,350 | 在庫あり | 12 | 06:29 |
| [131194](https://akizukidenshi.com/catalog/g/g131194/) | 20D 用エンコーダーペアキット | 1,560 | 在庫あり | 25 セット | 06:33 |
| [118270](https://akizukidenshi.com/catalog/g/g118270/) | ギアードモーター 6V 1:48（TT） | 350 | 在庫あり | 1036 | 06:27 |
| [114753](https://akizukidenshi.com/catalog/g/g114753/) | TB67H450 モータードライバーモジュール | 320 | 在庫あり | 1471 セット | 06:33 |
| [109848](https://akizukidenshi.com/catalog/g/g109848/) | AE-DRV8835-S | 550 | 在庫あり | 628 セット | 06:32 |
| [118225](https://akizukidenshi.com/catalog/g/g118225/) | 単3 ニッケル水素 2000mAh（MR2000AA-C） | 450（1 個） | 在庫あり | 296 | 06:31 |
| [102667](https://akizukidenshi.com/catalog/g/g102667/) | 電池ボックス 単3×3 リード線 | 80 | 在庫あり | 9258 | 06:33 |
| [117271](https://akizukidenshi.com/catalog/g/g117271/) | 電池ボックス 単3×2 リード線 | 50 | 在庫あり | 3120 | 06:33 |
| [111212](https://akizukidenshi.com/catalog/g/g111212/) | 昇降圧電源モジュールキット LTC3111（2.5〜15 V） | 2,240 | 在庫あり | 78 セット | 06:35 |
| [109981](https://akizukidenshi.com/catalog/g/g109981/) | LXDC55 降圧 5V キット（入力 6〜14 V） | 450 | 在庫あり | 289 セット | 06:35 |
| [115775](https://akizukidenshi.com/catalog/g/g115775/) | XC9306 昇降圧 5V キット（入力 2.5〜5.5 V） | 600 | 在庫あり | 312 | 06:27 |
| [100127](https://akizukidenshi.com/catalog/g/g100127/) | ショットキーダイオード 1S4（40V1A） | 20 | 在庫あり | 97004 | 06:35（検索結果） |
| [118218](https://akizukidenshi.com/catalog/g/g118218/) | 低背ヒューズ 10A | 60 | 在庫あり | 1579 | 06:33 |
| [118223](https://akizukidenshi.com/catalog/g/g118223/) | 低背ヒューズホルダー 3557-15 | 230 | 在庫あり | 1315 | 06:33 |
| [113013](https://akizukidenshi.com/catalog/g/g113013/) | リセッタブルヒューズ MF-R135 | 50 | 在庫あり | 3171 | 06:30 ごろ（検索結果） |
| [112630](https://akizukidenshi.com/catalog/g/g112630/) | リセッタブルヒューズ MF-R300 | 40 | 在庫あり | 2390 | 06:30 ごろ（検索結果） |
| [102846](https://akizukidenshi.com/catalog/g/g102846/) | Pch MOSFET 2SJ334 | 110 | 在庫あり | 78938 | 06:31 |
| [131314](https://akizukidenshi.com/catalog/g/g131314/) | 非常停止スイッチ（1 接点） | 940 | 在庫あり | 286 | 06:27 |
| [109477](https://akizukidenshi.com/catalog/g/g109477/) | 導電性高分子コンデンサー 1000μF16V | 100 | 在庫あり | 85 | 06:33 |
| [130969](https://akizukidenshi.com/catalog/g/g130969/) | STS3215-C018（商品ページ） | 3,580 | 在庫あり | 178 | 06:50 ごろ |
| [117885](https://akizukidenshi.com/catalog/g/g117885/) | 電解コンデンサー 1000μF25V（ルビコン PX） | 40 | 在庫あり | 記録なし | 07:00 ごろ |
| [112629](https://akizukidenshi.com/catalog/g/g112629/) | リセッタブルヒューズ MF-R185（1.85 A、3.7 A で切れる、30 V） | 40 | 在庫あり | 1860 | 07:05 ごろ |
| [131750](https://akizukidenshi.com/catalog/g/g131750/) | 降圧モジュール MBC2596-01（可変 1.25〜30 V、3 A） | 1,900 | 在庫あり | 277 | 07:05 ごろ |
| [110663](https://akizukidenshi.com/catalog/g/g110663/) | AC アダプター 12V5A | 2,380 | 在庫あり | 433 | 07:05 ごろ |
| [116175](https://akizukidenshi.com/catalog/g/g116175/) | パワートグルスイッチ 703A3B2H2（交流の定格だけ。不採用） | 300 | 在庫あり | 記録なし | 07:08 ごろ |
| [113651](https://akizukidenshi.com/catalog/g/g113651/) | FEETECH FT-DC-002 車体キット（発注者の承認待ち） | 1,900 | 在庫あり | 319 | 06:27（[shopping-list.md](../shopping-list.md) の値） |

基礎編と共通の電池ボックス 100311（170 円）とアルカリ電池 103256（160 円）は、同じ日の [prices の調査](2026-12-23-prices.md)の値を使った。
118225 は 1 個 450 円。1 個は単3 1 本である（[データシート](https://akizukidenshi.com/goodsaffix/MR2000AA.pdf)が単3 1 本の物で、商品ページは 1 個単位の販売）。

## スイッチサイエンス

| 商品 | 価格 [円] | 在庫 | 時刻 | URL |
| --- | ---: | --- | --- | --- |
| FEETECH STS3215 シリアルバスサーボ（SKU 7489、7.4V 19kg） | 3,245 | 売り切れ | 06:32 | https://www.switch-science.com/products/7489 |
| Robo Base ミニキット 2WD（10530） | 1,958 | 売り切れ | [prices の調査](2026-12-23-prices.md) | https://www.switch-science.com/products/10530 |

## 仕様（データシート）

電流とトルクは、電圧の欄ごとの値。1 kgf·cm = 0.0980665 N·m。

| 部品 | 電圧 [V] | ストール [kgf·cm] | ストール電流 [A] | 無負荷の電流 [mA] | 停止の電流 [mA] | 定格 [kgf·cm] | 速さ [s/60°] | 質量 [g] | 出典 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| STS3215-C001 | 6 / 7.4（4〜7.4） | 16.5 / 19.5 | 2.0 / 2.5 | 130 / 150 | 6 | 4 / 5 | 0.238 / 0.192 | 55 | [PDF](https://akizukidenshi.com/goodsaffix/STS3215-C001%20SEPC.pdf)（2020-04-10 版） |
| STS3215-C044 | 6 / 7.4（5〜8.4） | 12.5 / 16 | 3.2 / 3.8 | 360 / 420 | 21 | 4.1 / 5.2 | 0.137 / 0.116 | 55 | [PDF](https://akizukidenshi.com/goodsaffix/ST-3215-C044%20SEPC.pdf)（2025-04-15 版） |
| STS3215-C046 | 6 / 7.4（5〜8.4） | 9.2 / 14.4 | 2.6 / 3.3 | 420 / 500 | 21 | 3.1 / 4.8 | 0.111 / 0.094 | 55 | [PDF](https://akizukidenshi.com/goodsaffix/ST-3215-C046%20SEPC.pdf)（2025-04-15 版） |
| SCS0009 | 4.8 / 6（4〜7.4） | 1.89 / 2.3 | 0.8 / 1.0 | 120〜150 | 5〜6 | 0.65 / 0.75 | 0.125 / 0.1 | 13.2 | [PDF](https://akizukidenshi.com/goodsaffix/SCS0009%20SEPC.pdf)（2020-11-23 版） |
| MG996R | 4.8 / 6（4.8〜6.6） | 9.4 / 11 | 1.4 | 170 | 10 | 記載なし | 0.19 / 0.15 | 55 | [PDF](https://akizukidenshi.com/goodsaffix/mg996r.pdf) |
| STS3215-C018 | 12（4〜14） | 30 | 2.7 | 180 | 30 | 10（900 mA） | 0.222 | 55 | [PDF](https://akizukidenshi.com/goodsaffix/STS3215-C018.pdf)（2023-07-20 版） |
| SG90 | 3.3〜6 | 1.8 | 記載なし | 記載なし | 記載なし | 記載なし | 0.12 | 9 | [PDF](https://akizukidenshi.com/goodsaffix/SG90_a.pdf)（商品ページは 0.1 s/60°） |

- SCS0009 の無負荷と停止の電流は、PDF の本文を機械で取り出したので、電圧の欄との対応を確かめていない。
- STS3215 は版で値が違う。同じ名前の C044・C046 は 6 V で C001 よりトルクが小さい。
- C044 の PDF は、表の 16 kgf·cm と特性の図の横軸（27.4）が合わない。表を使った。
- C001 の過負荷の保護は、ストールの 80 % を超えて 2 秒続くと働く。過電流は 2 A を超えて 2 秒、過熱は 70 ℃（同 PDF）。
- 形状の変更のお知らせ: https://akizukidenshi.com/goodsaffix/STS3215_design_change_20251229.pdf （写真 1 枚。出力軸側の目印が穴に変わり、コネクターの色が違う）。
- モーター 129378: 6 V、1:62.5、無負荷 230 rpm・170 mA、ストール 3.9 kgf·cm・2.9 A（商品ページ）。
- モーター 118270: 6 V、1:48、無負荷 190 rpm・160 mA、定格負荷トルク 800 gf·cm（商品ページ）。ストールの値は無い。
- 2SJ334: 60 V 30 A、4 V 駆動、RDS(ON) 最大 60 mΩ（VGS = −4 V）、VGSS ±20 V。https://akizukidenshi.com/goodsaffix/2sj334.pdf
- TB67H450: ロジック H は 2.0〜5.5 V、上限の電流は Vref ÷ (10 × RS)。通常は 2.45 A 以下が目安。https://akizukidenshi.com/goodsaffix/TB67H450FNG_datasheet_ja_20190401.pdf

### 追加で読んだ値

- C001 の定格の電流は 500 mA、端子の抵抗は 2.5 Ω、Kt は 8 kg·cm/A。C018 は 900 mA、1.0 Ω、11 kg·cm/A。C018 の 1.0 Ω は、12 V で 2.7 A のストール（4.4 Ω 相当）と合わない。
- STS3215 の運転モード 1 は、速度の閉ループ（モーターのように回る）。出力の軸は両側（双轴）。
- MG996R のストール電流は、[Cornell 大の授業の PDF](https://courses.ece.cornell.edu/ece5990/ECE5725_Spring2020_Projects/May_15_Demo/Smart%20Lock/W_pp445_yl656/datasheet/MG996R_Tower-Pro.pdf)では 2.5 A（6 V、本文を読んで確かめた）。
- FT-DC-130D（113651 のモーター）: 6 V で無負荷 200 mA・200 rpm、ストール 2 kgf·cm・1.2 A。https://akizukidenshi.com/goodsaffix/FT-DC-130D.pdf
- アルカリ単3（Energizer E91）の容量は、0.8 V までの放電で 500 mA なら約 1.4 Ah（グラフの読み取り）。https://cdn.connectec.uk/Files/Products/Batteries/energizer_batteries/e91_aa_battery_datasheet.pdf
- 単3 の電池ボックス BH-331-3A の線は UL1007 AWG26。https://akizukidenshi.com/goodsaffix/BH-331-3A.pdf
- UL1007 の許容電流（40 ℃、空中の 1 本）: AWG26 4 A、24 5 A、22 7 A、18 12 A。https://www.tonichi-kyosan.co.jp/product/equipment_ul1007/index.html
- 非常停止 131314: 通電 10 A、直流の開閉は DC-13 で 250 V・0.55 A。https://akizukidenshi.com/goodsaffix/ECE_ECS-E1(S).pdf
- Seeed のドライバーボード: 入力 5〜12 V、サーボへは 3 A まで、5.08 V の降圧とダイオードを通して XIAO の 5V へ。EN の抵抗は 240 k と 91 k。回路図 https://files.seeedstudio.com/wiki/bus_servo_driver_board/202004237_Servo_Driver_Board_for_Seeed_Studio_XIAO_SCH_PDF_250225.pdf 、製品の資料 https://files.seeedstudio.com/wiki/reComputer-Jetson/lerobot/bus_servo_xiao.pdf
- TB67H450: VREF は 0〜4 V。モジュール AE-TB67H450 の回路図には RS も VREF の部品も無い。https://akizukidenshi.com/goodsaffix/AE-TB67H450_schematic_20191120.pdf
- 国内の LiFe 9.9 V の例（目安だけ。生産終了）: 近藤科学 F3-2100（4,950 円、165 g、VH、20C）https://kondo-robot.com/product/life_f3_2100 、充電器 BX-20LF 5,720 円（同じページの関連品）。
- Li-Fe 3 セルは 8.7 V（1 セル 2.9 V）を下回って使わない。https://kondo-robot.com/kpc/wp-content/uploads/ROBOPOWER-CELL_F2_F3Manual_JP.pdf
- 低背ヒューズ（Littelfuse 891NXS）が切れるまでの時間: 110 % で 360000 秒以上、135 % で 0.75〜120 秒、200 % で 0.15〜5 秒。https://akizukidenshi.com/goodsaffix/891NXS.pdf
- ポリスイッチ MF-R185: 9.25 A で 8.7 秒以内に切れる。切れない電流は 23 ℃で 1.85 A、40 ℃で 1.54 A。https://akizukidenshi.com/goodsaffix/mfr.pdf
- ポリスイッチ MF-R050: 0.5 A を保ち 1 A で切れる。抵抗は切れた後の最大で 1.17 Ω。30 円。https://akizukidenshi.com/catalog/g/g112628/ 、https://akizukidenshi.com/goodsaffix/mfr.pdf
- 2.1mm DC ジャックの端子台（108849）80 円。https://akizukidenshi.com/catalog/g/g108849/
- 2SJ334: チャネル・外気間の熱抵抗 62.5 ℃/W、チャネル温度 150 ℃。https://akizukidenshi.com/goodsaffix/2sj334.pdf
- SCS0009 の付属品は、サーボの線 1 本、3 口の分岐の基板、ケーブル（仕様書 8 ページの写真）。

## そのほかの出典

- バスサーボのドライバーボードの配線（XIAO の D6・D7）: https://wiki.seeedstudio.com/bus_servo_driver_board/
- XIAO nRF52840 のピン（D6 = TX、D7 = RX、5V = VBUS）: https://wiki.seeedstudio.com/XIAO_BLE/
- リチウムイオン電池の注意（NITE、2025-06-26）: https://www.nite.go.jp/data/000158238.pdf

## 確かめていないこと

- 脚型の LiFe の電池と充電器は、条件を決めただけで選んでいない。今も買える国内の品は確かめていない。
- 主電源のスイッチ（直流 10 A 以上）、単3 の充電器、配電の基板、骨組みの材料は調べていない。
- どの部品も手元に無く、仕様は資料の値のまま。
