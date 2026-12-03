import uuid
from typing import List, Union
from pydantic import BaseModel, Field


class MinimalSource(BaseModel):
    """Represents a metadata chunk source reference.

    Attributes:
        file_path (str): Path to the source file.
        first_character_index (int): Start character index of the chunk.
        last_character_index (int): End character index of the chunk.
    """

    file_path: str
    first_character_index: int
    last_character_index: int


class UnansweredQuestion(BaseModel):
    """Represents an unanswered question in the RAG dataset.

    Attributes:
        question_id (str): Unique identifier generated automatically if omitted.
        question (str): The text of the question.
    """

    question_id: str = Field(
        default_factory=lambda: str(uuid.uuid4())
    )
    question: str


class AnsweredQuestion(UnansweredQuestion):
    """Represents a fully answered ground-truth question.

    Attributes:
        sources (List[MinimalSource]): Ground-truth source chunks supporting the answer.
        answer (str): The reference ground-truth answer text.
    """

    sources: List[MinimalSource]
    answer: str


class RagDataset(BaseModel):
    """Represents the full RAG evaluation dataset container.

    Attributes:
        rag_questions (List[Union[AnsweredQuestion, UnansweredQuestion]]): List of questions (answered or unanswered).
    """

    rag_questions: List[Union[AnsweredQuestion, UnansweredQuestion]]


class MinimalSearchResults(BaseModel):
    """Represents retrieval search results for a specific question.

    Attributes:
        question_id (str): Identifier of the question.
        question (str): The query question text.
        retrieved_sources (List[MinimalSource]): List of retrieved chunks from the index.
    """

    question_id: str
    question: str
    retrieved_sources: List[MinimalSource]


class MinimalAnswer(MinimalSearchResults):
    """Represents a generated answer alongside its retrieved sources.

    Attributes:
        answer (str): The LLM generated response text.
    """

    answer: str


class SingleSearchResult(BaseModel):
    """Alias/Structure used across search result datasets.

    Attributes:
        question_id (str): Identifier of the question.
        question (str): The query question text.
        retrieved_sources (List[MinimalSource]): List of retrieved chunks from the index.
    """

    question_id: str
    question: str
    retrieved_sources: List[MinimalSource]


class SearchResults(BaseModel):
    """Container for batch search results used by the moulinette.

    Attributes:
        search_results (List[SingleSearchResult]): List of SingleSearchResult items.
        k (int): Number of retrieved sources per query.
    """

    search_results: List[SingleSearchResult]
    k: int


class StudentSearchResults(BaseModel):
    """Container for a batch of student search results across a dataset.

    Attributes:
        search_results (List[MinimalSearchResults]): List of MinimalSearchResults items.
        k (int): Number of retrieved sources per query.
    """

    search_results: List[MinimalSearchResults]
    k: int


class StudentSearchResultsAndAnswer(BaseModel):
    """Container for a batch of student search results and generated answers.

    Attributes:
        search_results (List[MinimalAnswer]): List of MinimalAnswer items.
        k (int): Number of retrieved sources per query.
    """

    search_results: List[MinimalAnswer]
    k: int
