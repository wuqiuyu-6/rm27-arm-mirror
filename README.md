# rm27-arm-mirror

把**真实六轴小臂**的关节角实时映射到 MuJoCo 仿真臂上：真机怎么动，仿真就怎么动。

- 数据源：控制板串口（默认自动探测，可指定 `COM8` / `/dev/ttyUSB0`），115200，58 字节/帧，约 30 Hz
- 仿真模型：`packages/armview/src/armview/models/arm_v7/arm_v7_scene.xml`（六轴，**无夹爪**）
- 方向：**单向**（只读真机，不向真机发任何指令）
- 平台：Windows / Ubuntu 24.04

> 完整用法（三种模式、参数、故障排查）见 [docs/USAGE.md](docs/USAGE.md)。

## 分支说明

| 分支 | 内容 |
|---|---|
| `main` | **v1.8 真机姿态镜像**（串口关节角 → 仿真臂，桌面窗口 + 网页） |
| `v1.9-manual` | v1.9 键盘手动装配（真机臂 + 科技核心 + 能量单元，真实碰撞，三级对矿） |
| `assembly-sim` | v1.7 装配仿真（1 kHz 离线轨迹回放 + 网页） |

## 快速开始（Windows）

```powershell
git clone https://github.com/wuqiuyu-6/rm27-arm-mirror.git
cd rm27-arm-mirror
python -m venv .venv
.venv\Scripts\activate
pip install -e packages/armview      # 可视化内核（mujoco + numpy）
pip install -e ".[dev]"              # 串口采集 + CLI
```

接好串口，然后：

```powershell
arm-mirror view                  # 实时窗口（默认）
arm-mirror print                 # 只打印关节角 + 力矩
arm-mirror record --out mir.mp4  # 录视频（需要 ffmpeg）
```

也可以双击 `examples/start-mirror.bat`。

### 网页上位机

```powershell
python -m arm_mirror.web --port 8007    # 打开 http://127.0.0.1:8007
```

或双击 `examples/start-web-mirror.bat`（会自动开浏览器）。
`python web_mirror.py --port 8007` 是同一个入口的兼容写法。

页面内容：

| 区域 | 说明 |
|---|---|
| 左侧 | three.js 3D 视图，随真机姿态实时更新（左键旋转 / 右键平移 / 滚轮缩放） |
| 右侧「关节角」 | J1~J6 实时角度 |
| 右侧「力矩」 | J1~J6 反馈力矩（N·m） |
| 右侧「夹爪」 | **仅当模型带夹爪时出现**（默认无夹爪，该区域自动隐藏） |
| 右侧「状态」 | 数据源（串口/CAN/演示）连接状态、仿真帧率 |

没有真机时用 `python -m arm_mirror.web --no-serial` 只看页面（机械臂停在零位）。
模型几何由服务端**运行时生成并缓存**（`/scene.json`），换模型不用再手工导出。

## 快速开始（Ubuntu 24.04）

```bash
sudo apt update
sudo apt install -y python3-venv libgl1 libegl1 libglew2.2 ffmpeg
git clone -b main https://github.com/wuqiuyu-6/rm27-arm-mirror.git
cd rm27-arm-mirror
python3 -m venv .venv
. .venv/bin/activate               # 激活后才有 python 命令（Ubuntu 默认只有 python3）
pip install -e packages/armview      # 可视化内核（mujoco + numpy）
pip install -e ".[dev]"              # 串口采集 + CLI

sudo usermod -aG dialout "$USER"    # 串口权限，重新登录生效

pytest -q                           # 49 passed
python -m arm_mirror --list         # 看自动探测到哪个串口
python -m arm_mirror print          # 只看读数
python -m arm_mirror view           # 窗口（需要图形界面）
python -m arm_mirror.web --port 8007   # 网页

./examples/start-web-mirror.sh      # 或直接用脚本
```

不想 `source` 激活也行，全程用 `.venv/bin/python`（或 `.venv/bin/arm-mirror`）：

```bash
.venv/bin/python -m arm_mirror --list
.venv/bin/python -m arm_mirror print
```

串口**不需要手工改配置**：`config/joints.yaml` 的 `serial.port` 留空就是自动探测。

平台差异：

