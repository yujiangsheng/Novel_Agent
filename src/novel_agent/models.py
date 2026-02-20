from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class NarrativeStyle(BaseModel):
    """Narrative style preferences including POV, tone and rhythm."""

    pov: str
    tone: str
    rhythm: str


class CharacterInput(BaseModel):
    name: str
    role: str
    motivation: str
    secret: str = ""
    flaw: str = ""
    ability: str = ""
    bottom_line: str = ""


class RelationshipInput(BaseModel):
    source: str
    target: str
    type: str
    trust: float = 0.0
    hostility: float = 0.0
    attraction: float = 0.0
    notes: str = ""


class SynopsisInput(BaseModel):
    """Structured synopsis input for bootstrapping a novel project."""

    title: str
    genre: str
    target_words: int = Field(ge=1000, le=2000000)
    target_chapters: int = Field(ge=1, le=500)
    narrative_style: NarrativeStyle
    themes: list[str] = Field(default_factory=list)
    world_rules: list[str] = Field(default_factory=list)
    characters: list[CharacterInput] = Field(default_factory=list)
    relationships: list[RelationshipInput] = Field(default_factory=list)
    key_events: list[str] = Field(default_factory=list)


class CharacterCard(BaseModel):
    """Internal character bible entry used by planner and writer agents."""

    name: str
    role: str
    motivation: str
    desire: str = ""
    fear: str = ""
    secret: str = ""
    flaw: str = ""
    ability: str = ""
    bottom_line: str = ""
    growth_arc: str = ""
    voice_signature: str = ""


class RelationshipEdge(BaseModel):
    """Directed relationship edge with normalized emotional/interest dimensions."""

    source: str
    target: str
    relation_type: str
    intimacy: float = Field(default=0.0, ge=-1.0, le=1.0)
    trust: float = Field(default=0.0, ge=-1.0, le=1.0)
    interest: float = Field(default=0.0, ge=-1.0, le=1.0)
    hostility: float = Field(default=0.0, ge=-1.0, le=1.0)
    debt: float = Field(default=0.0, ge=-1.0, le=1.0)
    attraction: float = Field(default=0.0, ge=-1.0, le=1.0)
    rationale: str = ""


class WorldRules(BaseModel):
    """World constraints and taboos used for continuity checks."""

    rules: list[str] = Field(default_factory=list)
    taboos: list[str] = Field(default_factory=list)
    hard_constraints: list[str] = Field(default_factory=list)


class SceneCard(BaseModel):
    """Minimal executable scene plan for a chapter."""

    chapter_index: int
    scene_index: int
    location: str
    characters: list[str] = Field(default_factory=list)
    objective: str
    conflict: str
    information_gain: str
    emotional_tone: str
    twist: str = ""
    hook: str = ""


class ChapterOutline(BaseModel):
    """Chapter-level plan with conflict, information gain and hook."""

    chapter_index: int
    title: str
    target_word_count: int
    chapter_goal: str
    conflict: str
    information_gain: str
    emotional_curve: str
    hook: str
    arc_focus: list[str] = Field(default_factory=list)
    scenes: list[SceneCard] = Field(default_factory=list)


class PlotOutline(BaseModel):
    """Global plot hierarchy (acts + chapter outline list)."""

    method: Literal["three-act", "five-act", "snowflake"] = "three-act"
    logline: str
    acts: list[str] = Field(default_factory=list)
    chapters: list[ChapterOutline] = Field(default_factory=list)


class TimelineEvent(BaseModel):
    """Structured event in the global timeline."""

    chapter_index: int
    event_id: str
    event_time: str
    location: str
    participants: list[str] = Field(default_factory=list)
    cause: str = ""
    effect: str = ""


class ForeshadowItem(BaseModel):
    """Foreshadow registry item with lifecycle from set to payoff."""

    foreshadow_id: str
    chapter_set: int
    content: str
    hint_strength: float = Field(default=0.5, ge=0.0, le=1.0)
    planned_payoff_chapter: int | None = None
    payoff_method: str = ""
    status: Literal["open", "paid", "deferred"] = "open"
    payoff_chapter: int | None = None


class ChapterMemory(BaseModel):
    """Persisted chapter memory for retrieval and state updates."""

    chapter_index: int
    summary: str
    new_facts: list[str] = Field(default_factory=list)
    relationship_deltas: list[RelationshipEdge] = Field(default_factory=list)
    foreshadow_adds: list[ForeshadowItem] = Field(default_factory=list)
    foreshadow_payoffs: list[str] = Field(default_factory=list)


class QAResult(BaseModel):
    """Per-chapter quality and consistency scores with actionable issues."""

    chapter_index: int
    consistency_score: float = Field(ge=0.0, le=10.0)
    character_arc_score: float = Field(ge=0.0, le=10.0)
    plot_progress_score: float = Field(ge=0.0, le=10.0)
    pacing_score: float = Field(ge=0.0, le=10.0)
    foreshadow_recovery_score: float = Field(ge=0.0, le=10.0)
    readability_score: float = Field(ge=0.0, le=10.0)
    reader_total_score: float = Field(ge=0.0, le=10.0)
    issues: list[str] = Field(default_factory=list)
    actionable_repairs: list[str] = Field(default_factory=list)


class WritingSpec(BaseModel):
    """Executable writing specification produced by Producer agent."""

    title: str
    genre: str
    target_words: int
    target_chapters: int
    pov: str
    tone: str
    rhythm: str
    themes: list[str] = Field(default_factory=list)
    banned_terms: list[str] = Field(default_factory=list)
    audience_rating: str = "16+"


class NovelState(BaseModel):
    """Single source of truth for the full novel engineering state."""

    writing_spec: WritingSpec
    character_bible: dict[str, CharacterCard] = Field(default_factory=dict)
    relationship_graph: list[RelationshipEdge] = Field(default_factory=list)
    world_rules: WorldRules = Field(default_factory=WorldRules)
    plot_outline: PlotOutline
    timeline: list[TimelineEvent] = Field(default_factory=list)
    foreshadow_ledger: list[ForeshadowItem] = Field(default_factory=list)
    chapter_memories: list[ChapterMemory] = Field(default_factory=list)
    rolling_summary: str = ""
    chapter_drafts: dict[int, str] = Field(default_factory=dict)
    qa_reports: list[QAResult] = Field(default_factory=list)
    updated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

    def touch(self) -> None:
        """Refresh `updated_at` timestamp before persistence."""

        self.updated_at = datetime.utcnow().isoformat()
