# Minecraft 双语 Mod 架构设计（tech-doc.md）

> 项目：`minecraft-bilin`
> 架构基线：复用 stardew-biling-mod 已验证的「Python builder + pytest + CI」工程模式

## 1. 目录结构

```
minecraft-bilin/
├── docs/                     # 本方案文档（PLAN / research / tech-doc / VERIFY）
├── src/
│   ├── fetch_jar.py          # Phase 0：Mojang API 下载 client.jar + 解包 lang 文件
│   ├── placeholder.py        # 占位符解析/计数/显式索引重写/平衡检查（核心难点）
│   ├── bilingualizer.py      # EN/ZH → 双语值
│   ├── build_pack.py         # 生成资源包（pack.mcmeta + lang/en_zh.json）
│   └── verify.py             # 全量验证（见 VERIFY.md）
├── tests/                    # pytest 单测
├── _export/                  # 解包数据（en_us.json / zh_cn.json / manifest.json）
├── output/                   # 生成的资源包（目录 + zip）
└── .github/workflows/
    ├── ci.yml                # push/PR：fetch → build → verify
    └── release.yml           # tag：构建发布 zip + GitHub Release
```

## 2. 模块设计

### 2.1 fetch_jar.py（数据源）

```python
def get_latest_release() -> str            # 读 version_manifest_v2.json → latest.release
def get_asset_index(version) -> dict       # 读 version.json → assetIndex（26.2 起语言走 CDN）
def lang_download_url(index, lang) -> str  # 资源 CDN URL（sha1 校验）
def download_and_extract_langs(version)    # 资产索引优先 + client.jar 回退（en_us）→ _export/
def write_manifest(version, sha1s)         # 写 _export/manifest.json
```

- 版本 pin：`--version 26.2`（默认 latest release）
- 26.2 起只有 en_us 在 jar 内，其余语言（zh_cn 等）经 assetIndex 从 `resources.download.minecraft.net` 获取（sha1 校验）
- 只提取需要的语言对（如 en_us + zh_cn），避免全量下载
- manifest 记录 `mcVersion` / `downloadedAt` / `assetIndexUrl` / `langSha1s`，供 verify 检查新鲜度

### 2.2 placeholder.py（核心难点）

```python
class PlaceholderInfo:
    count: int                      # 占位符数量
    kinds: list[str]                # 各占位符格式（'s' / 'd' / 'f' 等）

def parse_placeholders(text) -> PlaceholderInfo    # 识别 %s %1$s %d %f %%
def rewrite_indexed(text) -> str                   # 全部转显式索引 %1$s %2$s ...
def is_balanced(en, zh) -> bool                    # N == M 且格式种类兼容
```

**关键规则**：
1. 解析时跳过 `%%`（字面百分号），不参与计数
2. `%s` / `%1$s` 显式索引化后按 EN 侧顺序编号 `%1$s..%N$s`
3. ZH 侧同样编号，映射到同一组参数（EN 传参个数 = N）
4. EN/ZH 占位符数量不等 → `is_balanced` 返回 False → 调用方降级单语
5. 显式索引在两侧可重复引用同一索引（Java 允许），这是安全性的根基

### 2.3 bilingualizer.py

```python
def bilingualize(en: str, zh: str) -> str
def bilingualize_safe(en: str, zh: str) -> str    # 占位符不平衡时返回 en（降级）
```

- 格式决策：
  - 短文本（含 `%s` 或长度 < 40）：`"EN / 中文"` 同行
  - 长文本（物品描述、进度等）：`"EN\n中文"` 换行
  - 分隔符常量 `BILINGUAL_SEP = " / "`、`LINE_SEP = "\n"`
- § 格式码：拼接前确认两侧 § 码完整（不切断 `§X` 对）；降级时整段保留 EN
- 空值处理：ZH 缺失该 key → 单语 EN；EN 缺失 → 跳过该 key（交给默认回退）

### 2.4 build_pack.py

```python
def build_pack(langs: dict, pair: str, version: str) -> None
```

生成到 `output/`：

```
output/
├── pack.mcmeta              # min/max_format + language.en_zh 注册
├── pack.png                 # 可选图标
└── assets/minecraft/lang/
    └── en_zh.json           # 全部双语值（仅含可双语化的 key）
```

- `en_zh.json` 只写双语化的 key；其余 key 不写入 → 游戏回退默认语言
- `--minify`：紧凑 JSON 输出（无缩进）
- 多语言对（Phase 3）：每对生成一个 `lang/<code1>_<code2>.json`，pack.mcmeta 注册多个语言

### 2.5 verify.py

详见 VERIFY.md。

## 3. 构建流程

```
fetch_jar.py (Phase 0，手动/CI)          verify: manifest 新鲜度
       ↓
placeholder.py + bilingualizer.py        verify: 占位符平衡 / § 码
       ↓
build_pack.py                            verify: JSON 合法 / key 覆盖
       ↓
output/ 资源包 zip                        CI 发布
```

- CI（ci.yml）：`python -m pytest` + `python src/build_pack.py` + `python src/verify.py`
- 发布（release.yml）：tag `vX.Y.Z` → 构建 → GitHub Release 附件；UpdateKeys 指向 Modrinth（Phase 3.4）

## 4. 已知限制（文档化）

1. **占位符不平衡的 key 保持单语** — 安全优先，估计占比很小（Phase 0.3 统计后量化）
2. **硬编码文本** — 少数游戏内文本由 Java 代码直接拼字符串，不走 lang 文件，无法覆盖
3. **服务端发送的已翻译文本** — 部分服务器插件直接下发翻译结果，客户端无法再处理
4. **GUI 溢出** — 固定宽度按钮/标题在双语下可能截断，Phase 3 例外名单
5. **Unifont 字形** — 默认 CJK 为像素风，可选字体优化（ttf provider）

## 5. 决策记录（ADR）

| ADR | 决策 | 理由 |
|---|---|---|
| 001 | 纯资源包而非 Fabric mod | 零代码、无 loader 依赖、与 stardew 哲学一致 |
| 002 | 官方 jar 解包而非 Crowdin 镜像 | 与游戏版本严格对应、权威、可离线 |
| 003 | 占位符显式索引化 + 不平衡降级 | Java format 崩溃风险优先规避 |
| 004 | 目标最新稳定版 + min/max_format | 语言格式稳定，版本范围声明即可 |
| 005 | 先 en:zh 单对起步 | MVP 快速闭环，再扩展 DEFAULT_PAIRS |