| 项 | Windows | Ubuntu |
|---|---|---|
| 串口名 | `COM8` | 自动探测（`/dev/serial/by-id/*` → `/dev/ttyUSB*` → `/dev/ttyACM*`） |
| 启动脚本 | `examples/*.bat` | `examples/*.sh` |
| 无图形界面 | — | `export MUJOCO_GL=egl` |
| 录 mp4 | 需 ffmpeg | `pip install imageio-ffmpeg`（光装系统 ffmpeg 不够） |

### 串口自动探测与重连

按优先级取第一个真实存在的设备：

| 平台 | 顺序 |
|---|---|
| Linux | `/dev/serial/by-id/*`（插拔不变名）→ `/dev/ttyUSB*` → `/dev/ttyACM*` → `/dev/ttyAMA*` |
| Windows | 枚举到的 COM 口，USB 串口优先 |

- 配置里留着别的平台的端口名（例如 Ubuntu 上的 `COM8`）不会卡住：用不了就自动换成探测结果，
  并在 stderr 提示“配置的 COM8 在本机不可用，已自动改用 /dev/ttyUSB0”；
- x86 的 `/dev/ttyS*` 多是主板幽灵串口（打开即超时），不参与自动探测；板载 UART 请显式
  `--port /dev/ttyS0`（树莓派是 `/dev/ttyAMA0`，已在探测范围内）；
- 掉线 / 拔插都会自动等待重连：CLI 会打印 `[串口] 断开…` 后接着读，
  网页端状态栏显示“断开 / 已连接”，不用重启程序；
- 想看全部枚举到的端口（含幽灵口）用 `--list`，想写死端口就填 `serial.port` 或 `--port`；
- 同时插着调试用的 USB-CAN / 串口模块时，自动探测可能选中**错的那个**：先 `--list` 认清
  设备名，再用 `--port` 指定控制板（by-id 名字带厂商和序列号，最稳）。

### 常见问题（Ubuntu）

| 现象 | 原因 / 解决 |
|---|---|
| `python: 找不到命令` | Ubuntu 默认只有 `python3`。先 `. .venv/bin/activate`（激活后才有 `python`），或直接用 `python3` / `.venv/bin/python`；想全局可用可 `sudo apt install python-is-python3` |
| `No module named arm_mirror` | 没装项目或不在仓库根目录：`pip install -e ".[dev]"` |
| `python3 -m venv` 报 `ensurepip is not available` | 先 `sudo apt install python3.12-venv`。没有 sudo 时：`python3 -m venv --without-pip .venv`，再下载 get-pip 引导：`curl -fsSL https://bootstrap.pypa.io/get-pip.py -o /tmp/get-pip.py && .venv/bin/python /tmp/get-pip.py`，然后 `.venv/bin/pip install -e ".[dev]"` |
| 装过 ROS，`pytest` 报 `No module named 'yaml'` | ROS 的 pytest 插件被自动加载了：`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q`（或 `PYTHONPATH= .venv/bin/python -m pytest -q`） |
| `Permission denied` 打不开串口 | `sudo usermod -aG dialout "$USER"` 后**重新登录**；DM-USB2FDCAN 这类设备也可能在 `plugdev` 组（`ls -l /dev/ttyACM*` 看属主） |

## 参数

| 参数 | 作用 |
|---|---|
| `--port /dev/ttyUSB0` | 串口设备（默认自动探测，也可写在 `config/joints.yaml`） |
| `--baud 115200` | 波特率 |
| `--list` | 列出串口并显示自动探测会选哪个，然后退出 |
| `--model PATH` | 换 MJCF（带夹爪版：`.../armview/models/arm_v7/arm_v7_gripper.xml`） |
| `--no-serial` | 网页端专用：不接串口，只看页面 |
| `--clamp` | 超出模型关节范围时夹住 |
| `--no-crc` | 不校验 CRC（仅排查） |
| `--alpha 1.0` | 平滑系数，1 = 不平滑 |
| `--sign` / `--zero` / `--flip` | 临时覆盖映射（持久修改请改 `config/joints.yaml`） |

> 注意：页面几何随 `--model` 自动重新生成，不再需要手动导出。

## 帧格式

