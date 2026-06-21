---
name: "llm-wiki-query"
description: "Queries the LLM Wiki by searching index.md for relevant pages, reading them, and synthesizing answers with citations. Invoke when user asks questions about wiki content."
---

# LLM Wiki Query Skill

查询 wiki 内容并生成综合回答。

## 功能

- 搜索 index.md 找到相关页面
- 深入阅读相关 wiki 页面
- 综合多个来源生成回答
- 添加引用和来源标注
- 将有价值的回答归档回 wiki

## 工作流程

1. **搜索索引**: 读取 index.md 找到相关页面
2. **收集信息**: 读取所有相关的 wiki 页面
3. **综合分析**: 整合信息生成回答
4. **添加引用**: 标注信息来源
5. **归档回答**: 将有价值的回答保存到 wiki/synthesis/

## 输出格式

根据问题类型，回答可以是：
- Markdown 页面
- 比较表格
- 幻灯片（Marp）
- 图表
- 思维导图

## 调用场景

- 用户提问关于 wiki 内容的问题
- 用户说："帮我总结一下..."
- 用户说："比较一下..."
- 用户需要综合多个来源的信息

## 核心原则

**好的回答应该归档回 wiki** - 有价值的分析、比较、发现不应该消失在聊天记录中，而应该成为 wiki 的一部分。

## 注意事项

- 确保引用来源清晰可追溯
- 保持回答与 wiki 内容一致
- 将有价值的回答作为新页面归档