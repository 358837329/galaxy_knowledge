---
title: OtslProfile
type: concept
created: 2026-06-20
tags: [Profile, OTSL, 设备型号]
---

# OtslProfile

OTSL 型号配置，基于模板实例化的具体设备型号配置。

## Profile 结构

```
Profile
├── profileId (型号唯一标识)
├── templateId (所属模板)
├── protocol (协议类型)
├── pids (能力列表)
├── defaults (型号默认值)
├── overrides (覆盖项)
├── disabledPids (禁用能力)
└── capMappings (协议映射)
```

## 协议类型

| 协议 | 说明 |
|------|------|
| zigbee | Zigbee 协议设备 |
| wifi | WiFi 协议设备 |
| uart | UART 串口协议 |

## 关键特性

- **协议适配**：定义设备与云端的协议映射
- **型号定制**：支持同一模板下不同型号的差异化配置
- **能力禁用**：可禁用模板中的特定能力

## 来源

- [[OTSL物模型设备交互协议]]