来自控制板固件 `User/gravity/gravity_capture.c`：

```
A5 5A | uint16 seq | uint32 tick(ms) | float q[6] | float tau[6] | CRC16
  2        2            4                24             24          2   = 58 B
```

- `q[6]`：关节角（rad），URDF/DH 模型坐标（固件已完成编码器→模型角换算）
- `tau[6]`：反馈力矩（N·m）
- `CRC16`：poly 0x8408 / init 0xFFFF，覆盖前 56 字节

细节见 [`docs/protocol.md`](docs/protocol.md)。

## 关节映射

`config/joints.yaml` 是唯一来源（CLI 与网页端都从这里读）：

```
sim_q = sign * raw_q + zero
```

当前取值：`sign` 全 `-1`，`zero` 全 `0`。

> **已知问题**：这组值和固件自带标定（`gravity_config.h`：`position_sign`、`encoder_zero`）不一致，
> 实机 J2/J3 读数映射后会让仿真臂摆出超出原有局限的姿态。复标步骤见
> [`docs/calibration.md`](docs/calibration.md)。

## 关节范围

模型里的关节范围已按固件的电机限位（`motor_protect.c` 的 `motor_limits`）放宽，
以便跟随真机的实际行程：

| 关节 | 放宽后范围（rad） | 固件电机限位 |
|---|---|---|
| joint1 | ±2.0 | ±2.0 |
| joint2 | −1.0 ~ 2.4 | −2.4 ~ 1.0 |
| joint3 | −0.8 ~ 2.2 | −2.2 ~ 0.8 |
| joint4 | ±3.0 | ±3.0 |
| joint5 | ±2.0 | ±2.0 |
| joint6 | −3.3 ~ 3.2 | −3.2 ~ 3.3 |

## 目录

```
packages/armview/        可视化内核（可复用，arm-pc-sim 也用它）
  src/armview/           model / session / scene / server / viewer
  src/armview/models/    arm_v7 MJCF + STL（默认 arm_v7_scene.xml 无夹爪；arm_v7_gripper.xml 带夹爪）
  src/armview/static/    Vite 构建产物（pip 装完即用，无需 node）
webapp/                  前端源码（Vite + TypeScript + three）
src/arm_mirror/          串口采集端（config / protocol / serial_link / model / cli / web）
web_mirror.py            网页入口兼容 shim（= python -m arm_mirror.web）
tools/export_scene.py    离线导出 scene.json（等价于 armview-scene，平时不需要）
config/joints.yaml       六轴符号与零位（唯一来源）
docs/                    使用说明（USAGE.md）、协议与标定说明
examples/                一键启动脚本（Windows .bat / Ubuntu .sh）
tests/                   协议、配置、映射与串口探测/重连单测
packages/armview/tests/  模型、会话、HTTP 契约单测
.github/workflows/       CI（ubuntu-latest，Python 3.10 / 3.12 + 前端构建）
```

## 复用：armview

3D 可视化 + 网页界面已经拆成独立包 `packages/armview`，只依赖 `mujoco` + `numpy`，
**不认识串口和 58B 协议**。任何数据源都能驱动同一个页面：

```python
from armview import ArmModel, PoseSession, PoseViewer

session = PoseSession(ArmModel())
viewer = PoseViewer(session, port=8008).start()
session.feed(q_model, tau=tau, source="can")   # rad，顺序 joint1..joint6
```

配套：`arm-pc-sim/can/viewer.py`（CAN 读角 → 网页 3D，含 `--demo` 假数据模式）。
前端改了源码要重新构建：`cd webapp && npm run build`。

## 已知限制

- 只做**姿态镜像**，不做动力学/接触，不向真机发指令；
- 需真机在线；串口断开/拔插会自动等待重连（`print` 模式便于排查读数）；
- 六轴映射的 **sign/zero 尚未按固件标定值校准**（见上「已知问题」），姿态可能与真机有固定偏差；
- 夹爪是仿真件：真机的夹爪状态不在 58 字节帧里，按钮只驱动仿真（仅带夹爪模型有）；
- 改页面需要 Node（`webapp/`，Vite）；只跑不装 node 也行，`static/` 里的产物已经提交。

## 许可

MIT，见 [LICENSE](LICENSE)。
