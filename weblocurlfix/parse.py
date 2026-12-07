"""解析 .webloc（XML / binary plist）与 .url（Internet Shortcut）。"""

from __future__ import annotations

import configparser
import plistlib
from dataclasses import dataclass
from pathlib import Path


class ParseError(Exception):
    """无法解析快捷方式文件。"""


FMT_XML_PLIST = "xml-plist"
FMT_BINARY_PLIST = "binary-plist"
FMT_INTERNET_SHORTCUT = "internet-shortcut"


@dataclass(frozen=True)
class Shortcut:
    path: Path
    url: str
    format: str


def _detect_plist_format(data: bytes) -> str | None:
    if data.startswith(b"bplist00"):
        return FMT_BINARY_PLIST
    # XML plist 常见标记
    head = data.lstrip()[:256].lower()
    if b"<?xml" in head or b"<plist" in head:
        return FMT_XML_PLIST
    return None


def _url_from_plist_obj(obj: object) -> str:
    if not isinstance(obj, dict):
        raise ParseError("plist 根对象不是字典")
    if "URL" not in obj:
        raise ParseError("plist 缺少 URL 键")
    url = obj["URL"]
    if not isinstance(url, str) or not url.strip():
        raise ParseError("URL 键值无效")
    return url


def parse_webloc(path: Path) -> Shortcut:
    path = Path(path)
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise ParseError(f"无法读取文件: {path}: {exc}") from exc
    if not data:
        raise ParseError(f"空文件，无法解析为 webloc: {path}")

    fmt = _detect_plist_format(data)
    try:
        obj = plistlib.loads(data)
    except Exception as exc:
        # 含资源叉式/AppleDouble/非 plist 字节：数据叉无法解析为 plist
        raise ParseError(f"无法解析为 plist（可能为资源叉式或损坏）: {path}: {exc}") from exc

    if fmt is None:
        # loads 成功但魔数未识别：按载荷类型归类
        # binary dumps 通常带 bplist00；否则视为 xml-plist
        fmt = FMT_XML_PLIST

    url = _url_from_plist_obj(obj)
    return Shortcut(path=path, url=url, format=fmt)


def parse_url_file(path: Path) -> Shortcut:
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        try:
            text = path.read_text(encoding="utf-8-sig")
        except Exception as exc:
            raise ParseError(f"无法以文本读取 .url: {path}: {exc}") from exc
    except OSError as exc:
        raise ParseError(f"无法读取文件: {path}: {exc}") from exc

    if not text.strip():
        raise ParseError(f"空文件，无法解析为 .url: {path}")

    # 关闭插值，避免 URL 中 % 被误解
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read_string(text)
    except configparser.Error as exc:
        raise ParseError(f"无法解析 Internet Shortcut: {path}: {exc}") from exc

    section = None
    for name in parser.sections():
        if name.lower() == "internetshortcut":
            section = name
            break
    if section is None:
        raise ParseError(f"缺少 [InternetShortcut] 段: {path}")

    url = None
    for key, value in parser.items(section):
        if key.lower() == "url":
            url = value
            break
    if url is None or not str(url).strip():
        raise ParseError(f".url 缺少 URL 键: {path}")

    return Shortcut(path=path, url=str(url).strip(), format=FMT_INTERNET_SHORTCUT)


def parse_shortcut(path: Path) -> Shortcut:
    """按扩展名选择解析器；扩展名不明时尝试 webloc 再 .url。"""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".webloc":
        return parse_webloc(path)
    if suffix == ".url":
        return parse_url_file(path)
    # 兜底：先试 plist，再试 .url
    try:
        return parse_webloc(path)
    except ParseError:
        return parse_url_file(path)


SHORTCUT_SUFFIXES = {".webloc", ".url"}


def iter_shortcut_files(directory: Path, *, recursive: bool = False) -> list[Path]:
    directory = Path(directory)
    if not directory.is_dir():
        raise ParseError(f"不是目录: {directory}")
    if recursive:
        files = sorted(
            p for p in directory.rglob("*") if p.is_file() and p.suffix.lower() in SHORTCUT_SUFFIXES
        )
    else:
        files = sorted(
            p for p in directory.iterdir() if p.is_file() and p.suffix.lower() in SHORTCUT_SUFFIXES
        )
    return files
