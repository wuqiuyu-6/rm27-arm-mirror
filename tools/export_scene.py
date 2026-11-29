"""兼容脚本：把 MJCF 导出成 scene.json（等价于 `armview-scene`）。

页面现在改为运行时生成 `/scene.json`，这个脚本只在需要离线检查时用：

    python tools/export_scene.py --out web/scene.json
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for extra in (ROOT / "src", ROOT / "packages" / "armview" / "src"):
    if extra.is_dir() and str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

from armview.scene import main

if __name__ == "__main__":
    raise SystemExit(main())
