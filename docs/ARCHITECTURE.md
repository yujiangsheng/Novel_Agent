# Architecture

本项目采用 **Pipeline + Shared State** 架构，而非单次长上下文生成。

如需模块职责细节，请配合阅读 [AGENT_SKILLS.md](AGENT_SKILLS.md) 与 [STATE_SCHEMA.md](STATE_SCHEMA.md)。

## 1. 高层数据流

1. 输入 `SynopsisInput`（结构化梗概）
2. `Producer` 生成 `WritingSpec`
3. `StoryArchitect` 生成 `PlotOutline`
4. `CharacterDirector` 构建 `CharacterBible`
5. 逐章执行：
   - `ScenePlanner` 章→场景
   - `DraftWriter` 场景→正文
   - `ContinuityEditor` + `ReaderSim` 评估
   - `RepairLoop` 局部回写
   - `StyleEditor` 风格统一
   - `MemoryAnalyst` 提炼章末记忆
6. 状态写回 `NovelState`
7. `FinalAuditor` 全书审计，可触发自动章级回写

## 2. 核心设计原则

- **状态外置**：所有关键事实写入 `NovelState` 与向量库，不依赖模型短期记忆。
- **分层规划**：全书→章→场景，避免正文漂移。
- **局部修复**：优先修复有问题章节，而不是全书重写。
- **可审计性**：每章报告 + 全书报告，支持回溯。

## 3. 目录分层

- `src/novel_agent/agents`: 多智能体角色
- `src/novel_agent/pipeline`: 编排与修复循环
- `src/novel_agent/state`: 结构化状态更新与持久化
- `src/novel_agent/memory`: 检索与记忆写入
- `src/novel_agent/llm`: 本地模型适配
- `docs`: 架构、状态、示例、排障文档

## 4. 并行策略（MVP-3.5）

- 并行仅用于同批次章节的 **草稿生成阶段**。
- QA、关系图更新、伏笔账本更新仍按章节顺序串行，确保因果一致。

## 5. 终局审计策略

- 生成 `reports/final_audit.json`
- 如启用自动修复：按 `chapter_level_repairs` 修复有限章节
- 可选执行二次审计：`reports/final_audit_post_repair.json`

## 6. 隐私控制

- 通过 `privacy` 配置可控制是否落盘日志、状态、章节与报告。
- 在严格模式下可强制本地 LLM 并禁用向量记忆持久化。
