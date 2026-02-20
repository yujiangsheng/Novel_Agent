# Novel Agent

本项目是一个 **本地 LLM + Agentic Pipeline** 的自动小说生成系统：
- 输入结构化梗概（人物、关系、世界观、主题、风格）
- 输出章节正文、状态库、章级 QA、全书审计
- 支持终局问题自动回写与二次审计
- 可选联网知识检索（与本地 RAG 融合）
- 内置滚动摘要记忆，增强长上下文一致性
- 支持章节最小篇幅扩写，保证内容充实

> 默认仅允许本地模型端点（`allow_remote: false`），防止内容外泄。

## 快速开始

1) 安装依赖

```bash
python -m pip install -e .
```

2) 准备本地模型（例如 Ollama + qwen2.5）

3) 运行（建议先用快速调试配置）

```bash
python -m novel_agent.cli run \
  --config configs/config.quick-debug.yaml \
  --input examples/synopsis.sample.json \
  --output runs/quick
```

4) 查看报告

```bash
python -m novel_agent.cli report --output runs/quick
```

## 常用配置

- `configs/config.quick-debug.yaml`：快速验证（小体量）
- `configs/config.full-production.yaml`：长篇生成（并行草稿 + 终局回写）
- `configs/config.example.yaml`：基础模板
- `configs/config.privacy-strict.yaml`：严格隐私模式（本地强制 + 不落盘）

关键开关：
- `knowledge.enable_web_search`：信息不足时联网检索补充事实
- `pipeline.enforce_min_chapter_words` + `writing.min_chapter_words`：强制章节长度下限
- `NovelState.rolling_summary`：滚动摘要记忆（自动更新）

## 输出目录

- `state/novel_state.json`：统一状态
- `chapters/chapter_XX.md`：章节正文
- `reports/chapter_XX_report.json`：章级 QA
- `reports/final_audit.json`：全书审计
- `reports/final_repair_report.json`：终局自动回写记录（启用时）
- `reports/final_audit_post_repair.json`：回写后二次审计（启用时）

## 文档

- [docs/README.md](docs/README.md)
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- [docs/AGENT_SKILLS.md](docs/AGENT_SKILLS.md)
- [docs/STATE_SCHEMA.md](docs/STATE_SCHEMA.md)
- [docs/USAGE_EXAMPLES.md](docs/USAGE_EXAMPLES.md)
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)

## 发布包工具

```bash
python scripts/generate_publish_bundle.py
```

默认读取 `output/` 并生成 `output/publish/`（封面、简介、单文件全文）。

## 章节扩写工具

```bash
python scripts/expand_chapters.py \
  --root output \
  --config configs/config.full-production.yaml \
  --mode append \
  --max-rounds 3
```

- `append`：在结尾追加新场景（推荐，稳定保留原文）
- `rewrite`：整体重写章节（更激进）

## 质量闸门

```bash
python scripts/quality_gate.py \
  --root output \
  --config configs/config.full-production.yaml
```

会输出：
- `output/reports/quality_gate_report.json`
- `output/reports/quality_gate_report.md`

检查项：
- 章节长度阈值
- 人名一致性
- 未回收伏笔比例

## 严格隐私模式

```bash
python -m novel_agent.cli run \
  --config configs/config.privacy-strict.yaml \
  --input examples/synopsis.sample.json \
  --output runs/privacy
```

隐私模式可控制：
- 强制本地模型（禁止 `allow_remote=true`）
- 关闭向量记忆落盘
- 按需关闭日志/状态/章节/报告落盘

## 作者与许可证

- 作者：Jiangsheng Yu
- 维护者：Jiangsheng Yu
- 许可证：MIT（见 [LICENSE](LICENSE)）
