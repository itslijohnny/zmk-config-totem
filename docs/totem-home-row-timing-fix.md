# totem-home-row-timing-fix — 本地后续修正

## 问题与精确参考

前次迁移 PR 已合并；本次从 fetch 后的 `origin/master` **ab21da4463c03279e3ef953faac534a26d322b98** 新建 `fix/totem-home-row-timing`。本报告先在本地完成验证，再按用户此前的 PR 交付授权发布独立修复分支，不自动合并；未烧录或修改 Charybdis；原有 `scripts/__pycache__/` 保留且不暂存。

用户确认舒适手感对应的是本地 `/home/johnny/workspace/zmk-for-charybdis/config/charybdis.keymap`，分支 `charybdis-Nano35-dongle-2`，提交 **b224f1256565abd8a6b756cd93be8aeb432afe79**。已用 `git show <SHA>:config/charybdis.keymap` 对比实际文件，字节一致，并逐项核对四个行为。

前次报告 `docs/totem-zmk-migration.md` 描述的是当时 GitHub 远端 **b2da33dd13c27c610ea70397307eeee0c6594e90**，不是本次本地参考。前次按那个远端迁移的记录保留为历史；当前 home-row 配置由本报告覆盖。已确认两份参考的参数差异，但无法在此复现实体键盘打字，因此不把参数差异宣称为已证实的硬件故障根因，也不宣称误大写/漏键已修好。

## 限定修改

单位 ms；顺序为 flavor / tapping-term / quick-tap / require-prior-idle。

| 行为 | 之前（GitHub 参考） | 之后（用户确认的本地参考） |
|---|---|---|
| hml / hmr | tap-preferred / 230 / 175 / 350 | balanced / 200 / 175 / 300 |
| hmsl / hmsr | hold-preferred / 220 / 175 / 140 | balanced / 200 / 175 / 100 |

四者都保留 `hold-trigger-on-release`；Totem 原有对侧手 `hold-trigger-key-positions` 原样保留，绝不复制 Charybdis 索引。LTM 保留 balanced / 200 / 175 / 0；LTM2 保留 balanced / 280 / 175 / 150。其余 behaviors 和从 combos 开始至文件末尾的全部 combos、macros、layer bindings 均已逐字节与基线比较，未变。

## 回归测试（先红后绿）

在改 keymap **之前**新增自包含测试，显式固定上述本地 SHA 的四组 scalar 期望；正常测试不读取其他本地 checkout，也不依赖网络。另检查四者 release trigger、Totem 对侧手列表以及拇指参数不变。

```sh
python3 -B -m unittest discover -s scripts -v
python3 -B scripts/validate_keymap.py
git diff --check
```

- 基线已有 10 个测试通过。
- RED：`Ran 13 tests in 0.057s`，`FAILED (failures=4)`；分别捕获 hml/hmr 的 `(230,175,350,'tap-preferred')` 和 hmsl/hmsr 的 `(220,175,140,'hold-preferred')` 与期望不符。
- GREEN：`Ran 13 tests in 0.055s`，`OK`。静态校验六层各 38 bindings，38 combos，无碰撞、无 errors，六层可达；`git diff --check` 通过。
- 测试只能证明配置对齐/防回归，不模拟 ZMK 事件时间线或实体打字。

## 实际编译与产物校验

旧 scratch `/home/johnny/.hermes/cache/scratch/totem-zmk-migration/west-work` 已不存在，故在新的隔离目录重新初始化依赖，未覆盖旧固件：

```sh
W=/home/johnny/.hermes/cache/scratch/totem-home-row-timing-fix/west-work
# 首次准备：mkdir -p "$W/home"; cp -R config "$W/config"
docker run --rm --user "$(id -u):$(id -g)" \
  -e HOME=/build/home -e TMPDIR=/build/home \
  -v "$W:/build" -w /build \
  zmkfirmware/zmk-build-arm@sha256:edb1c953438c6f720ddb79c3762f3972013b7fbbaf4fff3592fc869983e7afc5 \
  sh -c 'west init -l config && west update --fetch-opt=--filter=tree:0 && west zephyr-export && west build -p always -s zmk/app -d build-left -b seeeduino_xiao_ble -- -DZMK_CONFIG=/build/config -DSHIELD=totem_left && west build -p always -s zmk/app -d build-right -b seeeduino_xiao_ble -- -DZMK_CONFIG=/build/config -DSHIELD=totem_right'
```

