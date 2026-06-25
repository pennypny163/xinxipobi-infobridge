"""适配器基类:统一的子进程调用 + 预检 + 错误归一。"""
from __future__ import annotations

import subprocess
from pathlib import Path

from . import repo, repo_python


class AdapterError(RuntimeError):
    pass


class MissingDependency(AdapterError):
    """外部仓库未就绪(未克隆 / 未装依赖 / 缺登录态)——给出可操作提示。"""


class ExternalAdapter:
    repo_name = ""          # external/ 下的目录名
    platform = ""

    def __init__(self, cookie: str = ""):
        self.cookie = cookie
        self.repo_dir = repo(self.repo_name)
        self.python = repo_python(self.repo_name)

    # --- 预检:仓库在不在、venv 装没装 ---
    def preflight(self) -> None:
        if not self.repo_dir.exists():
            raise MissingDependency(
                f"未找到外部仓库 external/{self.repo_name}/。\n"
                f"  请先克隆:见 external/SETUP.md")
        if not (self.repo_dir / ".venv").exists():
            raise MissingDependency(
                f"{self.repo_name} 的依赖未安装。\n"
                f"  请运行:bash external/setup_{self.repo_name}.sh  (见 external/SETUP.md)")

    def run_subprocess(self, args: list[str], cwd: Path | None = None,
                       timeout: int = 180) -> subprocess.CompletedProcess:
        """在仓库目录、用仓库专属解释器跑子进程,捕获 stdout/stderr。"""
        try:
            return subprocess.run(
                [str(self.python), *args],
                cwd=str(cwd or self.repo_dir),
                capture_output=True, text=True, timeout=timeout,
            )
        except subprocess.TimeoutExpired as e:
            raise AdapterError(f"{self.repo_name} 子进程超时({timeout}s)") from e

    def fetch(self, target: str, **kw):
        raise NotImplementedError
