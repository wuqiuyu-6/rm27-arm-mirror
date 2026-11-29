"""兼容入口：等价于 `python -m arm_mirror.web`。

保留这个文件是为了让以前的命令继续可用：

    python web_mirror.py --port 8007
    python web_mirror.py --port 8007 --no-serial
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
for extra in (ROOT / "src", ROOT / "packages" / "armview" / "src"):
    if extra.is_dir() and str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

from arm_mirror.web import main

if __name__ == "__main__":
    raise SystemExit(main())