已有初始化的工作区重编译时只执行两条 `west build -p always`；源码改动后先同步 config，不再次 `west init`。

容器及流水线退出码 **0**。ZMK v0.3.0：`edf5c0814fd3ea202e43aad2d68fd32e882a518c`；Zephyr：`dacab4875df72109b96cc8977547a0dc04875bcd`。

| 半边 | FLASH | RAM | UF2 bytes / blocks |
|---|---:|---:|---:|
| left | 224968 B | 53184 B | 450048 / 879 |
| right | 175168 B | 32572 B | 350720 / 685 |

逐文件核对 **13 个 config 文件**与实际构建输入字节一致，文件集合也相同；两半编译生成 `zephyr.dts` 中四种行为的 scalar、balanced、release trigger 均与预期一致。UF2 每个 512-byte block 校验 magic、编号、总数、payload 大小、nRF52840 family、连续地址；产物副本再次与编译原件逐字节核对。

产物根目录：`/home/johnny/workspace/totem-zmk-migration-artifacts/timing-fix/`

- `totem_left-v0.3.0-balanced.uf2`
  - SHA256 `be4927e2d968ae1bae3a5d14834dc7df2041178cb23fcbcff95bacc4f7426ffd`
- `totem_right-v0.3.0-balanced.uf2`
  - SHA256 `9bc2de14e9585c2fce3858274292b92df5b03cf189f500280cdd7fbaafa2ebac`
- `build.log`：完整依赖初始化及左右 pristine 编译输出。
- `tests-red.log`、`tests-green.log`：实际测试输出。
- `verification.json`、`verify_artifacts.py`：校验结果和脚本（脚本防覆盖固件，重复执行需先改输出目录）。
- `config-input/`、`source-charybdis-b224f12.keymap`、`totem_left.dts`、`totem_right.dts`：精确构建输入/来源/预处理结果快照。

右半 hash 与旧固件相同，并非没有重编译：split peripheral 不执行 central 的 hold-tap 行为；两半均完成 pristine 编译和输入核对。上游 warnings 仍有弃用的 `NRF_STORE_REBOOT_TYPE_GPREGRET`，及右半 `ZMK_USB=y` 因 peripheral 依赖降为 n；未为隐藏 warning 修改无关配置。

## 尚待硬件复测（不自动执行）

- [ ] 授权后分别烧录配套两半；确认当前层、宿主输出和配对正常，不自动 reset settings。
- [ ] 在纯文本环境以慢速、平时速度和快速滚键重复 `the then other this thing`，记录完整输入/输出及意外 Shift、漏字、重复字。
- [ ] 交替测试左 home-row Shift（T）配右手字母、右 home-row Shift（N）配左手字母，刻意按住/释放，确认 intentional Shift chords 能产生预期大写且不残留 Shift。
- [ ] 比较独立 Left Shift 与 home-row Shift；检查同手滚键、双手交替，以及连续词之间空闲后的表现。
- [ ] 检查 Ctrl/Alt/GUI chords、Space/Enter/Tab/Esc/Backspace 的 tap 与长按 layer，确认拇指体验未变。
- [ ] 如仍有误触，记录具体按下/释放顺序、复现词、连接方式和速度，再做单变量调整；不要把本次编译成功当作体验验收。

## 候选 PR 内容（未发布）

标题：`fix: align Totem home-row timings with confirmed local Charybdis`

- 按用户确认的本地 Charybdis `b224f1256565abd8a6b756cd93be8aeb432afe79` 对齐全部四个 home-row 行为，与前次 GitHub 参考 `b2da33d` 明确区分。
- 保留 Totem 对侧手位置、release triggers、拇指参数、全部 bindings/combos。
- 新增回归检查：改前 4 个预期失败，改后 13 tests OK；固定 digest 官方 Docker 的左右 pristine 编译成功，输入字节及 UF2 完整性已校验。
- 硬件打字/Shift chords 尚待复测；没有烧录，不声称用户打字问题已解决。

回滚（仅在确认没有后续用户修改时）：`git restore --source=ab21da4463c03279e3ef953faac534a26d322b98 -- config/totem.keymap scripts/test_validate_keymap.py`。新增本报告如不保留可单独处理；不要运行 `git clean` 或删除用户缓存。后续 commit/PR 只暂存精确命名的源码、测试和报告，不包含 `__pycache__` 或固件。
