# Index

> LLM Wiki 内容目录，按类型组织

## Wiki 页面

### Entities (`/wiki/entities/)
_人物、地点、组织等实体_

- (empty)

### Concepts (`/wiki/concepts/)
_主题、理论、方法等概念_

- [QoS](wiki/concepts/QoS.md) - MQTT 消息服务质量等级 (0, 1, 2)
- [JWT认证](wiki/concepts/JWT认证.md) - 短期令牌认证方案
- [X509证书](wiki/concepts/X509证书.md) - TLS 双向认证
- [设备拓扑关系](wiki/concepts/设备拓扑关系.md) - 设备父子从属关系管理
- [MQTT保活机制](wiki/concepts/MQTT保活机制.md) - Keep Alive 心跳机制
- [OTSL物模型](wiki/concepts/OTSL物模型.md) - OTSL 物模型规范
- [OtslCapability](wiki/concepts/OtslCapability.md) - 能力元定义
- [OtslTemplate](wiki/concepts/OtslTemplate.md) - 品类模板
- [OtslProfile](wiki/concepts/OtslProfile.md) - 型号配置
- [DeviceEngine](wiki/concepts/DeviceEngine.md) - 设备引擎
- [设备绑定流程](wiki/concepts/设备绑定流程.md) - 设备与面板绑定过程
- [4G模块架构](wiki/concepts/4G模块架构.md) - 4G暖通设备管理架构
- [小欧管家](wiki/concepts/小欧管家.md) - 语音交互入口，家庭AI中枢
- [上下文记忆](wiki/concepts/上下文记忆.md) - 连续对话语义承接能力
- [就近唤醒](wiki/concepts/就近唤醒.md) - 多设备场景下的唤醒决策

### Sources (`/wiki/sources/`)
_资料摘要_

- [HTTP和MQTT接口设计方案v2](wiki/sources/http和mqtt接口设计方案v2.md) - HTTP和MQTT双协议接口设计，要点：TLS+JWT认证、设备拓扑管理
- [OTSL物模型设备交互协议](wiki/sources/OTSL物模型设备交互协议.md) - Launcher与DeviceEngine内部通信协议
- [4G模块暖通设备创建与绑定流程](wiki/sources/4G模块暖通设备创建与绑定流程.md) - 4G模块暖通设备的创建与绑定流程
- [小欧管家产品功能定义PRD](wiki/sources/小欧管家产品功能定义PRD.md) - 小欧管家语音交互产品定义
- [小欧管家产品详细设计](wiki/sources/小欧管家产品详细设计.md) - 小欧管家详细产品设计文档
- [小欧管家语音详细产品设计](wiki/sources/小欧管家语音详细产品设计.md) - 730版本语音产品设计
- [OTSL开发配置目录](wiki/sources/OTSL开发配置目录.md) - OTSL物模型开发配置文件集合
- [银河新品方案以及项目计划](wiki/sources/银河新品方案以及项目计划.md) - 银河系列新品方案和项目时间规划
- [银河架构云端架构](wiki/sources/银河架构云端架构.md) - 银河架构云端微服务架构设计
- [欧瑞博设备物模型产品规范和标准](wiki/sources/欧瑞博设备物模型产品规范和标准.md) - OTSL物模型产品规范标准
- [欧瑞博物模型完整设计文档](wiki/sources/欧瑞博物模型完整设计文档.md) - OTSL完整设计文档

### Synthesis (`/wiki/synthesis/`)
_综合分析_

- [银河系统架构分析](wiki/synthesis/银河系统架构分析.md) - 银河系统整体架构、网络拓扑、OTSL物模型架构

---

## 集成技能

| 技能 | 描述 |
|------|------|
| **llm-wiki-ingest** | 处理新资料摄入工作流 |
| **llm-wiki-query** | 查询 wiki 内容并生成综合回答 |
| **llm-wiki-lint** | 对 wiki 进行健康检查 |
| **brainstorming** | 头脑风暴和创意思考 |
| **galaxy-wiki** | 银河知识库助手，查询设备配置和架构 |
| **iot-knowledge-base** | 通用IoT设备知识库，支持OTSL配置查询 |

---

## 统计

| 类型 | 数量 |
|------|------|
| Entities | 0 |
| Concepts | 15 |
| Sources | 11 |
| Synthesis | 1 |
| **总计** | **27** |

_Last updated: 2026-06-20_