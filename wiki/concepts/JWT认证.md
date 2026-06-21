---
title: JWT Token 认证
type: concept
created: 2026-06-20
tags: [认证, 安全, JWT, IoT]
---

# JWT Token 认证

MQTT 物联网设备使用的短期令牌认证方案。

## 认证流程

```
设备 → HTTPS POST → 认证中心 → 返回 JWT Token
设备 → TLS + JWT → MQTT Broker → 连接成功
```

## 特点

- **有效期**：7~10 天（短期令牌）
- **传输**：HTTPS 获取，MQTT CONNECT 报文中携带
- **架构**：认证与连接双阶段分离

## 优势

1. 避免设备存储长期密钥
2. 支持令牌失效和轮换
3. 与 TLS 结合提供端到端安全

## 来源

- [[http和mqtt接口设计方案v2]] - TLS + JWT 认证方案