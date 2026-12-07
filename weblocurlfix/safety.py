"""路径安全检查与默认输出路径。"""

from __future__ import annotations

from pathlib import Path


class SafetyError(Exception):
    """路径或输出规则被拒绝。"""


def _has_nul(s: str) -> bool:
    return "\x00" in s


def is_path_traversal(name: str | Path) -> bool:
    """检测路径穿越式输出名（相对分量、绝对路径、空字节等）。"""
    text = str(name)
    if not text or text.strip() == "":
        return True
    if _has_nul(text):
        return True
    p = Path(text)
    if p.is_absolute():
        return True
    # Windows 盘符式绝对路径（即便在 POSIX 上也应拒绝作为 -o 穿越名）
    if len(text) >= 2 and text[1] == ":" and text[0].isalpha():
        return True
    parts = p.parts
    for part in parts:
        if part in ("..",) or part.startswith(".."):
            return True
        if _has_nul(part):
            return True
    # 明文含 ../ 或 ..\（含未规范化的混写）
    if "../" in text or "..\\" in text or text.endswith(".."):
        return True
    return False


def reject_traversal(name: str | Path) -> None:
    if is_path_traversal(name):
        raise SafetyError(f"拒绝路径穿越式输出名: {name!r}")


def default_output_path(source: Path, new_suffix: str) -> Path:
    """同目录、同主文件名、改扩展名。"""
    if not new_suffix.startswith("."):
        new_suffix = "." + new_suffix
    return source.with_suffix(new_suffix)


def resolve_output_path(source: Path, dest: Path | None, new_suffix: str) -> Path:
    """解析最终输出路径；拒绝穿越、拒绝等于源路径。"""
    source = source.resolve()
    if dest is None:
        out = default_output_path(source, new_suffix)
    else:
        # -o 若含穿越分量则拒绝（在 resolve 前检查用户给定字符串）
        reject_traversal(dest)
        out = dest
        if not out.is_absolute():
            # 相对路径相对于当前工作目录（CLI 常规）；仍已拒绝穿越
            out = Path.cwd() / out
        out = out.resolve()
    if out == source:
        raise SafetyError(f"输出路径不得等于源路径: {out}")
    return out


def ensure_not_exists(path: Path) -> None:
    if path.exists():
        raise SafetyError(f"目标已存在，默认不覆盖: {path}")
