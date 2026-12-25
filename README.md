# serial_forward

![Python](https://img.shields.io/badge/Python-3.7%2B-blue)
![Dependency](https://img.shields.io/badge/dependency-pyserial-green)
![License](https://img.shields.io/badge/license-MIT-lightgrey)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)

一个单文件、零配置的**串口双向转发（透传）工具**：把串口 A 收到的数据写入串口 B，把串口 B 收到的数据写入串口 A，并在转发过程中以 HEX 形式实时打印数据流，方便串口协议调试与抓包分析。

## 特性

- 🔁 **双向透传**：A→B、B→A 两个方向各由独立线程负责，全双工互不阻塞
- 🖥️ **跨平台**：Windows（`COMx`）、Linux（`/dev/ttyUSBx` 等）、macOS 均可使用
- 📡 **完整串口参数**：波特率、数据位、校验位、停止位均可通过命令行配置
- 🔍 **实时 HEX 日志**：带毫秒级时间戳，打印方向、字节数与 HEX 内容（单条超过 128 字节自动截断）
- ⚡ **低延迟**：非阻塞轮询模式，轮询间隔可调（默认 1 ms）
- 🚀 **单文件**：仅依赖 `pyserial`，无需安装，克隆即用

## 工作原理

```
                ┌─────────────────────┐
                │   serial_forward    │
                │                     │
 ┌────────┐     │  Thread 1:  A → B   │     ┌────────┐
 │ Port A │◀────┼─────────────────────┼────▶│ Port B │
 │ (设备) │────▶│  Thread 2:  B → A   │────▶│ (设备) │
 └────────┘     │                     │     └────────┘
                └─────────────────────┘
                        │
                        ▼
              控制台 HEX 日志（可选）
```

## 安装

需要 Python 3.7+，安装依赖：

```bash
pip install pyserial
```

## 使用

```bash
python serial_forward.py <串口A> <串口B> [选项]
```

### 示例

```bash
# 最简用法（默认波特率 9600）
python serial_forward.py COM1 COM11

# 指定波特率
python serial_forward.py COM1 COM11 --baud 115200

# Linux 下转发两个 USB 串口
python serial_forward.py /dev/ttyUSB0 /dev/ttyUSB1 --baud 9600

# 完整参数：115200 / 8 / 偶校验 / 2 停止位，并关闭日志
python serial_forward.py COM1 COM11 --baud 115200 --parity E --stopbits 2 --no-log
```

### 命令行参数

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `port_a`（位置参数） | 必填 | 串口 A，例如 `COM1` 或 `/dev/ttyUSB0` |
| `port_b`（位置参数） | 必填 | 串口 B，例如 `COM11` |
| `--baud` | `9600` | 波特率 |
| `--bytesize` | `8` | 数据位，可选 `5/6/7/8` |
| `--parity` | `N` | 校验位：`N` 无 / `E` 偶 / `O` 奇 / `M` 标记 / `S` 空格 |
| `--stopbits` | `1.0` | 停止位，可选 `1.0/1.5/2.0` |
| `--poll-ms` | `1.0` | 无数据时的轮询休眠时长（毫秒，最小 0.5） |
| `--no-log` | 关闭 | 关闭转发过程打印，仅静默转发 |

### 输出示例

```text
转发已启动: COM1 <-> COM11，波特率 115200（每次转发会打印）。按 Ctrl+C 退出。
[10:21:07.415] COM1 -> COM11 | 8 B | 01 03 00 00 00 02 C4 0B
[10:21:07.468] COM11 -> COM1 | 9 B | 01 03 04 12 34 56 78 9A BC
[10:21:08.103] COM1 -> COM11 | 132 B | 01 10 00 00 00 02 04 ...(+4 B)
```

按 `Ctrl+C` 即可优雅退出，程序会自动等待转发线程收尾并关闭两个串口。

## 典型应用场景

- **串口协议调试 / 抓包**：把工具与设备之间的链路"串"在中间，透传的同时记录原始 HEX 数据流
- **多软件共享设备链路排查**：验证两个串口设备 / 软件之间能否正常通信
- **配合虚拟串口对联调**：
  - Windows：使用 [com0com](https://sourceforge.net/projects/com0com/) 创建虚拟串口对后转发
  - Linux：`socat -d -d pty,raw,echo=0 pty,raw,echo=0` 创建一对伪终端后转发
- **透传测试**：将两个物理设备直连起来做通信测试，无需额外硬件

## 已知限制

- 两个串口共用同一套通信参数（波特率 / 数据位 / 校验位 / 停止位），适用于两端参数一致的透传场景
- 串口被拔出或异常断开时**不会自动重连**，程序会打印错误并退出
- 采用轮询读取模式，默认 1 ms 间隔在吞吐与 CPU 占用之间取平衡，可通过 `--poll-ms` 调节

## 参与贡献

欢迎提交 Issue 和 Pull Request！例如：

- 断线自动重连
- 支持两个串口使用不同参数
- 增加 ASCII / 混合格式日志、日志落盘

## License

本项目基于 [MIT License](LICENSE) 开源。
