# State Schema

统一状态定义在 `src/novel_agent/models.py`。

## 核心对象

- `WritingSpec`: 写作约束（篇幅、章数、POV、风格）
- `CharacterCard`: 人物卡（动机/欲望/恐惧/弧线/语气）
- `RelationshipEdge`: 关系边（信任/敌意/吸引/债务等）
- `WorldRules`: 世界规则与禁忌
- `PlotOutline`: 全书-章节大纲
- `TimelineEvent`: 事件时间线（当前版本为预留字段）
- `ForeshadowItem`: 伏笔账本条目
- `ChapterMemory`: 每章记忆快照
- `QAResult`: 每章质量报告
- `NovelState`: 全工程状态容器
- `NovelState.rolling_summary`: 全书滚动摘要（跨章一致性记忆）

## 状态演进（章级）

1. 生成章节正文
2. QA/读者评分/修复
3. MemoryAnalyst 提炼：
   - `summary`
   - `new_facts`
   - `relationship_deltas`
   - `foreshadow_adds`
   - `foreshadow_payoffs`
4. 更新：
   - `relationship_graph`
   - `foreshadow_ledger`
   - `chapter_memories`
   - `chapter_drafts`
   - `qa_reports`

## 设计注意

- 关系值范围归一为 [-1, 1]
- 评分范围归一为 [0, 10]
- 伏笔提示强度范围 [0, 1]
