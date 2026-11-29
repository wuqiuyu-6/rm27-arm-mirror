"""六轴映射（sign/zero）与模型入口。

* 映射：`sim_q = sign * raw_q + zero`，来源是 `config/joints.yaml`；
* `ArmModel` 已搬到 **armview** 包（可视化与 MuJoCo 都在那边），这里只做
  兼容性转出，旧代码 `from arm_mirror.model import ArmModel` 仍然可用。
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from armview import ArmModel, default_model

DEFAULT_MODEL = default_model()
JOINT_NAMES = ("joint1", "joint2", "joint3", "joint4", "joint5", "joint6")


@dataclass(frozen=True)
class JointMap:
    """sim_q = sign * raw_q + zero（rad）。

    sign/zero 来自 `config/joints.yaml`（唯一来源）：先整体取反，再按关节修单个轴。
    """
    sign: tuple[float, ...] = (1.0, 1.0, 1.0, 1.0, 1.0, 1.0)
    zero: tuple[float, ...] = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)

    def __post_init__(self) -> None:
        if len(self.sign) != 6 or len(self.zero) != 6:
            raise ValueError("sign/zero 必须是 6 个值")

    @classmethod
    def parse(cls, sign: str, zero: str) -> JointMap:
        s = tuple(float(v) for v in sign.split(","))
        z = tuple(float(v) for v in zero.split(","))
        return cls(sign=s, zero=z)  # type: ignore[arg-type]

    @classmethod
    def from_config(cls, path=None) -> JointMap:
        """从 config/joints.yaml 读（CLI 与网页端共用）。"""
        from .config import joint_map
        s, z = joint_map(path)
        return cls(sign=s, zero=z)

    def apply(self, raw) -> np.ndarray:
        return np.asarray(raw, dtype=float) * np.asarray(self.sign) + np.asarray(self.zero)


__all__ = ["DEFAULT_MODEL", "JOINT_NAMES", "ArmModel", "JointMap"]
