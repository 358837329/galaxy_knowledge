---
name: "iot-knowledge-base"
description: "IoT设备知识库查询工具。提供开关、灯、传感器、暖通等设备的OTSL配置查询、系统架构说明和接入指南。Invoke when user asks about device specs, OTSL configs, or system architecture for smart home products."
---

# IoT Knowledge Base

通用IoT设备知识库，支持银河系统所有设备的配置查询。

## Quick Start

### 文件位置
```
主目录: d:/workspace/Obsidian/Galaxy/
索引:   index.md
规范:   CLAUDE.md
```

### 查询流程
```
1. Read index.md → Find relevant pages
2. Read wiki/sources/*.md or wiki/concepts/*.md
3. Synthesize and answer
```

## 常用查询

| 设备类型 | 搜索关键词 | 来源页面 |
|----------|------------|----------|
| 开关 | ORV.SW, Switch, Keys | 欧瑞博设备物模型产品规范和标准.md |
| 灯 | ORV.LIGHT, Brightness | 欧瑞博设备物模型产品规范和标准.md |
| 暖通空调 | S350, ORV.HVAC | OTSL开发配置目录.md |
| 地暖 | FloorHeat, EP2 | ORV.HVAC.INTEGRATED |
| 系统架构 | 架构, 拓扑, gateway | 银河系统架构分析.md |

## 设备配置模板

### 开关 (ORV.SW.*)
- 1K/2K/3K/4K 按键开关
- 6K4R/8K4R 多键多继电器
- 继电器可配置为Light/Fan/Curtain负载

### 集成空调 (ORV.HVAC.INTEGRATED)
- EP1: 空调 (AirConditioner)
- EP2: 地暖 (FloorHeating)
- EP3: 新风 (FreshAir)
- EP4: 热水器 (WaterHeater)
- EP5: 主机 (HvacHost)

## 回答格式

```markdown
## [设备名称]

**基本信息**
- modelId: xxx
- profileId: ORV.XXX
- protocol: zigbee/uart/wifi

**能力列表**
- Power, Brightness, ...

**协议映射**
- MAP.Power.ZB.Std

**接入步骤**
1. ...
2. ...

参考: [[页面名称]]
```

## 调用其他Skills

- `galaxy-wiki`: 详细知识库使用指南
- `llm-wiki-ingest`: 添加新资料到知识库
- `llm-wiki-query`: 复杂查询分析
- `llm-wiki-lint`: 知识库健康检查