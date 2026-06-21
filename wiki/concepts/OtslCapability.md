---
title: OtslCapability
type: concept
created: 2026-06-20
tags: [能力定义, OTSL, Capability]
---

# OtslCapability

OTSL 能力元定义，描述设备的单一能力属性。

## 能力类型

| 类型 | 说明 | 示例 |
|------|------|------|
| property | 属性（可读写） | Power、Brightness |
| command | 命令（执行操作） | FindDevice |
| event | 事件（通知） | FaultAlarm |
| composite | 组合能力 | 包含多个子能力 |

## 关键字段

| 字段 | 类型 | 说明 |
|------|------|------|
| pid | string | 能力标识（UpperCamelCase） |
| type | string | property/command/event/composite |
| access | string | 访问权限 r/rw |
| dataType | string | bool/uint8/uint16/float/enum/struct/array/bitmap |
| range | object | 数值范围（min/max） |
| values | array | 枚举值列表 |
| default | any | 默认值 |

## 数据类型支持

- **基础类型**: bool, uint8, uint16, int8, float
- **复杂类型**: enum, struct, array, bitmap

## 来源

- [[OTSL物模型设备交互协议]]