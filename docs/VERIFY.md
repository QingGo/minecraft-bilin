# Minecraft 双语 Mod 验证策略（VERIFY.md）

> 目标：与 stardew-biling-mod 同等可信度——单测全覆盖 + verify 脚本 + CI 强制

## 1. 单元测试（pytest）

### 1.1 placeholder.py（核心，占比最高）

| 测试 | 场景 | 断言 |
|---|---|---|
| parse 顺序占位符 | `"Hello %s"` | count=1, kinds=['s'] |
| parse 显式索引 | `"%1$s x%2$d"` | count=2, kinds=['s','d'] |
| parse 混合 | `"A %s B %1$s C %d"` | count=3 |
| parse 字面百分号 | `"100%% sure"` | count=0（`%%` 跳过） |
| parse 连续占位符 | `"%s%s"` | count=2 |
| rewrite 顺序→显式 | `"Hello %s"` | → `"Hello %1$s"` |
| rewrite 多参数 | `"%s x%d"` | → `"%1$s x%2$d"` |
| rewrite 已显式 | `"%2$s"` | 保持 `%2$s` |
| rewrite 保留 %% | `"100%% %s"` | → `"100%% %1$s"` |
| is_balanced 相等 | `(2, 2)` | True |
| is_balanced 不等 | `(2, 1)` `(1, 2)` | False |
| is_balanced 格式不符 | EN `%s` / ZH `%d` | False |

### 1.2 bilingualizer.py

| 测试 | 场景 | 断言 |
|---|---|---|
| 短文本同行 | `("Hello", "你好")` | `"Hello / 你好"` |
| 长文本换行 | `("Long description...", "长描述...")` | `"Long...\n长描述..."` |
| 占位符双语 | `("Hi %s", "你好 %s")` | `"Hi %1$s / 你好 %1$s"` |
| 不平衡降级 | `("A %s B %s", "只有 %s")` | 返回 EN 原文 |
| § 码保留 | `("§aGreen", "§a绿色")` | `"§aGreen / §a绿色"` |
| ZH 缺失 key | `("Only EN", "")` | `"Only EN"` |
| EN 缺失 key | `("", "只有中文")` | 不输出该 key（回退） |

### 1.3 build_pack.py

| 测试 | 场景 | 断言 |
|---|---|---|
| pack.mcmeta 结构 | build 后 | language.en_zh 注册正确、min/max_format 存在 |
| lang 文件内容 | build 后 | 仅含双语 key、JSON 合法、UTF-8 无 BOM |
| --minify | build 后 | 输出为紧凑 JSON |
| 多对扩展（Phase 3）| 两对语言 | 生成两个 lang 文件、注册两个语言 |

## 2. verify.py 检查项（--pack / --export 模式）

| # | 检查 | 失败级别 |
|---|---|---|
| 1 | **占位符平衡**：所有双语值两侧 `%` 参数计数一致（不含 `%%`） | FAIL |
| 2 | **§ 码完整性**：双语值中 § 码不切断（`§` 后必有有效码位） | FAIL |
| 3 | **JSON 合法**：pack.mcmeta / lang 文件均可解析 | FAIL |
| 4 | **key 覆盖率**：en_zh.json 键数 vs en_us 键数（记录未覆盖数，允许回退） | WARN |
| 5 | **空值**：无 `""` 或 `" / "` 空双语 | FAIL |
| 6 | **manifest 新鲜度**：mcVersion 与本地/CI 目标版本一致 | WARN |
| 7 | **minify 一致性**：--minify 产物可重建（diff 稳定） | WARN |
| 8 | **分隔符一致性**：无遗漏 `" / "` 或 `\n` 的 key | FAIL |

## 3. CI 设计

### 3.1 ci.yml（push / PR）

```
1. setup-python 3.11
2. pip install pytest
3. python -m pytest tests/ -q
4. python src/build_pack.py --minify        # 用测试数据或缓存 export
5. python src/verify.py --pack
```

- 注：CI 不下载 jar（大文件），使用提交的 `_export/` 数据；新鲜度检查触发 WARN 提示重新导出

### 3.2 release.yml（tag vX.Y.Z）

```
1. 完整流程：fetch_jar（最新稳定版）→ build（--minify）→ verify（全量）
2. 打包 output/ → zip
3. GitHub Release 附件
```

- 版本号：与 manifest.json 同步；UpdateKeys: `Modrinth:<id>`（Phase 3.4 后启用）

## 4. 手工验收清单（游戏内）

| # | 场景 | 预期 |
|---|---|---|
| 1 | 语言菜单出现「English+中文」 | 选择后生效 |
| 2 | 主菜单按钮/标题 | 双语显示，无溢出 |
| 3 | 物品名 + 物品描述 | 双语（描述换行） |
| 4 | 聊天含玩家名（`%s`）| 两侧都显示玩家名，不崩溃 |
| 5 | 进度/成就标题 | 双语 |
| 6 | 统计数字（`%d`）| 双语，数字正确 |
| 7 | 含 § 码文本 | 颜色正确 |
| 8 | 告示牌/书（玩家输入）| 不受影响 |
