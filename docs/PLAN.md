# Minecraft 中英双语 Mod 开发计划（PLAN）

> 项目：`minecraft-bilin`
> 目标：为 Minecraft Java Edition 制作「English / 中文」双语同屏显示资源包，无需任何代码修改
> 创建日期：2026-08-08

## 1. 项目定位与核心理念

### 1.1 为什么做

复刻 stardew-bilin 的成功模式到 Minecraft：玩家在游戏内同时看到「英文原文 / 中文翻译」，在游玩中学习语言，且**零代码修改**（纯资源包，无 Fabric/Forge 依赖）。

### 1.2 架构哲学对照

| 维度 | stardew-bilin | minecraft-bilin |
|---|---|---|
| 修改方式 | Content Patcher `EditData` 资产补丁 | 纯资源包：自定义语言文件 `lang/*.json` |
| 数据来源 | AssetExporter mod 导出 XNB 资产 | 官方 client.jar 解包（Mojang API 下载） |
| 模式切换 | GMCM 配置 + CP `When` 条件 | 游戏设置 → 语言菜单选择自定义语言 |
| 字体问题 | FNA 渲染 bug + 字体合并（大坑） | **无**：MC 默认字体自带 GNU Unifont CJK 覆盖 |
| 占位符 | `{0}` `{1}`（显示冗余，不崩溃） | `%s` `%1$s`（Java format，**数量不匹配会崩溃**） |
| 工程形态 | Python builder + pytest + CI | 同左（复用已验证的模式） |

### 1.3 核心卖点

- **纯资源包**：`.zip` 放入 `resourcepacks/` 文件夹即可，游戏内语言菜单选择「English+中文」生效
- **无 mod 加载器**：不依赖 Fabric/Forge，任何 Java 版玩家可用
- **官方数据源**：翻译数据来自官方 client.jar，权威且与版本严格对应
- **工程可信**：占位符平衡检查 + 单元测试 + CI，杜绝崩溃类风险

## 2. 已确认的关键决策（2026-08-08）

| # | 决策 | 选项 | 理由 |
|---|---|---|---|
| 1 | 方案形态 | **纯资源包** | 零代码，与 stardew 哲学一致，用户面最广 |
| 2 | 目标版本 | **最新稳定版**（当前 26.2） | pack.mcmeta 用 min/max_format 声明范围，语言文件格式跨版本稳定 |
| 3 | 语言对范围 | **先 en:zh** | MVP 验证后再扩展多对（DEFAULT_PAIRS 模式） |
| 4 | 翻译数据源 | **官方 jar 解包** | Mojang API 下载 client.jar，`assets/minecraft/lang/*.json` 权威 |
| 5 | 占位符不一致处理 | **安全降级** | 两侧占位符数量不等时该 key 保持单语，杜绝崩溃 |

## 3. Phase 规划

### Phase 0：数据源验证

| # | 事项 | 状态 |
|---|---|---|
| 0.1 | 通过 Mojang API（piston-meta）获取 26.2 版本清单与 client.jar URL | ✅ |
| 0.2 | 获取 en_us / zh_cn 语言文件，确认结构（26.2 起语言经 assetIndex CDN 分发，en_us 在 jar 内）| ✅ |
| 0.3 | 统计占位符分布（`%s` / `%1$s` / `%d` / `%%` 各占多少 key）：8123 keys，1038 含占位符，全部 `%s` 类，不平衡 0 | ✅ |
| 0.4 | 确认 26.2 的 pack_format / min_format / max_format 数值（默认 42，可 --min-format 覆盖）| ⚠️ 待版本数据确认 |
| 0.5 | 产出 `_export/manifest.json`（mcVersion / downloadedAt / sha1）| ✅ |

### Phase 1：MVP（en:zh 资源包）

| # | 事项 | 状态 |
|---|---|---|
| 1.1 | `placeholder.py`：`%s`/`%1$s`/`%d`/`%%` 解析、计数、显式索引重写、平衡检查 | ✅ |
| 1.2 | `bilingualizer.py`：EN/ZH → 双语值（短文本 `EN / 中文`、长文本 `EN\n中文`，分隔符自动避让冲突）| ✅ |
| 1.3 | `build_pack.py`：生成 pack.mcmeta（注册自定义语言 `en_zh`）+ `lang/en_zh.json`（8121/8123 keys 双语化）| ✅ |
| 1.4 | 手动验证：游戏内语言菜单出现「English+中文」，UI/物品/聊天双语显示 | 待办（需游戏内）|

### Phase 2：工程加固

| # | 事项 | 状态 |
|---|---|---|
| 2.1 | `verify.py`：占位符平衡、key 覆盖率、§ 码完整性、JSON 合法、manifest 新鲜度 | ✅ |
| 2.2 | pytest 单测（placeholder 各语法分支、降级策略、双语格式、build 结构）46 项 | ✅ |
| 2.3 | CI：`.github/workflows/ci.yml`（fetch → build → verify）+ `release.yml`（tag 触发发布 zip） | ✅ |
| 2.4 | `--minify` 输出压缩 + 版本号管理 | ⏳ minify ✅ / 版本号待 tag 流程 |

### Phase 3：扩展

| # | 事项 | 状态 |
|---|---|---|
| 3.1 | 多语言对：DEFAULT_PAIRS 单一配置源（ja:zh, ko:zh, en:ja, de:en, fr:en...） | 待办 |
| 3.2 | GUI 例外名单：固定宽度按钮/标题保持单语（复刻 stardew `SINGLE_LANG_KEYS` 模式） | 待办 |
| 3.3 | 可选 CJK 字体优化：`ttf` provider 附带美观中文字体（默认 Unifont 像素风） | 待办 |
| 3.4 | 发布渠道：Modrinth（资源包分类）+ GitHub Release | 待办 |

## 4. 里程碑

- **M1**：Phase 0+1 完成 → 首个 en:zh 资源包可手动安装使用
- **M2**：Phase 2 完成 → CI 自动化，发布流程闭环
- **M3**：Phase 3 完成 → 多语言对 + 发布到 Modrinth

## 5. 风险与对策

| 风险 | 影响 | 对策 |
|---|---|---|
| 占位符数量不匹配导致崩溃 | 高 | 显式索引重写 + 平衡检查 + 降级单语 + 单测覆盖 |
| MC 大版本更新（每半年） | 中 | manifest 版本追踪 + fetch_jar 重新导出流程 |
| 游戏内某些文本不走 lang 文件（硬编码） | 低 | 文档化已知限制（见 tech-doc） |
| GUI 文本溢出 | 中 | Phase 3 例外名单 + 长文本换行 |
