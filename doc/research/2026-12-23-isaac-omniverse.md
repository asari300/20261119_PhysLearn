# Isaac Sim / Omniverse の調査（2026-12-23）

[発展編 08 章](../robot/08-isaac-omniverse.md)の根拠。確認日はすべて 2026-12-23。
Isaac Sim と Isaac Lab は入れていない。「ソース」は該当のタグのファイルを読んだという意味で、走らせてはいない。

## 版

| 物 | 版 | 公開日 | 出典 |
| --- | --- | --- | --- |
| Isaac Sim | 6.3.0 GA（別に 7.0.0a1 の事前版がある） | 2026-12-18 | https://github.com/isaac-sim/IsaacSim/releases |
| Isaac Lab | 3.1.0 | 2026-12-19 | https://github.com/isaac-sim/IsaacLab/releases |
| Newton | 1.9.0 | 2026-12-10 | https://github.com/newton-physics/newton/releases |
| mujoco-usd-converter | 0.11.0 | 2026-12-03 | https://github.com/newton-physics/mujoco-usd-converter/releases |
| OpenUSD | 26.11.1 | 2026-10-21 | https://github.com/PixarAnimationStudios/OpenUSD/releases |
| MuJoCo | 4.2.0（このリポジトリは 4.0.1） | 2026-12-16 | https://github.com/google-deepmind/mujoco/releases |

2026-11-19 の調査（[software](2026-11-19-software.md)）から、Isaac Sim は 6.2.0 → 6.3.0、Isaac Lab は 3.0.0 → 3.1.0 に変わった。

## Isaac Sim 6.3.0

- 最小の要件: Ubuntu 24.04/26.04 か Windows 11、RTX 4080（VRAM 16 GB）、RAM 32 GB、SSD 50 GB、ドライバー Linux 595.58.03 / Windows 595.97。RT コアの無い GPU は非対応。WSL と仮想マシンの記載は無い。https://docs.isaacsim.omniverse.nvidia.com/latest/installation/requirements.html
- 入れ方: zip、pip（`isaacsim[all,extscache]==6.3.0.0`、Python 3.12）、コンテナ。https://docs.isaacsim.omniverse.nvidia.com/latest/installation/install_workstation.html 、 https://docs.isaacsim.omniverse.nvidia.com/latest/installation/install_python.html
- Omniverse Launcher、Nucleus Workstation、Nucleus Cache は 2025-10-01 から使えない（install_workstation の同じページ）。
- MJCF importer: `isaacsim.asset.importer.mjcf.MJCFImporter` / `MJCFImporterConfig`。GUI は File > Import。https://docs.isaacsim.omniverse.nvidia.com/latest/importer_exporter/ext_isaacsim_asset_importer_mjcf.html
- URDF importer: `isaacsim.asset.importer.urdf.URDFImporter` / `URDFImporterConfig`。https://docs.isaacsim.omniverse.nvidia.com/latest/importer_exporter/ext_isaacsim_asset_importer_urdf.html
- importer の中身（ソース、タグ v6.3.0）: `mujoco-usd-converter` の `Converter(layer_structure=False, scene=import_scene)` を呼び、その後に PhysX 向けの変換をする。`import_scene` の既定は True、`fix_base` は None。https://github.com/isaac-sim/IsaacSim/tree/v6.3.0/source/extensions/isaacsim.asset.importer.mjcf
- PhysX 向けの変換（ソース）: 角度の Drive の gain は `gear² × π/180` を掛ける。`ctrllimited` の actuator と、position でも velocity でもない gain の形は警告を出して Drive に書かない。`physxJointAxis` を書くのは D6 にまとめた関節。https://github.com/isaac-sim/IsaacSim/blob/v6.3.0/source/extensions/isaacsim.asset.importer.utils/isaacsim/asset/importer/utils/impl/mjc_to_physx_conversion_utils.py
- 固定している版: newton 1.9.0、newton-usd-schemas 0.9.0、mujoco-usd-converter 0.11.0、mujoco-core 4.1.0、mujoco-warp 4.1.0。https://github.com/isaac-sim/IsaacSim/blob/v6.3.0/deps/pip_newton.toml
- 6.2 以前の不具合の報告と回答: ゲインが 57.3 倍（ https://github.com/isaac-sim/IsaacSim/issues/857 ）、関節の減衰などが PhysX に移らない（ https://github.com/isaac-sim/IsaacSim/issues/856 ）。どちらも 6.3 で直したという回答で閉じられた。直ったことは確かめていない。
- Newton の扱い: 既定は PhysX。Newton は実験的。https://docs.isaacsim.omniverse.nvidia.com/latest/physics/newton_physics.html
- PhysX に移る Newton の属性: `newton:timeStepsPerSecond`、`newton:selfCollisionEnabled`。移らない: `newton:maxSolverIterations`、接触面の torsional / rolling friction。https://docs.omniverse.nvidia.com/kit/docs/omni_physics/latest/dev_guide/schemas/newtonSchema.html
- 単体で使う Python の API（ソース）: `isaacsim.core.experimental.prims.Articulation`、`isaacsim.core.simulation_manager.SimulationManager`、`isaacsim.core.experimental.utils.stage` / `.app`。
- ライセンス: ソースは Apache-2.0、Kit SDK は NVIDIA Omniverse License、NVIDIA の 3D モデルは Isaac Sim Asset License。https://github.com/isaac-sim/IsaacSim/blob/v6.3.0/LICENSE 。社内の研究開発は無料、第三者への配布やサービス提供は NVIDIA AI Enterprise が要る。https://docs.isaacsim.omniverse.nvidia.com/latest/common/license-faq.html

