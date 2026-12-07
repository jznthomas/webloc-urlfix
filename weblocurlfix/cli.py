"""命令行入口：show / list / to-url / to-webloc。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .convert import execute_to_url, execute_to_webloc, plan_to_url, plan_to_webloc
from .parse import ParseError, iter_shortcut_files, parse_shortcut
from .safety import SafetyError


def cmd_show(args: argparse.Namespace) -> int:
    path = Path(args.path)
    try:
        sc = parse_shortcut(path)
    except ParseError as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 1
    print(f"路径: {path}")
    print(f"格式: {sc.format}")
    print(f"URL: {sc.url}")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    """列出目录内快捷方式。

    口径（总管已裁定）：任一条目解析失败时须标明失败、仍列出可解析条目
    （不在第一条失败处中止列举），整体退出码为非零。不得无痕迹跳过。
    """
    directory = Path(args.directory)
    try:
        files = iter_shortcut_files(directory, recursive=bool(args.recursive))
    except ParseError as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 1

    print(f"目录: {directory}")
    print(f"递归: {'是' if args.recursive else '否'}")
    print(f"条目数: {len(files)}")

    failed = 0
    for path in files:
        try:
            sc = parse_shortcut(path)
        except ParseError as exc:
            failed += 1
            print(f"FAIL\t{path}\t-\t{exc}")
            continue
        # URL 预览截断
        preview = sc.url if len(sc.url) <= 80 else sc.url[:77] + "..."
        print(f"OK\t{path}\t{sc.format}\t{preview}")

    if failed:
        print(f"解析失败: {failed} / {len(files)}", file=sys.stderr)
        return 1
    return 0


def _print_plan(plan, *, dry_run: bool) -> None:
    mode = "dry-run" if dry_run else "write"
    print(f"模式: {mode}")
    print(f"源: {plan.source}")
    print(f"源格式: {plan.source_format}")
    print(f"目标: {plan.output}")
    print(f"目标格式: {plan.target_format}")
    print(f"URL: {plan.url}")
    print(f"内容摘要: {plan.content_preview}")


def cmd_to_url(args: argparse.Namespace) -> int:
    source = Path(args.path)
    dest = Path(args.output) if args.output else None
    dry_run = bool(args.dry_run)
    try:
        plan = plan_to_url(source, dest)
        execute_to_url(plan, dry_run=dry_run)
    except (ParseError, SafetyError) as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 1
    _print_plan(plan, dry_run=dry_run)
    if not dry_run:
        print("已写出 .url")
    return 0


def cmd_to_webloc(args: argparse.Namespace) -> int:
    source = Path(args.path)
    dest = Path(args.output) if args.output else None
    dry_run = bool(args.dry_run)
    try:
        plan = plan_to_webloc(source, dest)
        execute_to_webloc(plan, dry_run=dry_run)
    except (ParseError, SafetyError) as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 1
    _print_plan(plan, dry_run=dry_run)
    if not dry_run:
        print("已写出 XML .webloc")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="weblocurlfix",
        description="链匣：本机预览与转换 .webloc / .url（默认离线、不覆盖、不删源）",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_show = sub.add_parser("show", help="打印单个快捷方式的 URL 与格式")
    p_show.add_argument("path", help=".webloc 或 .url 文件路径")
    p_show.set_defaults(func=cmd_show)

    p_list = sub.add_parser("list", help="列出目录内快捷方式（失败须标明）")
    p_list.add_argument("directory", help="目录路径")
    p_list.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        help="递归子目录",
    )
    p_list.set_defaults(func=cmd_list)

    p_to_url = sub.add_parser("to-url", help="将 .webloc 转为 Windows .url")
    p_to_url.add_argument("path", help="源 .webloc（或其他可解析快捷方式）")
    p_to_url.add_argument("-o", "--output", default=None, help="输出路径（默认同目录同主名 .url）")
    p_to_url.add_argument(
        "--dry-run",
        action="store_true",
        help="只预览，不写盘",
    )
    p_to_url.set_defaults(func=cmd_to_url)

    p_to_webloc = sub.add_parser("to-webloc", help="将 .url 转为 XML .webloc")
    p_to_webloc.add_argument("path", help="源 .url（或其他可解析快捷方式）")
    p_to_webloc.add_argument(
        "-o", "--output", default=None, help="输出路径（默认同目录同主名 .webloc）"
    )
    p_to_webloc.add_argument(
        "--dry-run",
        action="store_true",
        help="只预览，不写盘",
    )
    p_to_webloc.set_defaults(func=cmd_to_webloc)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))
