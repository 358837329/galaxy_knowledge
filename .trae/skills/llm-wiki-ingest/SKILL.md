---
name: "llm-wiki-ingest"
description: "Ingests new source documents into the LLM Wiki. Reads source, extracts key info, creates summary pages, updates index, and logs the action. Invoke when user adds new documents to raw/sources/."
---

# LLM Wiki Ingest Skill

处理新资料的摄入工作流。

## 功能

- 读取原始资料文件
- 提取关键信息和要点
- 在 wiki/sources/ 创建摘要页面
- 更新 index.md 目录
- 更新相关的 entity/concept 页面
- 在 log.md 记录操作

## 工作流程

1. **读取资料**: 读取 raw/sources/ 中的新文件
2. **提取要点**: 与用户讨论关键收获
3. **创建摘要**: 在 wiki/sources/ 创建摘要页面
4. **更新索引**: 更新 index.md 添加新条目
5. **关联更新**: 更新相关的 entity/concept 页面
6. **记录日志**: 在 log.md 追加记录

## 页面格式

```markdown
---
title: 资料标题
type: source
created: YYYY-MM-DD
source: raw/sources/filename.md
tags: []
---

# 资料标题

## 要点总结

## 关键人物/实体

## 核心概念

## 重要引用
```

## 调用场景

- 用户说："请处理这个新资料"
- 用户说："帮我把这篇文章加入 wiki"
- 用户将文件放入 raw/sources/ 目录后

## 注意事项

- 确保原始资料文件存在于 raw/sources/
- 保持与现有 wiki 内容的一致性
- 更新相关实体和概念页面的交叉引用