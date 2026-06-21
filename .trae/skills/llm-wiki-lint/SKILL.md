---
name: "llm-wiki-lint"
description: "Performs health checks on the LLM Wiki. Detects contradictions, stale claims, orphan pages, missing cross-references, and data gaps. Invoke periodically to maintain wiki health."
---

# LLM Wiki Lint Skill

对 wiki 进行健康检查和维护。

## 功能

- 检测页面间的矛盾
- 识别过时信息
- 发现孤立页面（无入链）
- 找出缺少独立页面的重要概念
- 检查缺失的交叉引用
- 识别可填充的数据空白

## 检查清单

### 矛盾检测
- 同一实体在不同页面的描述不一致
- 时间线冲突
- 数值/事实矛盾

### 过时检查
- 被新来源取代的旧声明
- 过期的链接或引用

### 结构检查
- 孤立页面（无 inbound links）
- 重要概念缺少独立页面
- 缺失的交叉引用

### 内容检查
- 数据空白（可通过网络搜索填充）
- 需要进一步研究的问题

## 工作流程

1. **扫描所有页面**: 遍历 wiki 目录
2. **分析关系**: 使用 index.md 和图视图
3. **生成报告**: 列出问题和建议
4. **建议行动**: 提出修复方案和进一步研究的问题

## 调用场景

- 用户说："检查一下 wiki 的健康状况"
- 用户说："帮我做个 lint"
- 定期维护（建议每周或每月一次）
- wiki 增长到一定规模后

## 输出格式

```markdown
## Lint 报告 - YYYY-MM-DD

### 发现的问题

**矛盾**:
- [页面A] 与 [页面B] 在 X 方面存在矛盾

**过时信息**:
- [页面C] 的声明可能已被新来源取代

**孤立页面**:
- [页面D] 没有入链

**建议**:
- 考虑为概念 X 创建独立页面
- 建议搜索来源以填补数据空白 Y
```

## 注意事项

- Lint 报告仅供参考，由用户决定优先级
- 可以逐步修复问题，无需一次性解决全部