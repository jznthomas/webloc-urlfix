# 链匣（weblocurlfix）

- **产品名**：链匣
- **包名 / CLI**：`weblocurlfix` 0.1.0
- **建议仓库名**：`webloc-urlfix`（**仅为建议**；本说明撰写时尚未建仓、未推送、未宣布上线）

本机命令行小工具：预览 `.webloc` / `.url` 中的 URL，并在两种格式间转换。默认离线、默认不覆盖、默认不删除源文件、不默认打开浏览器。

许可：MIT License，详见仓库根目录 [`LICENSE`](LICENSE)。Copyright (c) 2026 江展能。第三方依赖说明见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。

## 为何有用

跨平台互传网站快捷方式时，内容往往只是一个 URL，但容器格式不同：macOS / Safari 常见 `.webloc`（Apple property list，可为 XML 或 binary），Windows 原生认 `.url`（`[InternetShortcut]` 文本）。只改扩展名并不能完成格式转换；把文件上传到在线 decoder 可能把私密或带鉴权的链接暴露给第三方。

链匣面向「**先预览 URL，再写出对端格式，默认不覆盖、默认不删除、不上传**」的本机路径，运行时仅依赖 Python 标准库。

## 要求

- Python **3.13+**
- **运行时无第三方依赖**（仅标准库：`plistlib` / `argparse` / `pathlib` / `configparser` 等）
- 测试可选：pytest（见 `requirements-dev.txt` / `pyproject.toml` 的 optional-dependencies）

## 准备

```bash
cd /path/to/webloc-urlfix   # 仓库根目录（克隆或解压后）
python3 -m venv venv
# 运行不需要 pip 安装第三方；若跑测试：
./venv/bin/pip install -r requirements-dev.txt
```

也可在已激活的 Python 3.13+ 环境中直接使用 `python -m weblocurlfix`（无需安装第三方包）。

## 用法

```bash
python -m weblocurlfix show      <file.webloc|file.url>
python -m weblocurlfix list [-r] <directory>
python -m weblocurlfix to-url [--dry-run] [-o OUT] <file.webloc>
python -m weblocurlfix to-webloc [--dry-run] [-o OUT] <file.url>
```

| 子命令 | 行为 |
| --- | --- |
| `show` | 打印 URL 与源格式（`xml-plist` / `binary-plist` / `internet-shortcut`） |
| `list` | 列出目录内快捷方式；任一条目失败则标明失败并继续列举，整体非零退出 |
| `to-url` | 写出 Windows `.url`；`--dry-run` 只预览 |
| `to-webloc` | 写出 **XML** `.webloc`（不写 binary plist）；`--dry-run` 只预览 |

默认输出：源文件同目录、同主文件名、改扩展名。目标已存在则拒绝覆盖。可用 `-o` 指定输出路径，但不得等于源路径。

示例：

```bash
python -m weblocurlfix show examples/sample_xml.webloc
python -m weblocurlfix list examples/
python -m weblocurlfix to-url --dry-run examples/sample_xml.webloc
python -m weblocurlfix to-webloc --dry-run examples/sample.url
```

## 虚构演示样例

`examples/` 目录含三份自行构造的虚构快捷方式（另有 `examples/README.md` 说明）。演示 URL 仅为虚构保留名（如 `https://example.com/`），不是真实业务链接。

- `examples/sample.url`：Windows Internet Shortcut
- `examples/sample_xml.webloc`：XML plist
- `examples/sample_binary.webloc`：binary plist

## 测试

在仓库根目录：

```bash
python -m pytest tests/ -v
```

若使用本地虚拟环境：

```bash
./venv/bin/python -m pytest tests/ -v
```

验收用虚构夹具由 `tests/make_fixtures.py` 在测试会话开始时自动生成到 `tests/fixtures/`，不含真实业务资料。

## 使用口径与安全默认（请先阅读）

以下口径与首期质检保留意见一致，使用前请知悉：

1. **首期不读取或重建真实 HFS 资源叉。** 无法解析的 `.webloc`（含空文件、损坏、缺 URL、资源叉式/无法解析的数据叉）会**非零退出**，不会假装成功。
2. **默认不覆盖、不删源、不上传、不默认打开浏览器。** 无 `--force`；写出后源文件仍保留。
3. **`-o` 仅接受非穿越相对路径；绝对路径一律拒绝。** 请使用相对路径，或省略 `-o` 以采用默认同目录、同主文件名输出。
4. **`list` 遇失败会标明失败，仍列出可解析条目，整体非零退出。** 不会无痕迹跳过失败项。
5. **`to-webloc` 只写 XML plist**，不写 binary plist。
6. **演示与夹具仅使用虚构 URL**（如 `https://example.com/`），请勿把真实业务链接写进公开树。
7. **本工具不是标准合规认证**，也不替代操作系统或浏览器对快捷方式的官方处理。

## 首期不做

- Linux `.desktop`
- Windows 文件关联 / 托盘打开器
- 图形界面 / Finder Quick Action
- `.webarchive`、浏览器书签 HTML 导入导出
- 目录监视、自动删源、`--force` 覆盖
- 把 URL 直接拉起浏览器、托管服务
- 读取或重建 HFS 资源叉

## 许可与第三方

- 产品许可：MIT License，见仓库根目录 [`LICENSE`](LICENSE)。Copyright (c) 2026 江展能。
- 第三方依赖与测试依赖说明：见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。运行时无第三方依赖。
