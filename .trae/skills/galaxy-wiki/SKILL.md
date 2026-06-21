---
name: "galaxy-wiki"
description: "银河智能家居知识库助手。调用此skill可查询设备配置、物模型定义、系统架构等信息，支持OTSL物模型、开关/灯/暖通设备查询。"
---

# Galaxy Wiki 知识库助手

银河智能家居知识库，为智能体提供设备配置和架构查询能力。

## 功能概览

1. **设备查询** - 查询开关、灯、传感器、暖通等设备的OTSL配置
2. **架构查询** - 查询系统架构、网络拓扑、协议栈信息
3. **接入指导** - 获取设备配置接入指南

## 使用方法

### 1. 查询设备信息

当用户询问设备配置时，按以下步骤操作：

```
步骤1: 读取 index.md 获取相关页面列表
路径: d:/workspace/Obsidian/Galaxy/index.md

步骤2: 读取相关wiki页面获取详细信息
路径: d:/workspace/Obsidian/Galaxy/wiki/sources/

步骤3: 综合信息并回答用户问题
```

### 2. 关键文件路径

```
d:/workspace/Obsidian/Galaxy/
├── index.md                    # 知识库索引
├── CLAUDE.md                  # 知识库使用规范
├── log.md                     # 操作日志
├── wiki/
│   ├── sources/               # 资料摘要
│   │   ├── OTSL开发配置目录.md
│   │   ├── 银河架构云端架构.md
│   │   ├── 银河新品方案以及项目计划.md
│   │   └── ...
│   ├── concepts/              # 概念定义
│   │   ├── OTSL物模型.md
│   │   ├── OtslCapability.md
│   │   ├── OtslTemplate.md
│   │   └── ...
│   └── synthesis/             # 综合分析
│       └── 银河系统架构分析.md
└── raw/sources/              # 原始资料
```

### 3. 常用查询示例

#### 查询开关设备
- 搜索关键词: `ORV.SW`、`开关`、`Switch`
- 相关页面: `欧瑞博设备物模型产品规范和标准.md`

#### 查询S350L集成空调
- 搜索关键词: `S350`、`ORV.HVAC.S350L`、`200000088B`
- 相关页面: `OTSL开发配置目录.md`

#### 查询系统架构
- 搜索关键词: `架构`、`拓扑`、`网关`
- 相关页面: `银河架构云端架构.md`、`银河系统架构分析.md`

### 4. 文件读取优先级

1. 先读取 `index.md` 获取内容概览
2. 根据类型选择对应目录:
   - Sources: `wiki/sources/`
   - Concepts: `wiki/concepts/`
   - Synthesis: `wiki/synthesis/`
3. 需要详细配置时再查询 `raw/sources/otsl-develop/`

### 5. 回答格式

回答时包含以下信息：
- **基本信息**: 设备名称、型号、协议
- **能力定义**: 包含的原子能力列表
- **协议映射**: 映射配置ID
- **接入流程**: 简要接入步骤
- **参考来源**: 相关wiki页面链接

## 注意事项

- 路径使用正斜杠 `/`
- 配置文件使用 JSON 格式时，说明关键字段
- 涉及多端点设备时，列出所有端点配置
- 保持回答简洁，突出关键参数

## 示例对话

**用户**: "查询S350L的配置"
**智能体**: 读取index.md → 定位OTSL开发配置目录 → 综合OTSL物模型规范 → 提供配置信息

## 扩展能力

如需更新知识库，可调用:
- `llm-wiki-ingest`: 摄入新资料
- `llm-wiki-query`: 执行复杂查询
- `llm-wiki-lint`: 健康检查
- `brainstorming`: 头脑风暴分析