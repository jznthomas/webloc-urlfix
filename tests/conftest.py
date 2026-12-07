"""测试公共夹具：相对仓库根解析路径，生成虚构 fixtures。"""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.make_fixtures import generate_all, sync_examples


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def fixtures(repo_root: Path) -> Path:
    d = generate_all(repo_root / "tests" / "fixtures")
    sync_examples()
    return d
