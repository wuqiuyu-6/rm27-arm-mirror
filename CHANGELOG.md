# Changelog

## [0.3.0] - 2026-11-28

### Added
- **`armview` 包**（`packages/armview/`）：把 3D 可视化 + 网页界面从本仓库抽出来，
  只依赖 `mujoco` + `numpy`，不认识串口/帧协议；`arm-pc-sim` 可直接复用
- `PoseSession` / `PoseViewer` / `feed()` API：任何数据源（串口、CAN、回放、假数据）
  都能驱动同一个页面；MuJoCo 状态由会话独占，HTTP 只读快照
- 前端工程化：`webapp/`（Vite + TypeScript + three），`npm run dev` 热更新、
  `npm run build` 产物直接进 `armview/static/`；新增 4 条前端单测（四元数、网格解码）
- 新增 18 条 Python 单测：ArmModel、PoseSession、HTTP 契约（/state /pose /scene.json /gripper）
- 页面新增「力矩」面板与数据源标签（串口 / CAN / 演示）；标题可配置（`PoseViewer(title=…)`）
- `arm-pc-sim/can/viewer.py`：CAN 读角 → 网页 3D（含 `--demo` 无硬件模式）

### Changed
- 网页入口改为 `python -m arm_mirror.web`；`python web_mirror.py` 保留为兼容 shim
- `/scene.json` 改为**运行时生成并缓存**，`web/scene.json` 与手工导出步骤取消
- 模型资产移到 `packages/armview/src/armview/models/arm_v7/`（`armview.MODEL_DIR` 可查）
- 默认模型为**无夹爪**的 `arm_v7_scene.xml`；带夹爪版 `arm_v7_gripper.xml` 用 `--model` 指定
- 版本号统一为 `0.3.0`（此前 pyproject 0.1.0 / CHANGELOG 0.2.3 不一致）
- CI 增加前端任务：typecheck + vitest + build，并校验 `static/` 与源码一致

### Removed
- `web/`（旧的单文件 `index.html` 与 vendor 的 three.js）

## [0.2.3] - 2026-11-28

### Added
- `arm_mirror --list`：列出全部串口，并标出自动探测会选哪个
- 串口断线 / 拔插**自动重连**：CLI 打印 `[串口] 断开…` 后继续读，网页端状态栏自动恢复
- `tests/test_serial.py`：端口探测、跨平台端口名回退、断线/插拔重连、等待期超时退出等单测

### Fixed
- **网页 3D 散架**：`applyPose()` 把 `/pose` 的 7 元组 `[x,y,z,qw,qx,qy,qz]` 整个传给了
  `mujocoQuatToThree()`，四元数读成 `(y,z,qw,x)`，每个连杆朝向全错、看起来像零件散开；
  改为从下标 3 取四元数，并加了一条回归测试
- `examples/*.sh` 开头带 UTF-8 BOM，直接执行时首行报 `#!/usr/bin/env: not found`（已去掉 BOM，`.gitattributes` 同样处理）
- **Ubuntu 上串口直接连不上**：`config/joints.yaml` 里固定写着的 `COM8` 让程序退出；
  现在配置里的端口不存在时会自动回退到本机探测结果，并提示“已自动改用 …”
- CLI 用 pyserial `comports()` 预检端口，导致 `/dev/serial/by-id/*` 这类路径被拒
  （`comports()` 只列 `/dev/tty*`）；改为按“设备是否存在”判断
- `default_port()` 在 x86 上会选中主板幽灵口 `/dev/ttyS0`；`/dev/ttyS*` 不再参与自动探测
- 网页端 `--model` 的帮助文字写反（声称默认带夹爪，实际默认无夹爪）
- 网页端启动横幅打印的是写死的模型路径，不跟随 `--model`

### Changed
- `config/joints.yaml` 的 `serial.port` 留空，默认自动探测（Linux by-id → ttyUSB → ttyACM）
- 网页端 `/state` 增加实际使用的 `port` 字段；串口未连接时的提示更具体
- 串口读取不再向真机发送任何数据（保持不变），重连只重新打开读端

### Docs
- 新增 `docs/USAGE.md`：三种用法（print / view / 网页）、参数速查、配置说明、常见操作与故障排查
- README Ubuntu 章节改成 `python3` + 显式激活 venv 的写法，并补「常见问题」：
  `python` 找不到命令、`No module named arm_mirror`、`ensurepip` 缺失时用 get-pip 引导、
  ROS 环境下 pytest 报 `No module named 'yaml'`、串口 `Permission denied`、
  多个 USB 串口时自动探测可能选错（用 `--list` + `--port` 指定）

## [0.2.2] - 2026-11-26

### Added
- Ubuntu 24.04 支持：examples/*.sh 启动脚本、README Ubuntu 章节
- 串口自动探测（Windows 取 COM 口，Linux 优先 /dev/serial/by-id/*）
- GitHub Actions CI（ubuntu-latest，Python 3.10 / 3.12）

### Changed
- 默认模型改为 **无夹爪** 的 rm_v7_scene.xml；带夹爪模型改用 --model 指定
- 两个模型的关节范围都按固件电机限位放宽（J2 −1.0~2.4、J3 −0.8~2.2、J4 ±3.0）
- 重写 README 与 docs/calibration.md：修正串口说明、去掉过时的夹爪章节、
  补充已知的 sign/zero 与固件标定值不一致的问题

### Fixed
- 网页端网格四元数顺序错误（MuJoCo w,x,y,z 被当成 three.js x,y,z,w），
  导致连杆朝向错乱、看起来像模型散架
- 相机缺少 up = +Z，模型被渲染成躺倒

## [0.2.1] - 2026-11-13

### Changed
- 串口默认改为 **COM9**（config/joints.yaml 的 serial.port）
- CLI 与网页端未显式指定端口时都从配置读取
- 启动 bat 不再写死 COM6


## [0.2.0] - 2026-11-11

### Changed
- config/joints.yaml 成为六轴映射的**唯一来源**：CLI 与网页端都从它读取
- CLI 默认值改为“读配置”，--sign/--zero/--flip 仅作临时覆盖
- 网页端不再硬编码 sign/zero
- 修正 joints.yaml 中关于 joint3 零位的过时注释

### Fixed
- 桌面端 bat 未带 --flip 导致方向与实机相反


## [0.1.0] - 2026-11-10

### Added
- 串口帧解析（58 字节，`A5 5A` 帧头，CRC16 校验）
- MuJoCo 六轴臂实时镜像（`view` / `print` / `record` 三种模式）
- 六轴符号与零位配置（`config/joints.yaml`）
- 协议与标定文档、协议单测（含逐位翻错检测）与映射单测

### Known issues
- 仿真模型 joint3 的关节范围与实机不一致，默认不夹限位
- 仅支持 Windows 串口名（COMx）与 pyserial 后端
