"""生成虚构测试/演示夹具（仅 example.com 等保留名 URL）。

「资源叉式无法解析」说明（总管已裁定）：
本机为 Linux，不真实创建 HFS 资源叉。用数据叉无法解析为 plist 的自造文件
（空文件、非 plist 字节、类 AppleDouble 头 00 05 16 07）覆盖；按解析失败处理。
首期不读取或重建资源叉。
"""

from __future__ import annotations

import plistlib
from pathlib import Path

FIXTURE_URL = "https://example.com/"
FIXTURE_URL_ALT = "https://example.org/path?q=1"


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def fixtures_dir() -> Path:
    return Path(__file__).resolve().parent / "fixtures"


def examples_dir() -> Path:
    return repo_root() / "examples"


def write_xml_webloc(path: Path, url: str = FIXTURE_URL) -> None:
    data = plistlib.dumps({"URL": url}, fmt=plistlib.FMT_XML, sort_keys=False)
    path.write_bytes(data)


def write_binary_webloc(path: Path, url: str = FIXTURE_URL) -> None:
    data = plistlib.dumps({"URL": url}, fmt=plistlib.FMT_BINARY, sort_keys=False)
    path.write_bytes(data)


def write_url_file(path: Path, url: str = FIXTURE_URL) -> None:
    path.write_text(f"[InternetShortcut]\nURL={url}\n", encoding="utf-8", newline="\n")


def write_url_with_percent(path: Path) -> None:
    # 含 % 以验证 configparser interpolation=None
    write_url_file(path, "https://example.com/q?a=%2F%20b")


def write_missing_url_key_webloc(path: Path) -> None:
    data = plistlib.dumps({"Title": "no-url"}, fmt=plistlib.FMT_XML, sort_keys=False)
    path.write_bytes(data)


def write_corrupt_webloc(path: Path) -> None:
    path.write_bytes(b"not-a-plist<<<>>>")


def write_empty(path: Path) -> None:
    path.write_bytes(b"")


def write_appledouble_like(path: Path) -> None:
    # 类 AppleDouble 魔数头，后接填充；无法作为 plist 解析
    path.write_bytes(bytes([0x00, 0x05, 0x16, 0x07]) + b"\x00" * 28 + b"garbage-not-plist")


def generate_all(target: Path | None = None) -> Path:
    d = target if target is not None else fixtures_dir()
    d.mkdir(parents=True, exist_ok=True)

    write_xml_webloc(d / "sample_xml.webloc", FIXTURE_URL)
    write_binary_webloc(d / "sample_binary.webloc", FIXTURE_URL)
    write_url_file(d / "sample.url", FIXTURE_URL)
    write_url_with_percent(d / "sample_percent.url")
    write_missing_url_key_webloc(d / "missing_url_key.webloc")
    write_corrupt_webloc(d / "corrupt.webloc")
    write_empty(d / "empty.webloc")
    write_appledouble_like(d / "resource_fork_like.webloc")
    # 另写一份缺 URL 的 .url
    (d / "missing_url_key.url").write_text(
        "[InternetShortcut]\nIconFile=foo\n", encoding="utf-8", newline="\n"
    )
    return d


def sync_examples() -> None:
    ex = examples_dir()
    ex.mkdir(parents=True, exist_ok=True)
    write_xml_webloc(ex / "sample_xml.webloc", FIXTURE_URL)
    write_binary_webloc(ex / "sample_binary.webloc", FIXTURE_URL)
    write_url_file(ex / "sample.url", FIXTURE_URL)
    (ex / "README.md").write_text(
        "# 演示夹具\n\n"
        "均为虚构 URL（`https://example.com/`）。\n\n"
        "- `sample_xml.webloc`：XML plist\n"
        "- `sample_binary.webloc`：binary plist\n"
        "- `sample.url`：Windows Internet Shortcut\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    generate_all()
    sync_examples()
    print("fixtures:", fixtures_dir())
    print("examples:", examples_dir())
