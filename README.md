# Minecraft 双语资源包（English / 中文）

在 Minecraft Java 版中**同时显示英文原文和中文翻译**的纯资源包。玩游戏的同时学英语，无需安装任何 Mod、无需代码修改。

```
主菜单：      Game Menu / 游戏菜单
物品名：      Diamond / 钻石
聊天消息：    Saved screenshot as xxx.png / 已将截图保存为 xxx.png
世界名：      New World / 新的世界
```

## 效果预览

![开始界面](images/开始界面.png)

![背包界面](images/背包.png)

## 玩家使用方法（不用懂任何技术）

1. **下载**：从 [Releases](https://github.com/QingGo/minecraft-bilin/releases) 页面下载最新版 `minecraft-bilin-v0.1.0.zip`（不要解压，直接使用 zip）。
2. **放入资源包文件夹**：打开文件资源管理器，在地址栏输入 `%APPDATA%\.minecraft\resourcepacks` 回车，把下载的 zip 文件**原样**放进去（不删除文件夹里的其他文件）。

   > 提示：如果提示路径不存在，说明你还没用官方启动器玩过这个版本——先启动一次游戏再关闭，文件夹会自动创建；或者手动新建一个名为 `resourcepacks` 的文件夹（注意拼写）。
3. **启用资源包**：打开 Minecraft → 选项 → 资源包… → 在左侧「可用」列表找到 `minecraft-bilin` → 点击 ▶ 按钮移到右侧「已选用」列表 → 完成。
4. **切换双语语言**：选项 → 语言… → 在列表中选择 **English+中文** → 完成。

之后游戏内所有界面、物品、聊天、进度都会以「英文 / 中文」双语显示。

> 想恢复单语：语言菜单中改回 English 或简体中文即可，删除资源包文件即完全卸载。

## 适合谁

- 想边玩边学英语的玩家
- 想对照中英文本的汉化包玩家
- 英语学习者（物品名、UI 提示、成就文案都是很好的单词来源）

## 支持范围

| 项目 | 说明 |
|---|---|
| 游戏版本 | Minecraft Java Edition 26.2（pack 格式 17–88，较新版本通常也可用） |
| 覆盖内容 | 8121 条翻译键（官方 en_us/zh_cn 全部可双语化文本） |
| 未覆盖 | 2 条官方 zh_cn 缺失翻译的文本（自动回退英文，不影响使用） |
| 中文显示 | 游戏内置 Unifont 字体，无需安装中文字体 |

## 特性与安全

- **纯资源包**：零 Mod 依赖，任何启动器都能用
- **官方数据源**：翻译数据直接来自 Mojang 官方语言文件，与版本严格对应
- **占位符安全**：含变量（如玩家名、数量）的文本经显式索引重写，双语化不会导致崩溃；不平衡的条目自动保持单语
- **完整验证**：构建产物经占位符平衡、§ 格式码、JSON 合法性等 8 项检查 + 46 项单元测试，并在真实游戏内验证

## 开发者

### 环境

- Python 3.10+，推荐用 [uv](https://docs.astral.sh/uv/) 管理：`uv sync`

### 常用命令

```bash
uv run pytest tests/ -q              # 单元测试
uv run python src/fetch_jar.py       # 拉取最新版官方 en_us/zh_cn 语言数据到 _export/
uv run python src/build_pack.py --minify   # 构建资源包到 output/
uv run python src/verify.py --pack   # 验证构建产物
```

发布新版本：打 tag `vX.Y.Z` 推送即可，CI 会自动拉取最新官方数据 → 构建 → 验证 → 打包 zip 并发布到 GitHub Releases。

### 目录结构

```
docs/           设计文档（PLAN / tech-doc / research / VERIFY）
src/
  fetch_jar.py      官方语言数据获取（资产索引 CDN + client.jar 双源）
  placeholder.py    占位符解析/显式索引重写/平衡检查（核心）
  bilingualizer.py  双语值生成（短文本同行 / 长文本换行）
  build_pack.py     资源包生成（pack.mcmeta + lang/en_zh.json）
  verify.py         全量验证
tests/          pytest 单元测试
_export/        官方语言数据（en_us / zh_cn / manifest）
output/         生成的资源包（git 忽略，由 CI 构建）
```

### 已知限制

- 个别由游戏代码硬编码的文本不走翻译文件，无法覆盖
- 服务器（插件）直接下发的已翻译文本无法再处理
- 默认中文字形为像素风 Unifont，如需更美观的字体可自行给资源包添加字体文件
