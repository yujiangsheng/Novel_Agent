from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from novel_agent.agents import (
    ChapterExpander,
    CharacterDirector,
    ContinuityEditor,
    DraftWriter,
    FinalAuditor,
    Producer,
    ReaderSim,
    RollingSummarizer,
    ScenePlanner,
    StoryArchitect,
    StyleEditor,
)
from novel_agent.agents.memory_analyst import MemoryAnalyst
from novel_agent.agents.qa_mapping import qa_needs_repair
from novel_agent.config import AppConfig
from novel_agent.knowledge import WebKnowledgeRetriever
from novel_agent.llm import LocalLLMClient
from novel_agent.memory import MemoryWriter, Retriever
from novel_agent.models import (
    ChapterOutline,
    NovelState,
    PlotOutline,
    RelationshipEdge,
    SynopsisInput,
    WorldRules,
)
from novel_agent.pipeline.repair_loop import RepairLoop
from novel_agent.state.foreshadow import merge_foreshadow_items
from novel_agent.state.relationship import update_relationship_graph
from novel_agent.state.store import StateStore
from novel_agent.utils.io import save_json, save_text
from novel_agent.utils.text_metrics import estimate_text_units


class NovelPipeline:
    """Orchestrates multi-agent novel generation from synopsis to final audit."""

    def __init__(self, config: AppConfig, output_dir: Path, logger) -> None:
        """Build agent graph and storage backends for a single pipeline run."""

        self.config = config
        self.privacy = config.privacy
        self.output_dir = output_dir
        self.logger = logger

        if (
            self.privacy.enabled
            and self.privacy.enforce_local_only
            and config.llm.allow_remote
        ):
            raise ValueError(
                "Privacy mode forbids remote LLM usage. Set llm.allow_remote=false."
            )

        llm = LocalLLMClient(
            backend=config.llm.backend,
            base_url=config.llm.base_url,
            model=config.llm.model,
            timeout=config.llm.timeout,
            allow_remote=config.llm.allow_remote,
        )

        kwargs = {
            "llm": llm,
            "temperature": config.llm.temperature,
            "max_tokens": config.llm.max_tokens,
        }

        self.producer = Producer(**kwargs)
        self.story_architect = StoryArchitect(**kwargs)
        self.character_director = CharacterDirector(**kwargs)
        self.scene_planner = ScenePlanner(**kwargs)
        self.draft_writer = DraftWriter(**kwargs)
        self.continuity_editor = ContinuityEditor(**kwargs)
        self.style_editor = StyleEditor(**kwargs)
        self.reader_sim = ReaderSim(**kwargs)
        self.memory_analyst = MemoryAnalyst(**kwargs)
        self.repair_loop = RepairLoop(**kwargs)
        self.chapter_expander = ChapterExpander(**kwargs)
        self.rolling_summarizer = RollingSummarizer(**kwargs)
        self.final_auditor = FinalAuditor(**kwargs)

        web_retriever = None
        if (
            config.knowledge.enable_web_search
            and not self.privacy.enabled
        ):
            provider = config.knowledge.provider.lower().strip()
            if provider == "wikipedia":
                web_retriever = WebKnowledgeRetriever(
                    max_results=config.knowledge.max_results,
                    timeout=config.knowledge.timeout,
                )
            else:
                self.logger.warning(
                    "Unsupported knowledge provider '%s'; web search disabled.",
                    config.knowledge.provider,
                )
        self.web_retriever = web_retriever

        retriever = None
        use_vector_store = config.memory.use_vector_store
        if self.privacy.enabled and self.privacy.disable_vector_store:
            use_vector_store = False

        if use_vector_store:
            retriever = Retriever(
                vector_dir=config.memory.vector_dir,
                collection_name=config.memory.collection,
            )
        self.retriever = retriever
        self.memory_writer = MemoryWriter(retriever)
        self.store = StateStore(output_dir)

    def _persist_state(self, state: NovelState) -> None:
        if self.privacy.enabled and not self.privacy.persist_state:
            return
        self.store.save(state)

    def _persist_chapter_text(self, chapter_index: int, text: str) -> None:
        if self.privacy.enabled and not self.privacy.persist_chapters:
            return
        save_text(
            self.output_dir / "chapters" / f"chapter_{chapter_index:02d}.md",
            text,
        )

    def _persist_report_json(self, name: str, payload: dict) -> None:
        if self.privacy.enabled and not self.privacy.persist_reports:
            return
        save_json(self.output_dir / "reports" / name, payload)

    def _estimate_word_count(self, text: str) -> int:
        return estimate_text_units(text)

    def _chapter_min_words_target(self, state: NovelState) -> int:
        base = max(
            1,
            int(state.writing_spec.target_words / max(state.writing_spec.target_chapters, 1)),
        )
        adaptive = int(base * 0.8)
        return max(self.config.writing.min_chapter_words, adaptive)

    def _ensure_min_length(
        self,
        state: NovelState,
        chapter: ChapterOutline,
        draft: str,
    ) -> str:
        if not self.config.pipeline.enforce_min_chapter_words:
            return draft

        target_min_words = self._chapter_min_words_target(state)
        rounds = 0
        current = draft
        while (
            self._estimate_word_count(current) < target_min_words
            and rounds < self.config.pipeline.max_expand_rounds
        ):
            current = self.chapter_expander.expand(
                spec=state.writing_spec,
                chapter=chapter,
                chapter_text=current,
                target_min_words=target_min_words,
            )
            rounds += 1
        return current

    def _web_knowledge_query(self, state: NovelState, chapter: ChapterOutline) -> str:
        themes = ",".join(state.writing_spec.themes[:3])
        return f"{state.writing_spec.genre} {themes} {chapter.title} {chapter.chapter_goal} {chapter.conflict}"

    def _fetch_external_knowledge(
        self,
        state: NovelState,
        chapter: ChapterOutline,
    ) -> list[dict]:
        if self.web_retriever is None:
            return []
        query = self._web_knowledge_query(state, chapter)
        return self.web_retriever.search(query)

    def bootstrap(self, synopsis: SynopsisInput) -> NovelState:
        """Create initial `NovelState` from synopsis using Producer/Architect/Character agents."""

        self.logger.info("Bootstrapping novel state")
        spec = self.producer.build_spec(synopsis)
        plot_outline = self.story_architect.build_plot_outline(spec, synopsis)
        character_bible = self.character_director.build_character_bible(synopsis, spec)

        relationship_graph = [
            RelationshipEdge(
                source=edge.source,
                target=edge.target,
                relation_type=edge.type,
                trust=edge.trust,
                hostility=edge.hostility,
                attraction=edge.attraction,
                rationale=edge.notes,
            )
            for edge in synopsis.relationships
        ]

        state = NovelState(
            writing_spec=spec,
            character_bible=character_bible,
            relationship_graph=relationship_graph,
            world_rules=WorldRules(rules=synopsis.world_rules),
            plot_outline=PlotOutline.model_validate(plot_outline.model_dump()),
        )
        self._persist_state(state)
        return state

    def run(self, synopsis: SynopsisInput) -> NovelState:
        """Execute full generation pipeline and optional final audit/repair loop."""

        state = self.bootstrap(synopsis)

        chapters = state.plot_outline.chapters
        batch_size = max(1, self.config.pipeline.chapters_per_batch)

        for start in range(0, len(chapters), batch_size):
            chapter_batch = chapters[start : start + batch_size]
            draft_pack = self._build_draft_pack(state, chapter_batch)

            for chapter in chapter_batch:
                self.logger.info("Processing chapter %s", chapter.chapter_index)
                self._process_chapter(
                    state=state,
                    chapter=chapter,
                    draft=draft_pack[chapter.chapter_index],
                )

        if self.config.pipeline.enable_final_audit:
            final_audit = self.final_auditor.audit(state)
            self._persist_report_json("final_audit.json", final_audit)

            if self.config.pipeline.auto_apply_final_repairs:
                repair_summary = self._apply_final_audit_repairs(state, final_audit)
                self._persist_report_json("final_repair_report.json", repair_summary)

                if (
                    repair_summary.get("applied_count", 0) > 0
                    and self.config.pipeline.re_audit_after_final_repairs
                ):
                    post_audit = self.final_auditor.audit(state)
                    self._persist_report_json("final_audit_post_repair.json", post_audit)

        self.logger.info("Novel generation completed")
        return state

    def _apply_final_audit_repairs(self, state: NovelState, final_audit: dict) -> dict:
        """Apply chapter-level repair instructions emitted by final audit report."""

        repairs = final_audit.get("chapter_level_repairs", [])
        if not isinstance(repairs, list):
            repairs = []

        max_count = max(0, self.config.pipeline.max_final_repair_chapters)
        normalized_repairs: list[tuple[int, str]] = []

        for item in repairs:
            if not isinstance(item, dict):
                continue
            chapter_index = item.get("chapter_index")
            instruction = item.get("repair_instruction")
            if isinstance(chapter_index, int) and isinstance(instruction, str) and instruction.strip():
                normalized_repairs.append((chapter_index, instruction.strip()))

        normalized_repairs.sort(key=lambda pair: pair[0])
        selected = normalized_repairs[:max_count]

        applied = []
        skipped = []

        for chapter_index, instruction in selected:
            original = state.chapter_drafts.get(chapter_index)
            if not original:
                skipped.append(
                    {
                        "chapter_index": chapter_index,
                        "reason": "draft_not_found",
                    }
                )
                continue

            self.logger.info("Applying final-audit repair to chapter %s", chapter_index)
            revised = self.repair_loop.repair_by_instructions(
                spec=state.writing_spec,
                chapter_text=original,
                instructions=[instruction],
            )

            if self.config.pipeline.enable_style_unify:
                revised = self.style_editor.unify(state.writing_spec, revised)

            context_payload = self._chapter_context_payload(state)
            qa = self.continuity_editor.check(
                chapter_index=chapter_index,
                context_payload=context_payload,
                draft_text=revised,
            )
            reader_feedback = self.reader_sim.score(revised, chapter_index)
            qa.reader_total_score = self._normalize_reader_score(
                reader_feedback.get("reader_total_score"),
                qa.reader_total_score,
            )
            qa.issues = sorted(
                set(qa.issues + self._normalize_issue_list(reader_feedback.get("issues")))
            )

            state.chapter_drafts[chapter_index] = revised
            self._upsert_qa_report(state, qa)

            self._persist_chapter_text(chapter_index, revised)
            self._persist_report_json(
                f"chapter_{chapter_index:02d}_report.json",
                qa.model_dump(),
            )
            self._persist_state(state)

            applied.append(
                {
                    "chapter_index": chapter_index,
                    "instruction": instruction,
                    "reader_total_score": qa.reader_total_score,
                }
            )

        return {
            "requested_repairs": len(normalized_repairs),
            "selected_repairs": len(selected),
            "applied_count": len(applied),
            "applied": applied,
            "skipped": skipped,
        }

    def _upsert_qa_report(self, state: NovelState, qa) -> None:
        """Insert or replace QA report by chapter index."""

        for index, report in enumerate(state.qa_reports):
            if report.chapter_index == qa.chapter_index:
                state.qa_reports[index] = qa
                return
        state.qa_reports.append(qa)

    def _build_draft_pack(
        self,
        state: NovelState,
        chapter_batch: list[ChapterOutline],
    ) -> dict[int, str]:
        """Generate drafts for chapter batch (parallel or sequential based on config)."""

        if (
            self.config.pipeline.enable_parallel_drafting
            and len(chapter_batch) > 1
            and self.config.pipeline.max_parallel_workers > 1
        ):
            workers = min(self.config.pipeline.max_parallel_workers, len(chapter_batch))
            with ThreadPoolExecutor(max_workers=workers) as executor:
                futures = {
                    chapter.chapter_index: executor.submit(
                        self._generate_chapter_draft, state, chapter
                    )
                    for chapter in chapter_batch
                }
                return {
                    chapter_index: future.result()
                    for chapter_index, future in futures.items()
                }

        return {
            chapter.chapter_index: self._generate_chapter_draft(state, chapter)
            for chapter in chapter_batch
        }

    def _generate_chapter_draft(self, state: NovelState, chapter: ChapterOutline) -> str:
        """Generate raw chapter draft from scene plan and retrieved memories."""

        self.logger.info("Generating draft for chapter %s", chapter.chapter_index)
        scenes = self.scene_planner.plan_scenes(chapter, state.writing_spec)
        chapter.scenes = scenes

        relevant_memories = []
        if self.retriever:
            relevant_memories = self.retriever.query(
                query_text=f"第{chapter.chapter_index}章 相关人物冲突与伏笔",
                top_k=5,
            )

        external_knowledge = self._fetch_external_knowledge(state, chapter)

        return self.draft_writer.write_chapter(
            spec=state.writing_spec,
            chapter=chapter,
            scenes=scenes,
            relevant_memories=relevant_memories,
            external_knowledge=external_knowledge,
            characters=state.character_bible,
        )

    def _chapter_context_payload(self, state: NovelState) -> dict[str, Any]:
        """Build minimal context payload for checkers and memory extraction."""

        return {
            "world_rules": state.world_rules.model_dump(),
            "relationship_graph": [edge.model_dump() for edge in state.relationship_graph],
            "rolling_summary": state.rolling_summary,
            "open_foreshadows": [
                item.model_dump() for item in state.foreshadow_ledger if item.status == "open"
            ],
            "recent_memories": [
                memory.model_dump() for memory in state.chapter_memories[-2:]
            ],
        }

    def _normalize_reader_score(self, value: object, default: float) -> float:
        if not isinstance(value, (int, float)):
            return default
        score = float(value)
        if score > 10.0:
            score = score / 10.0
        return max(0.0, min(10.0, score))

    def _normalize_issue_list(self, value: object) -> list[str]:
        if not isinstance(value, list):
            return []
        normalized: list[str] = []
        for item in value:
            if isinstance(item, str) and item.strip():
                normalized.append(item.strip())
            elif isinstance(item, dict):
                parts = [
                    part
                    for part in [item.get("type"), item.get("issue"), item.get("detail")]
                    if isinstance(part, str) and part.strip()
                ]
                if parts:
                    normalized.append(" | ".join(parts))
        return normalized

    def _process_chapter(self, state: NovelState, chapter: ChapterOutline, draft: str) -> None:
        """Run chapter QA, repair loop, style pass, memory extraction and persistence."""

        context_payload = self._chapter_context_payload(state)
        draft = self._ensure_min_length(state, chapter, draft)

        qa = self.continuity_editor.check(
            chapter_index=chapter.chapter_index,
            context_payload=context_payload,
            draft_text=draft,
        )

        reader_feedback = self.reader_sim.score(draft, chapter.chapter_index)
        qa.reader_total_score = self._normalize_reader_score(
            reader_feedback.get("reader_total_score"),
            qa.reader_total_score,
        )
        qa.issues = sorted(
            set(qa.issues + self._normalize_issue_list(reader_feedback.get("issues")))
        )

        repair_round = 0
        while (
            qa_needs_repair(qa, self.config.pipeline.min_reader_score)
            and repair_round < self.config.pipeline.max_repair_rounds
        ):
            draft = self.repair_loop.repair(state.writing_spec, draft, qa)
            qa = self.continuity_editor.check(
                chapter_index=chapter.chapter_index,
                context_payload=context_payload,
                draft_text=draft,
            )
            repair_round += 1

        if self.config.pipeline.enable_style_unify:
            draft = self.style_editor.unify(state.writing_spec, draft)

        chapter_memory = self.memory_analyst.extract(
            chapter_index=chapter.chapter_index,
            chapter_text=draft,
            context_payload=context_payload,
        )

        state.relationship_graph = update_relationship_graph(
            state.relationship_graph,
            chapter_memory.relationship_deltas,
        )
        state.foreshadow_ledger = merge_foreshadow_items(
            state.foreshadow_ledger,
            chapter_memory.foreshadow_adds,
            chapter_memory.foreshadow_payoffs,
            chapter.chapter_index,
        )
        state.chapter_memories.append(chapter_memory)
        state.rolling_summary = self.rolling_summarizer.update(
            previous_summary=state.rolling_summary,
            chapter_memory=chapter_memory,
            qa=qa,
        )
        state.chapter_drafts[chapter.chapter_index] = draft
        self._upsert_qa_report(state, qa)

        self.memory_writer.persist(chapter_memory)

        self._persist_chapter_text(chapter.chapter_index, draft)
        self._persist_report_json(
            f"chapter_{chapter.chapter_index:02d}_report.json",
            qa.model_dump(),
        )
        self._persist_state(state)
