---
title: OTSL开发配置目录（otsl-develop）
type: source
created: 2026-06-20
source: raw/sources/otsl-develop/
tags: [OTSL, 物模型, 开发配置, 设备型号]
---

# OTSL开发配置目录（otsl-develop）

## 概述

OTSL（Orvibo Thing Specification Language）开发配置目录，包含完整的物模型能力定义、协议映射、品类模板和设备型号配置。

## 目录结构

```
otsl-develop/
├── caps/              # 能力元定义（86个）
├── i18n/              # 国际化配置
│   └── zh-CN.json
├── mappings/          # 协议映射配置
│   ├── uart/          # UART协议映射（37个）
│   ├── wifi/          # WiFi协议映射（2个）
│   └── zigbee/        # Zigbee协议映射（16个）
├── profiles/          # 设备型号配置（48个）
│   ├── curtains/      # 窗帘型号（5个）
│   ├── hvac/          # 暖通型号（2个）
│   ├── lights/        # 灯型号（14个）
│   ├── panel/         # 面板型号（2个）
│   └── switches/      # 开关型号（24个）
├── templates/         # 品类模板（32个）
├── capIdMap.json      # 能力ID映射
├── manifest.json      # 版本包清单
└── modelRegistry.json # 型号注册中心
```

## 核心统计

| 类别 | 数量 |
|------|------|
| 能力定义 (caps) | 86 |
| Zigbee映射 | 16 |
| UART映射 | 37 |
| WiFi映射 | 2 |
| 品类模板 | 32 |
| 设备型号 | 48 |

## 版本信息

- **pkgVersion**: 1.1.0
- **releaseChannel**: stable
- **releasedAt**: 2026-06-17
- **minGatewayFw**: 1.0.0

## 兼容性策略

- **规则**: additive-only（增量式）
- **原则**: 已发布的 (pid,capId) 永不变更
- **破坏性变更**: 走新 capId/新 mappingId/新 profileId + 旧条目 deprecated

## 设备型号分类

### 灯类（14款）
- 11款 CCT 调光调色灯
- 3款 DIM 调光灯

### 开关类（24款）
| 系列 | 型号 |
|------|------|
| C1系列 | 1K、2K、3K |
| GAUSS系列 | 1K、2K、3K、4K |
| MIX.FB系列 | 1K、2K、3K |
| MIX.TL系列 | 1K、2K、3K、4K |
| BACH系列 | 4K、8K |
| S1系列 | 2K、4K、8K |
| TP系列 | 1K、2K、3K |
| INWALL.SF | 2R |
| HIDDEN.NW | 4K3R |
| RELAY.UART | 继电器 |

### 暖通集成（2款）
| modelId | profileId | 产品名称 |
|---------|-----------|----------|
| 200000088B | ORV.HVAC.S350L | 欧瑞博集成空调 S350L |
| 2000000891 | ORV.HVAC.V180PRO | 欧瑞博集成空调 V180 Pro |

### 窗帘电机（5款）
- MOTOR 系列（3款）
- SHEER 系列（1款）
- TUBULAR 系列（1款）

### 中控面板（2款）
- MIXPAD M2400000848
- MIXPAD M2400000849

## 能力定义分类

### 空调相关
- AcFanLevel、AcFanMode、AirConFanSpeed、AirConMode、CompressorFreq
- CurrentTemp、TargetTemp、Temperature

### 照明相关
- Brightness、ColorMode、ColorRGB、ColorTemp、LightScene、Power

### 窗帘相关
- CurtainAction、CurtainAngle、CurtainLimitSet、CurtainMicroAdjust
- CurtainPanelWidth、CurtainPosition、CurtainReverse、CurtainType

### 传感器相关
- BatteryLevel、CO2、ContactState、Humidity、Illuminance、LowBattery
- Motion、PM25、Presence、PresenceDistance、PresenceSensitivity、SmokeAlarm

### 安全相关
- ChildLock、FaultAlarm、FaultCode、SosAlarm、TamperAlarm

### 热水器相关
- WaterForceHeat、WaterHeatTimeLeft、WaterMode、WaterRemain、WaterSterilize
- WaterTemp、WaterWorkState、ZeroColdWater、ZeroColdWaterDuration

## 协议映射

### UART 映射（37个）
主要用于暖通设备、热水器等串口设备的协议转换

### Zigbee 映射（16个）
主要用于灯、窗帘、传感器等 Zigbee 设备

### WiFi 映射（2个）
- Music
- VoiceAssistant

## 品类模板

| 模板ID | 品类 |
|--------|------|
| ORV.AIRCON | 空调 |
| ORV.CURTAIN.* | 窗帘系列（7种） |
| ORV.FAN | 风扇 |
| ORV.FRESHAIR | 新风 |
| ORV.HEATING | 地暖 |
| ORV.HVAC.INTEGRATED | 暖通集成 |
| ORV.LIGHT.* | 灯系列（4种） |
| ORV.SENSOR.* | 传感器系列（4种） |
| ORV.SW.* | 开关系列（10种） |
| ORV.WATERHEATER | 热水器 |

## 参考

- [[OTSL物模型]]
- [[OtslCapability]]
- [[OtslTemplate]]
- [[OtslProfile]]