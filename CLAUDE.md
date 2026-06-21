# CLAUDE.md - LLM Wiki Schema

> 基于 karpathy's LLM Wiki 模式: https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f

## 三层架构

1. **Raw Sources** (`/raw/`) - 原始资料，不可变
   - 来源文件存入 `raw/sources/`
   - 图片等资源存入 `raw/assets/`

2. **Wiki** (`/wiki/`) - LLM 生成和维护的内容
   - `entities/` - 实体页面（人物、地点、组织等）
   - `concepts/` - 概念页面（主题、理论、方法）
   - `sources/` - 资料摘要页面
   - `synthesis/` - 综合分析页面

3. **Schema** (本文件) - LLM 的行为规范

## 核心原则

- **Wiki 是持久化的、累积的知识库**
- LLM 负责维护：总结、交叉引用、归档、更新
- 人类负责：策源、探索、提问、方向把控
- 好的回答应该归档回 wiki，形成复利

## 工作流

### Ingest（新资料摄入）

1. 将新 source 放入 `raw/sources/`
2. LLM 阅读并提取关键信息
3. 在 `wiki/sources/` 创建摘要页面
4. 更新 `index.md` 目录
5. 更新相关 entity/concept 页面
6. 在 `log.md` 记录

### Query（查询）

1. 先读 `index.md` 找到相关页面
2. 深入阅读相关页面
3. 综合回答，引用来源
4. 有价值的回答归档到 wiki

### Lint（健康检查）

定期检查：
- 页面间矛盾
- 过时信息
- 孤立页面（无 inbound links）
- 缺失交叉引用
- 数据空白

## 页面格式

```markdown
---
title: 页面标题
type: entity|concept|source|synthesis
created: YYYY-MM-DD
tags: [tag1, tag2]
---

# 页面标题

内容...
```

## 集成的 Skills

### llm-wiki-ingest
**功能**: 处理新资料摄入工作流
**触发场景**: 用户添加新文件到 raw/sources/ 或要求处理新资料

### llm-wiki-query
**功能**: 查询 wiki 内容并生成综合回答
**触发场景**: 用户提问关于 wiki 内容的问题

### llm-wiki-lint
**功能**: 对 wiki 进行健康检查
**触发场景**: 用户要求检查 wiki 健康状况或定期维护

### brainstorming
**功能**: 头脑风暴和创意思考
**触发场景**: 用户需要创意生成、问题解决或规划帮助

## 技能调用指南

| 技能 | 触发关键词 | 典型场景 |
|------|-----------|---------|
| ingest | "处理新资料"、"加入 wiki"、"摄入" | 添加新文章、论文、笔记 |
| query | "总结"、"比较"、"分析"、"解释" | 查询 wiki 内容 |
| lint | "健康检查"、"lint"、"检查" | 定期维护 wiki |
| brainstorming | "头脑风暴"、"想法"、"解决"、"规划" | 创意思考、问题解决 |

## 文件说明

- `index.md` - 内容目录，按类型组织
- `log.md` - 时间线日志，格式: `## [YYYY-MM-DD] type | Title`