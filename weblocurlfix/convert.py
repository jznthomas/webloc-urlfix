"""写出 .url / XML .webloc；支持 dry-run。"""

from __future__ import annotations

import plistlib
from dataclasses import dataclass
from pathlib import Path

from .parse import Shortcut, parse_shortcut
from .safety import SafetyError, ensure_not_exists, resolve_output_path


@dataclass(frozen=True)
class ConvertPlan:
    source: Path
    output: Path
    url: str
    source_format: str
    target_format: str
    content_preview: str


def render_url_file(url: str) -> str:
    # Windows Internet Shortcut；保留简单形式
    return f"[InternetShortcut]\nURL={url}\n"


def render_webloc_xml(url: str) -> bytes:
    data = plistlib.dumps({"URL": url}, fmt=plistlib.FMT_XML, sort_keys=False)
    return data


def plan_to_url(source: Path, dest: Path | None = None) -> ConvertPlan:
    sc = parse_shortcut(source)
    out = resolve_output_path(Path(source), dest, ".url")
    content = render_url_file(sc.url)
    preview = content.strip().replace("\n", " | ")
    return ConvertPlan(
        source=Path(source).resolve(),
        output=out,
        url=sc.url,
        source_format=sc.format,
        target_format="internet-shortcut",
        content_preview=preview,
    )


def plan_to_webloc(source: Path, dest: Path | None = None) -> ConvertPlan:
    sc = parse_shortcut(source)
    out = resolve_output_path(Path(source), dest, ".webloc")
    content = render_webloc_xml(sc.url)
    # 预览截断
    text = content.decode("utf-8", errors="replace")
    preview = " ".join(text.split())
    if len(preview) > 120:
        preview = preview[:117] + "..."
    return ConvertPlan(
        source=Path(source).resolve(),
        output=out,
        url=sc.url,
        source_format=sc.format,
        target_format="xml-plist",
        content_preview=preview,
    )


def execute_to_url(plan: ConvertPlan, *, dry_run: bool = False) -> ConvertPlan:
    ensure_not_exists(plan.output)
    if dry_run:
        return plan
    plan.output.parent.mkdir(parents=True, exist_ok=True)
    plan.output.write_text(render_url_file(plan.url), encoding="utf-8", newline="\n")
    return plan


def execute_to_webloc(plan: ConvertPlan, *, dry_run: bool = False) -> ConvertPlan:
    ensure_not_exists(plan.output)
    if dry_run:
        return plan
    plan.output.parent.mkdir(parents=True, exist_ok=True)
    plan.output.write_bytes(render_webloc_xml(plan.url))
    return plan
