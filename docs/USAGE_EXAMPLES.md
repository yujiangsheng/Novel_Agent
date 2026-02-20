# Usage Examples

## 1) 快速调试（推荐先跑）

```bash
python -m novel_agent.cli run \
  --config configs/config.quick-debug.yaml \
  --input examples/synopsis.sample.json \
  --output runs/quick
```

## 2) 生产配置（长篇）

```bash
python -m novel_agent.cli run \
  --config configs/config.full-production.yaml \
  --input examples/synopsis.sample.json \
  --output runs/prod
```

## 3) 查看汇总报告

```bash
python -m novel_agent.cli report --output runs/prod
```

## 4) 生成发布包（封面/简介/单文件）

```bash
python scripts/generate_publish_bundle.py
```

默认读取 `output/chapters` 与 `output/state/novel_state.json`，输出到 `output/publish/`。

## 5) 严格隐私模式（最小落盘）

```bash
python -m novel_agent.cli run \
  --config configs/config.privacy-strict.yaml \
  --input examples/synopsis.sample.json \
  --output runs/privacy
```

该模式默认：
- 强制本地模型
- 禁用向量库持久化
- 关闭日志/状态/章节/报告落盘

## 6) 推荐最小安全配置

```yaml
llm:
  base_url: http://127.0.0.1:11434
  allow_remote: false
```

## 7) 信息不足时启用联网补充

```yaml
knowledge:
  enable_web_search: true
  provider: wikipedia
  max_results: 3
  timeout: 20
```

## 8) 强制章节更长更丰富

```yaml
pipeline:
  enforce_min_chapter_words: true
  max_expand_rounds: 2

writing:
  min_chapter_words: 2400
```

如需对已生成章节做二次扩写：

```bash
python scripts/expand_chapters.py \
  --root output \
  --config configs/config.full-production.yaml \
  --mode append \
  --max-rounds 3
```

## 9) 关键输出文件

- `state/novel_state.json`
- `chapters/chapter_XX.md`
- `reports/chapter_XX_report.json`
- `reports/final_audit.json`
- `reports/final_repair_report.json`（启用自动终局回写时）
- `reports/final_audit_post_repair.json`（启用二次审计时）

## 10) 运行质量闸门

```bash
python scripts/quality_gate.py \
  --root output \
  --config configs/config.full-production.yaml \
  --max-unresolved-foreshadow-ratio 0.5
```

输出：
- `output/reports/quality_gate_report.json`
- `output/reports/quality_gate_report.md`
