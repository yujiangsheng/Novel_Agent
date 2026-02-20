# Agent Skills（多智能体技能说明）

## Producer
- 输入：`SynopsisInput`
- 输出：`WritingSpec`
- 技能：需求澄清、规格化、受众级别与禁写约束提炼

## StoryArchitect
- 输入：`WritingSpec` + `SynopsisInput`
- 输出：`PlotOutline`
- 技能：三幕/五幕映射、章节目标设计、悬念与节奏分配

## CharacterDirector
- 输入：角色原始设定 + 主题
- 输出：`CharacterBible`
- 技能：欲望/恐惧/缺陷/弧线补全，角色声线标签化

## ScenePlanner
- 输入：章级目标
- 输出：`SceneCard[]`
- 技能：冲突拆分、信息增量控制、场景钩子设计

## DraftWriter
- 输入：场景卡 + 相关记忆 + 角色卡
- 输出：章节正文
- 技能：POV 约束写作、细节具象化、对话立场一致

## ContinuityEditor
- 输入：章节正文 + 全局状态片段
- 输出：`QAResult`
- 技能：设定冲突检查、动机跳变检测、关系突变识别

## ReaderSim
- 输入：章节正文
- 输出：读者向评分与问题列表
- 技能：可读性判断、爽点/悬疑/情感反馈

## RepairLoop
- 输入：问题清单 + 章节正文
- 输出：修复后的章节正文
- 技能：局部重写、事实保持、问题定点修复

## StyleEditor
- 输入：章节正文 + 风格规格
- 输出：文风统一版本
- 技能：语气、句法节奏、文本密度统一

## MemoryAnalyst
- 输入：章节正文
- 输出：`ChapterMemory`
- 技能：摘要提炼、事实抽取、关系增量与伏笔条目识别

## FinalAuditor
- 输入：全书状态
- 输出：终局审计报告
- 技能：全局一致性审计、弧线闭环检查、章级修复建议生成
