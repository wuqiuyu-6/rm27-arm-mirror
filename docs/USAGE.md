# 使用说明

把**真实六轴小臂**的关节角实时映射到 MuJoCo 仿真臂：真机怎么动，仿真就怎么动。
**只读真机**（不向控制板发任何指令），六轴 + 两指夹爪，串口 115200、约 30 Hz。

- 数据源：控制板串口，58 字节/帧（`A5 5A` 帧头 + CRC16）
- 模型：`armview` 包自带的 `arm_v7_scene.xml`（六轴，无夹爪）
- 平台：Ubuntu 24.04 / Windows

---

## 一、先确认环境（Ubuntu）

项目依赖已经装在仓库自带的 `.venv` 里，**两种用法等价**，选一种即可：

```bash
cd ~/workplacedsh/rm27-arm-mirror
. .venv/bin/activate          # 激活后才有 python 命令
python -m arm_mirror --list
```

```bash
cd ~/workplacedsh/rm27-arm-mirror
.venv/bin/python -m arm_mirror --list    # 不激活也行
```

`--list` 会列出串口，并显示自动探测会选哪个：

```
枚举到的串口（34 个）：/dev/ttyS0, ..., /dev/ttyACM0,
  /dev/serial/by-id/usb-DaMiao-Tech_DM-USB2FDCAN_...-if03
自动探测会使用：/dev/serial/by-id/usb-DaMiao-Tech_DM-USB2FDCAN_...-if03
```

> 如果列表里没有你的控制板，先检查 USB 线、板子供电，再看下面「故障排查」。

> Windows：把 `.venv/bin/python` 换成 `.venv\Scripts\python`，激活用 `.venv\Scripts\activate`。

---

## 二、三种用法

### 1. 只看读数（最安全，先确认通不通）

```bash
.venv/bin/python -m arm_mirror print
```

每秒刷约 30 行，手动掰一下机械臂应能看到数字变化：

```
seq=  1024 joint1: -11.46°  joint2: +11.46°  joint3: -17.19° ...
  | tau  +0.01  +0.01  +0.01  +0.01  +0.01  +0.01
```

- 加 `--seconds 3` 只跑 3 秒后自动退出；
- 加了时长后，即使中途拔掉串口，到点也会退出。

### 2. 桌面窗口（实时 3D 镜像）

```bash
.venv/bin/python -m arm_mirror view
```

```bash
./examples/start-mirror.sh          # 等价的一键脚本
```

- 左键旋转 / 右键平移 / 滚轮缩放；关窗口即退出；
- 需要图形桌面（SSH 远程要 X11 转发）；
- 串口掉线时会打印 `[串口] 断开…等待重连…`，窗口不会关，插回来自动继续。

### 3. 网页上位机（浏览器里看）

```bash
.venv/bin/python -m arm_mirror.web --port 8007
# 浏览器打开 http://127.0.0.1:8007
```

或用一键脚本（会自动开浏览器）：

```bash
./examples/start-web-mirror.sh
```

页面内容：

| 区域 | 说明 |
|---|---|
| 左侧 | three.js 3D 视图，随真机姿态实时更新（拖动旋转/平移/缩放） |
| 右「关节角」 | J1~J6 实时角度（度） |
| 右「力矩」 | J1~J6 反馈力矩（N·m） |
| 右「状态」 | 数据源（串口/CAN/演示）连接情况、帧数、仿真帧率 |
| 右「夹爪」 | 仅当模型带夹爪时出现（默认模型没有，自动隐藏） |

没有真机时看页面（机械臂停在零位，不碰串口）：

```bash
.venv/bin/python -m arm_mirror.web --port 8007 --no-serial
```

网页端会一直重试串口：插上自动连、拔掉显示“断开”、插回来显示“已连接”，不用重启。

### 4. 录视频（可选，默认不需要）

```bash
.venv/bin/python -m arm_mirror record --out mirror.mp4
```

需要先补一个 Python 编码后端（光装系统 ffmpeg 不够）：

```bash
.venv/bin/pip install imageio-ffmpeg
```

无显示器的机器上录，先 `export MUJOCO_GL=egl`。

---

## 三、参数速查

```bash
.venv/bin/python -m arm_mirror {print|view|record} [参数]
# 也可以写成：.venv/bin/python -m arm_mirror [参数] view
```

| 参数 | 作用 |
|---|---|
| `--port /dev/ttyUSB0` | 指定串口（默认自动探测，也可以写在 `config/joints.yaml`） |
| `--baud 115200` | 波特率 |
| `--list` | 列出串口并显示自动探测结果后退出 |
| `--seconds 5` | 运行时长，0 = 一直跑 |
| `--model 路径` | 换 MJCF 模型（如带夹爪的 `armview.MODEL_DIR/arm_v7/arm_v7_gripper.xml`） |
| `--clamp` | 超出模型关节范围时夹住（默认不夹） |
| `--alpha 0.3` | 平滑系数，1 = 不平滑，越小越顺但越滞后 |
| `--no-crc` | 不校验 CRC（只在排查坏帧时用） |
| `--sign` / `--zero` / `--flip` | **临时**覆盖六轴方向/零位，持久修改请改 `config/joints.yaml` |
| `--config 路径` | 换映射配置文件 |

