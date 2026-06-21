---
title: QoS (Quality of Service)
type: concept
created: 2026-06-20
tags: [MQTT, IoT, 协议]
---

# QoS (Quality of Service)

MQTT 协议的消息服务质量等级，用于确定消息传递的可靠性。

## 等级说明

| 等级 | 名称 | 描述 | 适用场景 |
|------|------|------|---------|
| QoS 0 | At Most Once | 最多发送一次，不确认 | 非关键数据，如传感器周期性上报 |
| QoS 1 | At Least Once | 至少到达一次，可能重复 | 需要确认的消息，如命令下发 |
| QoS 2 | Exactly Once | 恰好到达一次 | 支付、计费等精确一次场景 |

## 注意事项

- MQTT SUB QoS 不支持，以发送方（PUB）指定的 QoS 为准
- 目前涂鸦、阿里等 IoT 平台主要支持到 QoS 1

## 来源

- [[http和mqtt接口设计方案v2]] - MQTT 协议规范