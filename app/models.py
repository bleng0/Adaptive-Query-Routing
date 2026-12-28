from dataclasses import asdict, dataclass


class _DictMixin:
    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Chunk(_DictMixin):
    id: str
    doc: str
    section: str
    text: str

    @property
    def index_text(self) -> str:
        """Text used for search and triple extraction: the body plus its heading.

        Without the heading, the "Ledgerly" section of the vendor register never
        mentions Ledgerly. Intro chunks already start with the document title.
        """
        if self.section == "Intro":
            return self.text
        return f"{self.doc.replace('_', ' ')} › {self.section}: {self.text}"


@dataclass
class Hit(_DictMixin):
    chunk: Chunk
    score: float
    bm25_rank: int | None
    vec_rank: int | None
    vec_sim: float | None


@dataclass
class LLMOut(_DictMixin):
    text: str
    prompt_tokens: int
    completion_tokens: int
    ms: int


@dataclass
class Triple(_DictMixin):
    head: str
    relation: str
    tail: str
    chunk_id: str


@dataclass
class GraphResult(_DictMixin):
    seeds: list[str]
    nodes: list[str]
    edges: list[Triple]
    chunks: list[Chunk]


@dataclass
class Confidence(_DictMixin):
    score: float
    top_sim: float
    agreement: float
    coverage: float
    cue: bool
    reasons: list[str]


@dataclass
class Citation(_DictMixin):
    n: int
    chunk_id: str
    doc: str
    section: str
    snippet: str


@dataclass
class Answer(_DictMixin):
    text: str
    citations: list[Citation]
    not_found: bool
    tokens: int
    ms: int


@dataclass
class AskResult(_DictMixin):
    question: str
    mode: str
    route: str
    escalated: bool
    escalation_stage: str | None
    confidence: Confidence | None
    answer: Answer
    hits: list[Hit]
    graph: GraphResult | None
    timings: dict[str, int]
    tokens: int
