# Troubleshooting

## 1) `Refuse non-local LLM endpoint`

原因：`allow_remote=false` 且 `base_url` 不是本地地址。

处理：
- 将 `llm.base_url` 设为 `http://127.0.0.1:11434`（或 localhost）
- 仅在明确需要时设置 `allow_remote=true`

## 2) 模型连接失败（Ollama）

检查：
```bash
ollama list
curl http://127.0.0.1:11434/api/tags
```

确保配置里的 `llm.model` 在本地已存在。

## 3) 生成很慢

可尝试：
- 降低 `llm.max_tokens`
- 降低 `target_chapters` 做小样本调试
- 开启 `enable_parallel_drafting`（硬件允许时）

## 4) 章节逻辑漂移

可尝试：
- 提高 `min_reader_score`
- 增加 `max_repair_rounds`
- 开启 `enable_final_audit` + `auto_apply_final_repairs`

## 5) 向量库相关错误

可尝试：
- 删除并重建 `memory.vector_dir` 目录
- 暂时将 `memory.use_vector_store=false` 以排除问题

## 6) 隐私模式下看不到输出文件

原因：`privacy.enabled=true` 且关闭了落盘开关。

处理：
- 若需要保留章节：设置 `privacy.persist_chapters=true`
- 若需要保留报告：设置 `privacy.persist_reports=true`
- 若需要保留状态：设置 `privacy.persist_state=true`

## 7) 章节扩写后风格波动

可尝试：
- 用 `scripts/expand_chapters.py --mode append`（避免整章重写）
- 降低 `--max-rounds`，减少过度扩写
- 扩写后再跑一次 `StyleEditor`（主流程已内置）
