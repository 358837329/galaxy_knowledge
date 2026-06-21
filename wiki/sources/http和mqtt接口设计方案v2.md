---
title: HTTP和MQTT接口设计方案v2
type: source
created: 2026-06-20
source: raw/sources/http和mqtt接口设计方案v2.md
tags: [MQTT, HTTP, IoT, 物联网, 接口设计]
---

# HTTP和MQTT接口设计方案v2

## 概述

物联网设备的 HTTP 和 MQTT 双协议接口设计方案，实现设备的数据上报和实时控制。

## 要点总结

### 1. MQTT 协议特性
- 轻量级消息传输协议，支持 QoS 0、1、2
- 基于发布/订阅模式，异步消息传输
- 支持 Clean Session，持续会话感知
- MQTT 3.1.1 是物联网环境最常用版本

### 2. 认证方案：TLS + JWT
- **双阶段设计**：认证与连接分离
  - 阶段一：设备通过 HTTPS 获取短期 JWT Token
  - 阶段二：使用 TLS 连接 MQTT Broker，携带 JWT 凭证
- Token 有效期：7~10 天
- X.509 证书实现 TLS 双向认证

### 3. MQTT 保活机制
- 心跳周期建议：60 秒
- 离线判定：1.5 倍心跳周期未收到消息
- 示例：60s 心跳 → 90s 判定离线

### 4. 通用数据结构
```json
{
  "requestId": "唯一流水号",
  "time": 毫秒时间戳,
  "sys": { "ack": 1 },
  "data": {}
}
```

### 5. 设备拓扑管理
| 操作   | Topic                                      |
| ---- | ------------------------------------------ |
| 添加设备 | `/sys/${modelId}/${UID}/thing/topo/add`    |
| 删除设备 | `/sys/${modelId}/${UID}/thing/topo/delete` |

## 关键人物/实体

- **认证中心** (`AuthSrv`)：提供 JWT Token 获取接口
- **MQTT Broker**：消息转发中枢
- **网关设备**：支持 MQTT 的主设备
- **子设备**：通过网关管理的从属设备

## 核心概念

- **QoS (Quality of Service)**：消息服务质量等级
- **Clean Session**：MQTT 会话清理标志
- **X.509 证书**：TLS 双向认证标准
- **JWT Token**：JSON Web Token 用于身份认证
- **拓扑关系 (Topo)**：设备间的父子从属关系
- **requestId**：消息唯一追踪标识

## 请求响应模式

```
设备请求 → Topic: req/device_xxx/data
服务端响应 → Topic: resp/device_xxx
通过 requestId 关联请求与响应
```

## 技术要点

1. **协议选择**：数据上报用 MQTT，控制用 HTTP/MQTT
2. **安全设计**：TLS 加密 + JWT 时效性令牌
3. **可靠性**：QoS 级别保障消息送达
4. **扩展性**：支持全球多区域接入点

## 相关资料

- 涂鸦、阿里等 IoT 平台 MQTT 实现参考（目前主要支持到 QoS 1）

---

_Source: raw/sources/http和mqtt接口设计方案v2.md_