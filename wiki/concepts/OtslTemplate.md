---
title: OtslTemplate
type: concept
created: 2026-06-20
tags: [模板, OTSL, Template]
---

# OtslTemplate

OTSL 品类模板，定义一类设备的基础能力集合。

## 模板结构

```
Template
├── templateId (模板唯一标识)
├── deviceType (设备类型)
├── subDeviceType (子设备类型)
├── pids (能力集合)
├── defaults (默认值)
└── capMappings (显式映射)
```

## 示例模板

```json
{
  "templateId": "ORV.LIGHT.CCT",
  "deviceType": "Light",
  "subDeviceType": "CCT",
  "pids": ["Power", "Brightness", "ColorTemp"]
}
```

## 作用

1. **标准化**：为同一品类设备提供统一能力定义
2. **复用性**：多个 Profile 可基于同一模板
3. **可维护**：模板变更自动影响所有派生 Profile

## 来源

- [[OTSL物模型设备交互协议]]