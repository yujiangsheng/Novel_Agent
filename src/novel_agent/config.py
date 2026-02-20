from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field


class LLMConfig(BaseModel):
    """Configuration for local LLM endpoint and sampling behavior."""

    backend: str = "ollama"
    model: str
    base_url: str
    timeout: int = Field(default=120, ge=10, le=3600)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=1600, ge=64, le=32768)
    allow_remote: bool = False


class MemoryConfig(BaseModel):
    """Configuration for long-term memory and vector storage."""

    use_vector_store: bool = True
    vector_dir: str = ".runs/chroma"
    collection: str = "novel_memory"


class KnowledgeConfig(BaseModel):
    """Optional external knowledge retrieval (web + local RAG fusion)."""

    enable_web_search: bool = False
    provider: str = "wikipedia"
    max_results: int = Field(default=3, ge=1, le=10)
    timeout: int = Field(default=20, ge=5, le=120)


class PipelineConfig(BaseModel):
    """Execution options for chapter generation, repair and auditing."""

    chapters_per_batch: int = Field(default=1, ge=1, le=20)
    enable_parallel_drafting: bool = False
    max_parallel_workers: int = Field(default=2, ge=1, le=16)
    max_repair_rounds: int = Field(default=2, ge=0, le=10)
    min_reader_score: float = Field(default=7.2, ge=0.0, le=10.0)
    enable_style_unify: bool = True
    enforce_min_chapter_words: bool = True
    max_expand_rounds: int = Field(default=2, ge=0, le=5)
    enable_final_audit: bool = True
    auto_apply_final_repairs: bool = False
    max_final_repair_chapters: int = Field(default=3, ge=0, le=100)
    re_audit_after_final_repairs: bool = True


class WritingConfig(BaseModel):
    """Global writing defaults, mainly for target scale and language."""

    language: str = "zh"
    target_words: int = Field(default=150000, ge=1000, le=2000000)
    target_chapters: int = Field(default=40, ge=1, le=500)
    min_chapter_words: int = Field(default=2200, ge=500, le=20000)


class PrivacyConfig(BaseModel):
    """Privacy hardening controls for local-only and persistence minimization."""

    enabled: bool = False
    enforce_local_only: bool = True
    disable_vector_store: bool = True
    persist_logs: bool = True
    persist_state: bool = True
    persist_chapters: bool = True
    persist_reports: bool = True


class AppConfig(BaseModel):
    """Top-level application configuration."""

    llm: LLMConfig
    memory: MemoryConfig = MemoryConfig()
    knowledge: KnowledgeConfig = KnowledgeConfig()
    pipeline: PipelineConfig = PipelineConfig()
    writing: WritingConfig = WritingConfig()
    privacy: PrivacyConfig = PrivacyConfig()



def load_config(path: str | Path) -> AppConfig:
    """Load YAML configuration file and validate into AppConfig."""

    config_path = Path(path)
    data = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    return AppConfig.model_validate(data)
