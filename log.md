# Log

> LLM Wiki 操作日志（按时间倒序）

---

## [2026-06-20] synthesis | 银河系统架构分析

**Source**: 查询知识库，综合 [[银河架构云端架构]] [[银河新品方案以及项目计划]] [[欧瑞博物模型完整设计文档]]

**Summary**:
- 创建综合分析页面：[[银河系统架构分析]]
- 包含7个架构图：整体架构、云端微服务、OTSL物模型、网络拓扑、地产项目拓扑、S350五端点、协议栈
- 更新 index.md

---

## [2026-06-20] ingest | 批量资料摄入

**Source**: raw/sources/*.md

**Summary**:
- 创建资料摘要：[[银河新品方案以及项目计划]]
- 创建资料摘要：[[银河架构云端架构]]
- 创建资料摘要：[[欧瑞博设备物模型产品规范和标准]]
- 创建资料摘要：[[欧瑞博物模型完整设计文档]]
- 更新 index.md

---

## [2026-06-20] ingest | OTSL开发配置目录

**Source**: raw/sources/otsl-develop/

**Summary**:
- 创建资料摘要：[[OTSL开发配置目录]]
- 更新 index.md

---

## [2026-06-20] ingest | 小欧管家语音详细产品设计（730）

**Source**: raw/sources/小欧管家语音详细产品设计（730）.md

**Summary**:
- 创建资料摘要：[[小欧管家语音详细产品设计]]
- 更新 index.md

---

## [2026-06-20] ingest | 小欧管家产品详细设计

**Source**: raw/sources/小欧管家产品详细设计.md

**Summary**:
- 创建资料摘要：[[小欧管家产品详细设计]]
- 更新 index.md

---

## [2026-06-20] ingest | 小欧管家产品功能定义PRD

**Source**: raw/sources/小欧管家产品功能定义PRD.md

**Summary**:
- 创建资料摘要：[[小欧管家产品功能定义PRD]]
- 创建概念页面：
  - [[小欧管家]] - 语音交互入口，家庭AI中枢
  - [[上下文记忆]] - 连续对话语义承接能力
  - [[就近唤醒]] - 多设备场景下的唤醒决策
- 更新 index.md

---

## [2026-06-20] ingest | 4G模块暖通设备创建与绑定流程

**Source**: raw/sources/4G模块暖通设备创建与绑定流程.md

**Summary**:
- 创建资料摘要：[[4G模块暖通设备创建与绑定流程]]
- 创建概念页面：
  - [[设备绑定流程]] - 设备与面板绑定过程
  - [[4G模块架构]] - 4G暖通设备管理架构
- 更新 index.md

---

## [2026-06-20] ingest | OTSL物模型设备交互协议

**Source**: raw/sources/OTSL物模型设备交互协议（系统内部）.md

**Summary**:
- 创建资料摘要：[[OTSL物模型设备交互协议]]
- 创建概念页面：
  - [[OTSL物模型]] - OTSL 物模型规范
  - [[OtslCapability]] - 能力元定义
  - [[OtslTemplate]] - 品类模板
  - [[OtslProfile]] - 型号配置
  - [[DeviceEngine]] - 设备引擎
- 更新 index.md

---

## [2026-06-20] ingest | HTTP和MQTT接口设计方案v2

**Source**: raw/sources/http和mqtt接口设计方案v2.md

**Summary**:
- 创建资料摘要：[[http和mqtt接口设计方案v2]]
- 创建概念页面：
  - [[QoS]] - MQTT 消息服务质量等级
  - [[JWT认证]] - 短期令牌认证方案
  - [[X509证书]] - TLS 双向认证
  - [[设备拓扑关系]] - 设备父子从属关系
  - [[MQTT保活机制]] - Keep Alive 心跳机制
- 更新 index.md

---

## [2026-06-20] init | 初始化 LLM Wiki

- 根据 karpathy's LLM Wiki 模式创建基础结构
- 创建目录：raw/sources, raw/assets, wiki/entities, wiki/concepts, wiki/sources, wiki/synthesis
- 创建 CLAUDE.md (Schema)
- 创建 index.md (目录)
- 创建 log.md (日志)

---

## [2026-06-20] schema | CLAUDE.md 已更新

更新了 Schema 配置，添加：
- 集成的 Skills 列表
- 技能调用指南

---

## [2026-06-20] skill | 创建 Brainstorming Skill

创建了头脑风暴技能，支持：
- 思维导图
- SWOT 分析
- 创意生成
- 问题解决

---

## [2026-06-20] skill | 创建 LLM Wiki Skills

创建了三个核心技能：
- **llm-wiki-ingest** - 新资料摄入
- **llm-wiki-query** - 内容查询
- **llm-wiki-lint** - 健康检查

---

## [2026-06-20] schema | CLAUDE.md 已创建

LLM Wiki Schema 规范已建立，定义了：
- 三层架构（Raw Sources / Wiki / Schema）
- Ingest / Query / Lint 工作流
- 页面格式和文件组织
