---
title: OTSL 物模型
type: concept
created: 2026-06-20
tags: [OTSL, 物模型, 协议]
---

# OTSL 物模型

OTSL (Orvibo Thing Specification Language) 是欧瑞博定义的物联网设备物模型规范。

## 核心架构

```
Capability（能力） → Template（模板） → Profile（型号） → Device（设备）
```

## 层次关系

| 层次 | 说明 | 作用 |
|------|------|------|
| Capability | 能力元定义 | 描述单一能力（如 Power、Brightness） |
| Template | 品类模板 | 定义一类设备的基础能力集合 |
| Profile | 型号配置 | 具体设备型号的实例化配置 |
| Device | 设备实例 | 实际运行的设备对象 |

## 特点

- **模块化**：能力可复用，跨设备共享
- **标准化**：统一的数据结构和接口
- **可扩展**：支持增量和全量更新
- **分层设计**：从抽象到具体的渐进式定义

## 来源

- [[OTSL物模型设备交互协议]]