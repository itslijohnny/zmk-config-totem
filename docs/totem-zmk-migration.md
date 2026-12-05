# totem-zmk-migration — 本地迁移草稿

## 范围与来源

- 用户已授权完成后创建 PR（独立分支，不直接修改 master，不自动 merge）。父代理已复跑十个测试、静态验证、diff 检查，并核对两份固件 SHA256 与实际编译日志。
- 用户完成 GitHub 登录后，父代理已确认账号 `itslijohnny`、本仓库 ADMIN 权限及 `repo` / `workflow` scopes；发布使用 HTTPS 独立分支，不修改 master、不自动 merge。GitHub Actions 状态以 PR 上实际检查结果为准，不以本地编译结果代替。没有烧录，也没有修改 Charybdis 本地仓库。
- Totem 原始提交：`a60ac60fbb61102f3e43e73493f4de4828d64cd5`。
- 参考仓库：<https://github.com/itslijohnny/zmk-for-charybdis>，精确分支 `charybdis-Nano35-dongle-2`。
- 本次重新查询远端分支，取得提交 `b2da33dd13c27c610ea70397307eeee0c6594e90`，并直接下载该提交的 [config/charybdis.keymap](https://github.com/itslijohnny/zmk-for-charybdis/blob/b2da33dd13c27c610ea70397307eeee0c6594e90/config/charybdis.keymap)。没有把本地 Charybdis 文件误当作远端版本。
- GitHub `https://api.github.com/repos/zmkfirmware/zmk/releases/latest` 实测返回 `v0.3.0`；对应提交 `edf5c0814fd3ea202e43aad2d68fd32e882a518c`。`config/west.yml` 和 reusable workflow 都固定为 `v0.3.0`，不再混用 `v0.2` / `@main`。
- 构建容器固定 digest：`zmkfirmware/zmk-build-arm@sha256:edb1c953438c6f720ddb79c3762f3972013b7fbbaf4fff3592fc869983e7afc5`。镜像含 Zephyr SDK 0.16.9；实际内核依赖由 v0.3.0 的 west manifest 决定，而非镜像的 ZEPHYR_VERSION 环境变量。

## 先修复实际矩阵，不按视觉排版猜位置

`totem.dtsi` 的 matrix transform 是 **38** 键。原 keymap 的六层实际 binding 数为 `37 / 37 / 37 / 36 / 37 / 37`，不是可直接使用的 38 键布局。底排少左外键，后续绑定会整体错位；FUN 还少一个绑定。旧层常量和声明顺序也不一致。此次保留硬件 matrix / GPIO，不改接线。

| 物理区域 | Charybdis 位置 | Totem 位置 | 基础层内容 |
|---|---|---|---|
| 顶排左 | 0–4 | 0–4 | Q W F P B |
| 顶排右 | 5–9 | 5–9 | J L U Y ' |
| 中排左 | 10–14 | 10–14 | A R S T G；保留原 home-row mods |
| 中排右 | 15–19 | 15–19 | M N E I O；保留原 home-row mods |
| 左侧外键 | 无 | 20 | 独立 Left Shift |
| 底排左 | 20–24 | 21–25 | Z X C D V |
| 底排右 | 25–29 | 26–30 | K H comma/semicolon period/colon !/? |
| 右侧外键 | 无 | 31 | Backspace；Shift 时 Delete（源 bac_del 行为） |
| 左拇指 | 30–32 | 32–34 | Esc/FUN、Space/NUM、Tab/NAV |
| 右拇指原有键 | 33–34 | 35–36 | Enter/NAV、Backspace/NUM |
| 右侧额外拇指 | 无 | 37 | 按住 SYS；松开退出 |

层编号固定为 `0 ColemakDH / 1 QWERT / 2 NUM / 3 NAV / 4 FUN / 5 SYS`。
QWERT 保留源 `swith_position` 组合键：源 24+25 → Totem **25+26** 切换，再按切回。SYS 除独立键外还保留原 30+31 → Totem **32+33** 的双拇指入口。

### 多出的三键：推荐与替代

默认推荐 **Shift / Backspace-Delete / SYS**。Shift 无 home-row hold-tap 延迟；Backspace 可连续删除，不必先判定 layer-tap；SYS 有明确、可恢复的单键入口，但 bootloader / BT 清除仍需在 SYS 再按对应键，不是单击额外键就执行。

若后续实机证明 home-row Shift 完全稳定，可以把左外键改为 `&caps_word` 或官方 `&key_repeat`。本草稿不优先这样做：Caps Word 已有源组合键（Totem 21+30），Repeat 是额外习惯而非源需求；二者的收益低于一个不依赖时序的 Shift。也不建议把 SYS 只放在组合键里。替代方案未启用、未作硬件体验承诺。

## 与远端比较及有意偏离

- 六个保留层的源绑定均为 35 个。按几何映射比较：ColemakDH、QWERT、NUM、NAV、FUN 各 **35/35** 不变；SYS **34/35** 不变，唯一替换是 Totem **25** 的透明键改为 `OUT_TOG`（保留 Totem 原有 USB/BLE 输出切换能力）。即核心层保留 **209/210** 个源绑定，再补齐每层三个额外位置。
- 特别保留源 NUM 中 CANCEL 的真实顺序：它是源 30 → Totem **32**，虽写在源底排文字行末，实际是第一个拇指键，不擅自移动。
- 远端 HML/HMR 为 `tap-preferred`，230ms tapping term、350ms prior idle、175ms quick-tap，且有 `hold-trigger-on-release`；不是本地另一份 balanced 200/300。HMSL/HMSR 保留 hold-preferred 220/140；LTM 保留 balanced 200、prior-idle 0；LTM2 保留 280/150。
- 触发位置列表按 Totem 左右手重新生成，覆盖额外键。源含越界 35（35 键时有效范围 0–34），HMSR 还混入右手 28；不复制这类历史位置错误。新列表只允许对侧手触发。
- 源有 **42** 个 combo；保留其中 **38** 个，全部通过位置映射核对，动作与快捷键保持不变。Ctrl 查找/保存/剪贴板、Alt+GUI 窗口管理、截图、Ctrl+Space 等均保留，没有自动改成另一套 OS 快捷键。
- `and`/`or` 与 FUN 的 `wm_12`/`wm_23` 原本共享位置且 layer 范围重叠。现在前者限 `0 1 2 3 5`，后者仅 `4`，消除两个歧义；不是依赖声明先后“覆盖”。
- 没有轨迹球，不照搬 MOUSE 层，也不启用额外 pointing 模块。删除四个鼠标点击 combo `mrclk / mlclk / rmlck / rmrck`。这些只是鼠标点击，不能移动光标，收益不抵无指针配置的依赖与误触成本；日后若明确需要，可单独设计鼠标层并开启官方 pointing 支持。
- 删除未使用的自定义 num-word include、DTS 文件和 smart_num/num_dance；稳定上游没有此自定义 compatible，不能仅因“没按到”就保留编译依赖。源实际拇指走 LTM/LTM2，不用 smart_num，因此不改变源实际按键操作，也不引入任何自定义模块。还移除了未引用的 shift tap-dance / tsr / mac_save 声明。
- 保留源 mod-morph 和 colon_macro。Right Shift 的 `bac_del` 还保留原 `keep-mods`：这意味着右 Shift 下可能发送 Shift+Delete，而不是强制不带 Shift 的 Delete；如不需要此 OS 语义，可另行讨论，未擅自更改。

## 静态验证

```sh
python scripts/validate_keymap.py
python scripts/validate_keymap.py --source /home/johnny/.hermes/cache/scratch/totem-zmk-migration/charybdis.keymap
python -m unittest discover -s scripts -p 'test_*.py' -v
git diff --check
```

验证器检查各层 38 binding、位置范围、相同位置 combo 的 layer 交集、显式 layer 访问图、三颗额外键和无自定义 num-word/pointing 依赖。十个 unittest 还通过缺键、越界、重叠、不可达的负例确认检查确实能报错。它是针对本配置的 DTS 静态检查，不替代预处理器、devicetree binding 校验、编译器或实机测试；子集 combo 时序/滚键体验不是静态检查可证明的。

## 实际编译状态：左右半均成功

最终 Docker 进程退出码 **0**；先完成首次编译，再移除 v0.3.0 已弃用、自动计算的 `CONFIG_ZMK_COMBO_MAX_COMBOS_PER_KEY=9` 后进行左右半完整 pristine 重编译（`-p always`）。实际板名仍是 **`seeeduino_xiao_ble`**，在此稳定版本无需迁移成 `xiao_ble`，`build.yaml` 因而不改。Zephyr 3.5.0 实际 checkout 为 `dacab4875df72109b96cc8977547a0dc04875bcd`。

已逐文件核对最终仓库 config 与真实构建输入字节相同；编译生成的 devicetree 中左右半各六层也均为 38 binding。两个 UF2 的每个 512-byte block 均校验了 magic、block 编号及总数，并读取 artifact 副本核对一致。

| 目标 | FLASH | RAM | UF2 字节 | 结果 |
|---|---:|---:|---:|---|
| totem_left | 224968 B / 788 KB | 53184 B / 256 KB | 450048 | 成功 |
| totem_right | 175168 B / 788 KB | 32572 B / 256 KB | 350720 | 成功 |

固件（非临时目录）：

- `/home/johnny/workspace/totem-zmk-migration-artifacts/totem_left-v0.3.0.uf2`
  - SHA256 `38eb4454da4505edfc0494415219543e9c20385b6354331a3182e9f7136eaa95`
- `/home/johnny/workspace/totem-zmk-migration-artifacts/totem_right-v0.3.0.uf2`
  - SHA256 `9bc2de14e9585c2fce3858274292b92df5b03cf189f500280cdd7fbaafa2ebac`
- 完整日志：同目录 `initial-build.log`、`final-build.log`。
- 精确远端源文件快照：同目录 `source-charybdis-b2da33d.keymap`。

真实执行的初始化步骤是在容器 `/build` 内运行：

```sh
cp -R /config-source config
west init -l config
west update --fetch-opt=--filter=tree:0
west zephyr-export
```

主机挂载路径与可复跑的最终构建命令（初始化已完成）：

```sh
W=/home/johnny/.hermes/cache/scratch/totem-zmk-migration/west-work
# 如以后又修改 config，先同步当前仓库的完整 config 至 "$W/config"。
docker run --rm --user "$(id -u):$(id -g)" \
  -e HOME=/build/home -e TMPDIR=/build/home \
  -v "$W:/build" -w /build \
  zmkfirmware/zmk-build-arm@sha256:edb1c953438c6f720ddb79c3762f3972013b7fbbaf4fff3592fc869983e7afc5 \
  sh -c 'west build -p always -s zmk/app -d build-left -b seeeduino_xiao_ble -- -DZMK_CONFIG=/build/config -DSHIELD=totem_left && west build -p always -s zmk/app -d build-right -b seeeduino_xiao_ble -- -DZMK_CONFIG=/build/config -DSHIELD=totem_right'
```

最终验证输出：`Ran 10 tests ... OK`；静态结果六层各 38、38 combos、`combo_collisions: []`、`reachable_layers: [0,1,2,3,4,5]`、`errors: []`；`git diff --check` 通过。

没有构建阻塞。剩余 warnings 均已记录：上游板配置启用已弃用 `NRF_STORE_REBOOT_TYPE_GPREGRET`；右半的上游 USB 默认 y 被 split peripheral 依赖强制 n（仅 central 提供 USB HID，属此分体拓扑预期）。未为压掉 warning 而改上游依赖。**编译通过不等于硬件验证**：尚未烧录，蓝牙配对、矩阵接线、hold-tap 手感、组合键滚键和宿主快捷键效果仍需授权后实机验收；跨版本配对异常时先确认两半固件一致，再单独安排 settings reset/重新配对，不在本次自动执行。

## 回滚（不执行）

以下命令仅适用于尚未提交的本地草稿。发布 PR 后若决定不要此次迁移，关闭 PR、不要合并即可；若已经合并，另行创建 revert PR，不对共享分支 reset 或 force-push。

```sh
git restore -- .github/workflows/build.yml config/west.yml config/totem.keymap config/totem.conf config/behaviors/num_word.dtsi
```

新增 `docs/totem-zmk-migration.md` 和 `scripts/` 下两个 Python 文件需要自行删除；不要用无差别 `git clean -fd` 删除用户未来新增文件。构建 workspace 与下载缓存在 `/home/johnny/.hermes/cache/scratch/totem-zmk-migration/`，与源码仓库分开，空闲后可能被系统清理；保留固件应使用最终报告的 artifact 副本。
