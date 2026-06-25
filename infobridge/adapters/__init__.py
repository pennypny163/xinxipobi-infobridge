"""外部项目适配层 —— 路线 A 的核心。

InfoBridge 自己【不】实现抓取,而是把成熟开源项目当外部依赖/子进程调用,
吃它们处理反爬/签名/登录态的成熟度;本层只负责:
  调度 → 把各项目五花八门的输出归一成统一的 Post(schema.py)。

每个 adapter 对应一个真实仓库(external/ 下),知道:
  - 仓库路径与它专属的 venv
  - 怎么以子进程方式喂参数、触发抓取
  - 怎么读它的产物,映射成 Post
"""
from pathlib import Path

# 外部仓库根目录与各自专属解释器(它们 Python 版本/依赖互相冲突,必须隔离)
EXTERNAL = Path(__file__).resolve().parents[2] / "external"


def repo(name: str) -> Path:
    return EXTERNAL / name


def repo_python(name: str) -> Path:
    """返回某仓库专属 venv 的解释器;不存在则回退到 python3。"""
    p = repo(name) / ".venv" / "bin" / "python"
    return p if p.exists() else Path("python3")
