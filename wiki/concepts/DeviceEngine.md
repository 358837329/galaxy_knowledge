---
title: DeviceEngine
type: concept
created: 2026-06-20
tags: [设备引擎, OTSL, 服务端]
---

# DeviceEngine

设备引擎，负责设备管理、协议转换和状态维护。

## 核心职责

1. **设备管理**：维护设备列表和状态
2. **协议转换**：将 OTSL 能力转换为底层协议
3. **命令执行**：处理 Launcher 的控制请求
4. **状态同步**：将设备状态上报给 Launcher
5. **配置管理**：管理能力元定义、模板和 Profile

## 交互接口

| 接口 | 方向 | 说明 |
|------|------|------|
| om.prop.set | 接收 | 属性设置请求 |
| om.prop.upload | 发送 | 属性状态上报 |
| om.device_list.* | 双向 | 设备列表管理 |
| om.capability.* | 双向 | 能力配置管理 |

## 来源

- [[OTSL物模型设备交互协议]]