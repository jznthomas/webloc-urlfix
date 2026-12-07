"""验收用例：对应规划第 6 节方向。

编号与规划对应见开发文档《输入输出与验收用例》。
"""

from __future__ import annotations

import hashlib
import io
import os
import sys
from pathlib import Path
from unittest import mock

import pytest

from weblocurlfix.cli import main
from weblocurlfix.convert import execute_to_url, execute_to_webloc, plan_to_url, plan_to_webloc
from weblocurlfix.parse import (
    FMT_BINARY_PLIST,
    FMT_INTERNET_SHORTCUT,
    FMT_XML_PLIST,
    ParseError,
    parse_shortcut,
)
from weblocurlfix.safety import SafetyError, is_path_traversal


def _run_cli(argv: list[str]) -> tuple[int, str, str]:
    out = io.StringIO()
    err = io.StringIO()
    with mock.patch("sys.stdout", out), mock.patch("sys.stderr", err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


def _file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_01_show_three_formats(fixtures: Path) -> None:
    """规划§6：show 三种源格式（XML webloc、binary webloc、.url）。"""
    cases = [
        ("sample_xml.webloc", FMT_XML_PLIST),
        ("sample_binary.webloc", FMT_BINARY_PLIST),
        ("sample.url", FMT_INTERNET_SHORTCUT),
    ]
    for name, fmt in cases:
        code, out, err = _run_cli(["show", str(fixtures / name)])
        assert code == 0, err
        assert f"格式: {fmt}" in out
        assert "URL: https://example.com/" in out


def test_02_list_marks_failures_and_nonzero(fixtures: Path, tmp_path: Path) -> None:
    """规划§6：list；失败标明、仍列可解析项、整体非零（总管裁定）。"""
    d = tmp_path / "mix"
    d.mkdir()
    (d / "ok.url").write_text(
        "[InternetShortcut]\nURL=https://example.com/\n", encoding="utf-8"
    )
    (d / "bad.webloc").write_bytes(b"")
    (d / "ok2.webloc").write_bytes((fixtures / "sample_xml.webloc").read_bytes())

    code, out, err = _run_cli(["list", str(d)])
    assert code != 0
    assert "OK\t" in out
    assert "FAIL\t" in out
    assert "ok.url" in out
    assert "ok2.webloc" in out
    assert "bad.webloc" in out
    assert out.count("OK\t") >= 2
    assert out.count("FAIL\t") >= 1


def test_02b_list_all_ok_zero(fixtures: Path, tmp_path: Path) -> None:
    d = tmp_path / "allok"
    d.mkdir()
    (d / "a.url").write_bytes((fixtures / "sample.url").read_bytes())
    (d / "b.webloc").write_bytes((fixtures / "sample_xml.webloc").read_bytes())
    code, out, err = _run_cli(["list", str(d)])
    assert code == 0, err
    assert "FAIL\t" not in out
    assert out.count("OK\t") == 2


def test_03_dry_run_to_url_no_write(fixtures: Path, tmp_path: Path) -> None:
    """规划§6：to-url dry-run 不写盘。"""
    src = tmp_path / "x.webloc"
    src.write_bytes((fixtures / "sample_xml.webloc").read_bytes())
    code, out, err = _run_cli(["to-url", "--dry-run", str(src)])
    assert code == 0, err
    assert "dry-run" in out
    assert not (tmp_path / "x.url").exists()


def test_03b_dry_run_to_webloc_no_write(fixtures: Path, tmp_path: Path) -> None:
    """规划§6：to-webloc dry-run 不写盘。"""
    src = tmp_path / "x.url"
    src.write_bytes((fixtures / "sample.url").read_bytes())
    code, out, err = _run_cli(["to-webloc", "--dry-run", str(src)])
    assert code == 0, err
    assert "dry-run" in out
    assert not (tmp_path / "x.webloc").exists()


def test_04_write_preserves_source(fixtures: Path, tmp_path: Path) -> None:
    """规划§6：实际写出后源文件仍在且内容未被改写。"""
    src = tmp_path / "keep.webloc"
    src.write_bytes((fixtures / "sample_binary.webloc").read_bytes())
    before = _file_sha(src)
    code, out, err = _run_cli(["to-url", str(src)])
    assert code == 0, err
    assert src.exists()
    assert _file_sha(src) == before
    out_path = tmp_path / "keep.url"
    assert out_path.exists()
    text = out_path.read_text(encoding="utf-8")
    assert "[InternetShortcut]" in text
    assert "URL=https://example.com/" in text


def test_04b_to_webloc_preserves_source(fixtures: Path, tmp_path: Path) -> None:
    src = tmp_path / "keep.url"
    src.write_bytes((fixtures / "sample.url").read_bytes())
    before = _file_sha(src)
    code, out, err = _run_cli(["to-webloc", str(src)])
    assert code == 0, err
    assert src.exists()
    assert _file_sha(src) == before
    assert (tmp_path / "keep.webloc").exists()


def test_05_refuse_overwrite(fixtures: Path, tmp_path: Path) -> None:
    """规划§6：目标已存在则拒绝覆盖并非零退出。"""
    src = tmp_path / "a.webloc"
    src.write_bytes((fixtures / "sample_xml.webloc").read_bytes())
    existing = tmp_path / "a.url"
    existing.write_text("existing\n", encoding="utf-8")
    code, out, err = _run_cli(["to-url", str(src)])
    assert code != 0
    assert "已存在" in err or "不覆盖" in err
    assert existing.read_text(encoding="utf-8") == "existing\n"


def test_05b_dry_run_reports_conflict(fixtures: Path, tmp_path: Path) -> None:
    src = tmp_path / "a.webloc"
    src.write_bytes((fixtures / "sample_xml.webloc").read_bytes())
    (tmp_path / "a.url").write_text("existing\n", encoding="utf-8")
    code, out, err = _run_cli(["to-url", "--dry-run", str(src)])
    assert code != 0
    assert "已存在" in err or "不覆盖" in err


def test_06_reject_path_traversal(fixtures: Path, tmp_path: Path) -> None:
    """规划§6：路径穿越拒绝。"""
    src = tmp_path / "a.webloc"
    src.write_bytes((fixtures / "sample_xml.webloc").read_bytes())
    for bad in ["../evil.url", "..\\evil.url", "/tmp/abs.url"]:
        assert is_path_traversal(bad)
        code, out, err = _run_cli(["to-url", "-o", bad, str(src)])
        assert code != 0, bad
        assert "穿越" in err or "拒绝" in err or "错误" in err


def test_06b_reject_output_equals_source(fixtures: Path, tmp_path: Path) -> None:
    """-o 与源路径 resolve 后相等应拒绝。"""
    src = tmp_path / "same.url"
    src.write_bytes((fixtures / "sample.url").read_bytes())
    # 在源所在目录用相对同名作为 -o（扩展名同为 .url → 等于源）
    old = Path.cwd()
    try:
        os.chdir(tmp_path)
        code, out, err = _run_cli(["to-url", "-o", "same.url", str(src)])
        assert code != 0
        assert "等于源" in err or "拒绝" in err or "错误" in err
    finally:
        os.chdir(old)


def test_07_parse_failures_nonzero(fixtures: Path) -> None:
    """规划§6：缺 URL、损坏、空、资源叉式无法解析 → 非零。"""
    for name in [
        "missing_url_key.webloc",
        "corrupt.webloc",
        "empty.webloc",
        "resource_fork_like.webloc",
        "missing_url_key.url",
    ]:
        code, out, err = _run_cli(["show", str(fixtures / name)])
        assert code != 0, name
        with pytest.raises(ParseError):
            parse_shortcut(fixtures / name)


def test_07b_convert_fails_on_bad_source(fixtures: Path, tmp_path: Path) -> None:
    src = tmp_path / "bad.webloc"
    src.write_bytes((fixtures / "resource_fork_like.webloc").read_bytes())
    code, out, err = _run_cli(["to-url", str(src)])
    assert code != 0


def test_08_roundtrip_url_consistent(fixtures: Path, tmp_path: Path) -> None:
    """规划§6：webloc↔url 往返后 URL 一致。"""
    src = tmp_path / "r.webloc"
    src.write_bytes((fixtures / "sample_xml.webloc").read_bytes())
    code1, _, err1 = _run_cli(["to-url", str(src)])
    assert code1 == 0, err1
    url_path = tmp_path / "r.url"
    assert url_path.exists()

    old = Path.cwd()
    try:
        os.chdir(tmp_path)
        code2, _, err2 = _run_cli(["to-webloc", "-o", "r_back.webloc", "r.url"])
        assert code2 == 0, err2
    finally:
        os.chdir(old)

    back = tmp_path / "r_back.webloc"
    assert back.exists()
    sc1 = parse_shortcut(src)
    sc2 = parse_shortcut(url_path)
    sc3 = parse_shortcut(back)
    assert sc1.url == sc2.url == sc3.url == "https://example.com/"
    assert sc3.format == FMT_XML_PLIST


def test_08b_percent_in_url(fixtures: Path) -> None:
    sc = parse_shortcut(fixtures / "sample_percent.url")
    assert "%2F" in sc.url


def test_09_no_network_no_browser(fixtures: Path, tmp_path: Path) -> None:
    """规划§6：不调用 webbrowser；不对夹具 URL 发 HTTP。"""
    src = tmp_path / "n.webloc"
    src.write_bytes((fixtures / "sample_xml.webloc").read_bytes())

    fake_wb = mock.MagicMock()
    with mock.patch.dict(sys.modules, {"webbrowser": fake_wb}):
        with mock.patch("urllib.request.urlopen") as urlopen, mock.patch(
            "http.client.HTTPConnection"
        ) as http_conn:
            code, out, err = _run_cli(["show", str(src)])
            assert code == 0, err
            code2, _, err2 = _run_cli(["to-url", str(src)])
            assert code2 == 0, err2
            urlopen.assert_not_called()
            http_conn.assert_not_called()
            fake_wb.open.assert_not_called()

    pkg = Path(__file__).resolve().parents[1] / "weblocurlfix"
    for py in pkg.glob("*.py"):
        text = py.read_text(encoding="utf-8")
        assert "webbrowser" not in text
        assert "urllib.request" not in text
        assert "http.client" not in text


def test_10_binary_webloc_round_to_url(fixtures: Path, tmp_path: Path) -> None:
    src = tmp_path / "bin.webloc"
    src.write_bytes((fixtures / "sample_binary.webloc").read_bytes())
    code, out, err = _run_cli(["to-url", str(src)])
    assert code == 0, err
    sc = parse_shortcut(tmp_path / "bin.url")
    assert sc.url == "https://example.com/"
    assert sc.format == FMT_INTERNET_SHORTCUT