## Isaac Lab 3.1.0

- Isaac Sim / Kit を通す実行と Kit の表示は 3.1 で非推奨、3.2 で削除の予定。https://github.com/isaac-sim/IsaacLab/releases/tag/v3.1.0
- 変換: `scripts/tools/convert_mjcf.py`、`convert_urdf.py`。https://github.com/isaac-sim/IsaacLab/tree/v3.1.0/scripts/tools
- Newton の学習は CUDA の NVIDIA GPU（CUDA 13 の組は Turing 以降）。画面なしなら RTX は不要。CPU だけの道は書かれていない。https://isaac-sim.github.io/IsaacLab/v3.1.0/source/isaaclab/installation.html
- ライセンス: BSD-3-Clause（`scripts/tools/convert_mjcf.py` の SPDX）。

## Omniverse

- Kit のアプリは kit-app-template のひな形から作る（`usd_composer`、`usd_explorer`、`usd_viewer`、`kit_base_editor`、`kit_service`）。https://github.com/NVIDIA-Omniverse/kit-app-template

## クラウド

- 公式の案内: Isaac Launchable、Brev、AWS、Azure、GCP、Tencent、Alibaba、Volcano Engine、Baidu、Remote Workstation。https://docs.isaacsim.omniverse.nvidia.com/latest/installation/install_cloud.html
- Brev の手順は L40S、ポート 49100・47998・8210。配信に認証と暗号化は無い。https://docs.isaacsim.omniverse.nvidia.com/latest/installation/install_advanced_cloud_setup_brev.html
- Brev の課金: 動作中は時間単価、停止中はストレージ代だけ、削除すると無し。https://docs.nvidia.com/brev/concepts/gpu-instances
- L40S の時間単価は確かめられなかった（公式の一覧のページに価格が無かった）。

## OpenUSD と PhysX

- `UsdPhysics`: 角度は度。body の明示の質量は、その下の形の質量より優先する。密度の既定は 1000 kg/m³。https://openusd.org/release/api/usd_physics_page_front.html
- `physics:mass` の属性の説明は「If non-zero, directly specifies the mass of the object.」（`usd-exchange` 3.1.0 の schema から読んだ）。
- PhysX の摩擦の合わせ方の既定は eAVERAGE。組のモードは 2 つの大きい方。https://nvidia-omniverse.github.io/PhysX/physx/5.1.0/_build/physx/latest/class_px_material.html 、 https://nvidia-omniverse.github.io/PhysX/physx/5.6.1/_api_build/structPxCombineMode.html

## この PC で試したこと（WSL2、GPU 無し）

数字とコマンドは 08 章にある。章の `text` のブロックは `docs_check` で走らせ直せる。

- `mujoco-usd-converter` 0.11.0 は 6 種類を変換できた。`contype` と `conaffinity` は USD に書かれなかった。光とセンサーは警告を出して落ちた。
- Newton 1.9.0 は CPU で動き、MuJoCo の系統のソルバーでは、指令を書き出した 5 台が 07 章とほぼ同じ距離になった。`tail` は毎周期の制御が要るので比べていない。
- MuJoCo 4.0.1 の `mujoco.usd.exporter` は、剛体も関節も無い録画用の USD を書いた。
