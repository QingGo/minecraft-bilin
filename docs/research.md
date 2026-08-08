# Minecraft 双语 Mod 技术调研（research.md）

> 调研日期：2026-08-08
> 目标：验证「纯资源包 + 自定义语言」方案的每一项关键技术事实

## 1. 数据源：官方 client.jar

### 1.1 Mojang 版本 API

- 版本清单：`https://piston-meta.mojang.com/mc/game/version_manifest_v2.json`
  - 结构：`{"latest": {"release": "26.2", "snapshot": "26.3-snapshot-7"}, "versions": [...]}`
  - 每个版本条目含 `id`（如 `26.2`）、`type`（release/snapshot）、`url`（指向该版本的 version.json）
- 版本详情：`version.json` 的 `downloads.client.url` 指向 **client.jar**
- **已验证**（2026-08-08）：最新稳定版为 **26.2**

### 1.2 语言文件来源（26.2 实测）

- **26.2 起语言文件分裂分发**（Phase 0 实测发现）：
  - `en_us`（及 `deprecated.json`）仍内置在 client.jar：`assets/minecraft/lang/`
  - 其余全部语言（含 `zh_cn`，共 142 种）通过 `version.json → assetIndex` 指向的资源 CDN 分发：
    `https://resources.download.minecraft.net/<sha1前2位>/<sha1>`（sha1 校验，实测通过）
- 语言文件格式：JSON 对象 `{"翻译键": "翻译文本"}`
- `fetch_jar.py` 实现双源回退：优先资产索引，缺失语言（en_us）从 client.jar 解包
- **关键优势**：官方数据权威，与游戏版本严格对应（仅需 assetIndex，无需下载整个 jar）

### 1.3 版本追踪

- 产出 `_export/manifest.json`：`{"mcVersion": "26.2", "downloadedAt": "...", "jarSha1": "..."}`
- MC 大版本更新后重新执行 fetch_jar 即可（流程见 tech-doc）

## 2. 资源包语言机制（已通过 Minecraft Wiki 验证）

### 2.1 自定义语言注册

`pack.mcmeta` 支持 `language` 字段注册**新语言**，出现在游戏语言菜单：

```json
{
  "pack": {
    "pack_format": 42,
    "description": "Bilingual EN+ZH"
  },
  "language": {
    "en_zh": {
      "name": "English+中文",
      "region": "Bilingual",
      "bidirectional": false
    }
  }
}
```

- 语言代码 `en_zh` 对应 `assets/minecraft/lang/en_zh.json`
- 玩家在 设置 → 语言 选择后，所有翻译键从该语言文件读取
- 未覆盖的 key 回退到低优先级 pack（默认资源包 = en_us）

### 2.2 pack 格式版本体系（26.2 游戏内实测 + client.jar 反编译确认）

- **26.2 自身资源包格式 = 88.0**（`SharedConstants.RESOURCE_PACK_FORMAT_MAJOR = 88`）；`lastPreMinorVersion = 64`（"17 到 64" 仅为旧格式区间）
- `pack.mcmeta` 字段规则（反编译 `PackFormat.validate` 推导）：
  - 声明范围含旧格式（`min_format <= 64`）时：必须同时提供 `min_format` / `max_format` / `supported_formats` / `pack_format` 四个字段
  - `pack_format` 必须在声明范围内且 ≥ 15（本包取 `max_format`）
  - 纯新格式（min > 64）时 `supported_formats` 反而被弃用报错
- 正确写法（本仓库默认值）：`min_format: 17, max_format: 88, supported_formats: [17, 88], pack_format: 88`
- 语言文件本身（`lang/*.json` JSON 键值对）格式自 1.13 起稳定

### 2.3 文本渲染路径

- 游戏内绝大多数文本是「翻译组件」（translatable text component）→ 客户端按所选语言解析 → **资源包语言文件直接生效**
- 含物品名/玩家名注入的场景通过 `with` 参数 + 占位符实现

## 3. 占位符机制（核心难点）

### 3.1 Java String.format 语法

MC 翻译值使用 Java 格式化语法：

| 语法 | 含义 | 示例 |
|---|---|---|
| `%s` | 顺序参数（隐式索引） | `"Hello %s"` |
| `%1$s` | 显式索引参数 | `"Item: %1$s x%2$d"` |
| `%d` `%f` | 数字/浮点 | `"%d blocks"` |
| `%%` | 字面百分号 | `"100%% sure"` |

### 3.2 崩溃风险

**若双语化写成 `"Hello %s / 你好 %s"`**：Java 顺序消费 2 个参数，但游戏代码只传 1 个（按英文原文的占位符数传参）→ `MissingFormatArgumentException` **崩溃**。

### 3.3 解决方案：显式索引重写

将两侧占位符全部重写为**显式索引**，同一参数引用两次：

```
EN: "Hello %s"          →  "Hello %1$s"
ZH: "你好 %s"           →  "你好 %1$s"
双语: "Hello %1$s / 你好 %1$s"    ← 运行时传 1 个参数，两侧各显示一次，安全
```

### 3.4 降级策略（已确认）

- 解析 EN 侧占位符数量 N、ZH 侧数量 M
- **N == M**：显式索引化后双语化（按 EN 侧参数顺序编号，ZH 侧映射到相同编号）
- **N != M**：该 key 降级为**单语**（保留 EN 原文），杜绝崩溃
- 特殊字符：`%%` 在两侧都必须保留字面双百分号

## 4. 字体（最大简化）

- **已验证**：MC 默认字体链包含 **GNU Unifont fallback**（Unifont 16.0.01 覆盖 CJK 字形）→ 中文开箱即用
- 与 stardew 的 FNA 渲染 bug / SpriteFont 合并相比，**完全不需要字体工程**
- 已知代价：Unifont 为 8px 像素风字形，美观度一般 → Phase 3.3 可选用 `ttf` provider 附带美观字体（如 Noto Sans SC），`ttf` provider 1.20.5+ 支持

## 5. 其他技术事实

### 5.1 格式码 §

- MC 文本可含 `§` 颜色/格式码（`§a` 绿色、`§r` 重置等）
- 双语化时需保留：拼接到双语字符串后，§ 码必须完整（不切断 `§X` 序列）

### 5.2 GUI 布局

- 按钮/标题等 GUI 元素宽度固定，双语文本可能溢出（同 stardew 选档界面问题）
- 对策：短文本同行 ` / `、长文本 `\n` 换行、Phase 3 例外名单

### 5.3 文本换行

- 翻译值原生支持 `\n` 换行（JSON 中 `\n` 转义）
- 长描述类文本（物品 lore、进度标题）用换行分隔两语言更美观

### 5.4 玩家输入/服务端文本

- 玩家输入（聊天、告示牌、书）不走翻译 → 天然不受影响
- 服务端发送的已翻译文本（部分插件）不可控 → 文档化限制

## 6. 发布渠道

- **Modrinth**：资源包分类（`https://modrinth.com/resourcepacks`），UpdateKeys 对应格式 `Modrinth:<id>`
- **CurseForge**：资源包分类可选
- GitHub Release：与 stardew 相同模式，tag 触发自动构建发布

## 7. 调研结论

| 结论 | 说明 |
|---|---|
| 方案可行 | 纯资源包 + 自定义语言即可实现双语，机制官方支持 |
| 复杂度远低于 stardew | 无字体工程、无导出 mod、无游戏内配置系统 |
| 唯一硬难点 | `%s` 占位符平衡（崩溃风险），必须显式索引化 + 降级 + 测试 |
| 发布路径清晰 | Modrinth 资源包 + GitHub Release |