网页端参数：

| 参数 | 作用 |
|---|---|
| `--port 8007` | 网页监听端口 |
| `--serial-port` | 指定串口（默认读配置，留空/不存在则自动探测） |
| `--model` | 换 MJCF（无夹爪版：`arm_v7_scene.xml`） |
| `--no-serial` | 不接串口，只驱动仿真 |
| `--baud` | 波特率 |

---

## 四、配置文件 `config/joints.yaml`

CLI 和网页端**都读这一个文件**，是映射的唯一来源：

```yaml
sign:                 # sim_q = sign * raw_q + zero
  joint1: -1.0
  ...
zero:
  joint1: 0.0
  ...
serial:
  port:              # 留空 = 自动探测；也可写 /dev/ttyUSB0、COM8
  baud: 115200
```

- `port` 留空时按 **by-id → ttyUSB → ttyACM → ttyAMA** 顺序自动找；
- 里面写着别的平台的端口名（比如 Linux 上的 `COM8`）不会卡住，会自动换成本机设备并提示；
- 改完 `sign`/`zero` 后：桌面端重启程序，网页端刷新页面即可。

---

## 五、常见操作

### 串口选错了（同时插着调试板 / USB-CAN）

```bash
.venv/bin/python -m arm_mirror --list          # 认清设备名
.venv/bin/python -m arm_mirror print --port /dev/ttyACM0
```

by-id 名字带厂商+序列号（插拔不变名），最稳；也可以写进 `config/joints.yaml` 的 `serial.port`。

### 换模型（带夹爪版）

默认是 `arm_v7_scene.xml`（六轴，无夹爪）。换成带夹爪版：

```bash
# 模型目录在 armview 包里，先取一下路径
MODELS=$(.venv/bin/python -c "import armview; print(armview.MODEL_DIR)")/arm_v7

.venv/bin/python -m arm_mirror view --model "$MODELS/arm_v7_gripper.xml"
.venv/bin/python -m arm_mirror.web --port 8007 --model "$MODELS/arm_v7_gripper.xml"
```

页面几何由服务端**运行时生成并缓存**，换模型不用再手工导出；需要离线检查时才用：

```bash
.venv/bin/python tools/export_scene.py --out /tmp/scene.json
```

### 标定（姿态与真机不符时）

见 [`docs/calibration.md`](calibration.md)。快速流程：摆一个明确姿态 →
`print --seconds 1` 记下 raw 角度 → 算 `zero = 期望 − sign × raw` → 改 `config/joints.yaml` 再看。

---

## 六、故障排查

| 现象 | 原因 / 解决 |
|---|---|
| `python: 找不到命令` | Ubuntu 只有 `python3`：`. .venv/bin/activate`，或直接 `.venv/bin/python` |
| `No module named arm_mirror` | 没装项目 / 不在仓库根目录：`.venv/bin/pip install -e ".[dev]"` |
| `--list` 里没有控制板 | USB 线/供电、驱动；`ls -l /dev/ttyACM* /dev/ttyUSB*` 看设备是否存在 |
| `Permission denied` 打不开串口 | `sudo usermod -aG dialout "$USER"` 后**重新登录**；DM-USB2FDCAN 可能在 `plugdev` 组（设备一般是 666） |
| 连上了但一直没读数 | 波特率不对（115200）、板子没上电、选错了设备（调试口）；先 `print` 排查，必要时 `--no-crc` |
| 数字在跳但姿态像“折断” | `sign`/`zero` 还没按固件标定值校准，见 `docs/calibration.md`；可先加 `--clamp` 观察 |
| `pytest` 报 `No module named 'yaml'` | 你装了 ROS，插件被自动加载：`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q` |
| 网页白屏 / 一直加载 | 前端产物缺失或服务没起：`cd webapp && npm run build`，再确认 `python -m arm_mirror.web` 在跑 |
| 端口 8007 被占用 | 换个端口：`--port 8010` |

---

## 七、限制与注意

- **只读**：程序只读串口，不向真机发送任何指令，不会让机械臂动；
- 需要真机在线才有帧；没真机就用 `--no-serial` 只看页面；
- 只做**姿态镜像**，不做动力学/接触仿真；
- 默认模型无夹爪；带夹爪模型里的夹爪是**仿真件**，真机夹爪状态不在 58 字节帧里，按钮只驱动仿真；
- 六轴 `sign`/`zero` 尚未按固件标定值校准，姿态可能存在固定偏差（见 `docs/calibration.md`）；
- 录 mp4 需要额外装 `imageio-ffmpeg`。
