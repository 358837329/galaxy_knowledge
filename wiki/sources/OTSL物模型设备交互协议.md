---
title: OTSL物模型设备交互协议（系统内部）
type: source
created: 2026-06-20
source: raw/sources/OTSL物模型设备交互协议（系统内部）.md
tags: [OTSL, 物模型, 设备协议, 物联网]
---

# OTSL物模型设备交互协议（系统内部）

## 概述

OTSL 物模型设备交互协议定义了 Launcher 与 DeviceEngine 之间的内部通信接口，用于设备控制、属性上报和配置管理。

## 要点总结

### 1. 协议架构

```
Launcher ↔ DeviceEngine
     ↑            ↑
   控制面       设备面
```

### 2. 核心接口

| 接口                      | 方向                    | 说明         |
| ----------------------- | --------------------- | ---------- |
| `om.prop.set`           | Launcher→DeviceEngine | 属性设置（设备控制） |
| `om.prop.upload`        | DeviceEngine→Launcher | 属性上报       |
| `om.device_list.get`    | Launcher→DeviceEngine | 获取设备列表     |
| `om.device_list.upload` | DeviceEngine→Launcher | 上报设备列表     |

### 3. 配置交互接口

| 接口 | 说明 |
|------|------|
| `om.capability.*` | 全局能力元定义 |
| `om.template.*` | 品类模板管理 |
| `om.profile.*` | 型号/Profile 实例化配置 |

### 4. 通用数据结构

所有接口外层字段统一为：
- `event`: 事件名
- `serial`: 流水号（全局唯一）
- `data`: 业务数据

### 5. 返回结果

- `errorCode`: 0=成功，>0=失败
- 失败时返回当前设备属性状态

## 关键实体

### Launcher
桌面端应用，负责发起控制请求和接收设备状态上报。

### DeviceEngine
设备引擎，负责设备管理、协议转换和状态维护。

## 核心概念

### OtslCapability
能力元定义，描述设备的属性、命令、事件等能力。

### OtslTemplate
品类模板，定义一类设备的基础能力集合。

### OtslProfile
型号配置，基于模板实例化的具体设备型号配置。

### Profile
设备型号的完整配置，包含协议类型、能力映射等信息。

## 配置结构

### OtslCapability 关键字段

| 字段 | 类型 | 说明 |
|------|------|------|
| pid | string | 能力标识（UpperCamelCase） |
| type | string | property/command/event/composite |
| access | string | 访问权限（r/rw） |
| dataType | string | bool/uint8/uint16/float/enum/struct/array |

### OtslTemplate 关键字段

| 字段 | 类型 | 说明 |
|------|------|------|
| templateId | string | 品类模板 ID（如 ORV.LIGHT.CCT） |
| deviceType | string | 设备类型 |
| pids | array | 模板基础能力集合 |

### OtslProfile 关键字段

| 字段 | 类型 | 说明 |
|------|------|------|
| profileId | string | Profile ID |
| templateId | string | 所属模板 ID |
| protocol | string | 协议类型（如 zigbee） |
| capMappings | object | 显式 Mapping 元数据 |

## 数据上报模式

### 全量上报 (full)
上报所有数据，用于初始化或全量同步。

### 增量上报 (delta)
仅上报变化部分，用于实时更新。

## 来源

- Source: raw/sources/OTSL物模型设备交互协议（系统内部）.md