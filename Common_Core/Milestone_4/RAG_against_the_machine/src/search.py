from pathlib import Path
import heapq
import json
import pickle
import re
from rank_bm25 import BM25Okapi
from src.models import SearchResults, MinimalSource, SingleSearchResult

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT.parent / "data"
PROCESSED_DIR = DATA_DIR / "processed"
OUTPUT_DIR = DATA_DIR / "output"

STOPWORDS = {
    "the", "and", "for", "that", "this", "with", "from", "are", "was",
    "were", "been", "have", "has", "had", "does", "did", "can", "could",
    "would", "should", "will", "what", "when", "where", "which", "who",
    "whom", "whose", "why", "how", "into", "about", "than", "then",
    "there", "their", "they", "them", "these", "those", "such", "only",
    "own", "same", "too", "very", "just", "but", "not", "you", "your"
}

# Cache em memória para evitar recarregar caso seja chamado múltiplas vezes no mesmo processo
_INDEX_CACHE: dict[Path, tuple[list[dict], BM25Okapi]] = {}


def tokenize_text(text: str) -> list[str]:
    """Tokenize text preserving original terms, splitting snake/camel, and filtering stopwords.

    Args:
        text (str): The input text snippet or query to tokenize.

    Returns:
        list[str]: A list of normalized and filtered lowercase tokens.
    """
    tokens = []
    words = re.findall(r"[a-zA-Z0-9_]+", text)
    for word in words:
        w_lower = word.lower()
        if len(w_lower) > 1 and w_lower not in STOPWORDS:
            tokens.append(w_lower)

        if "_" in word:
            for p in word.split("_"):
                p_lower = p.lower()
                if len(p_lower) > 1 and p_lower not in STOPWORDS:
                    tokens.append(p_lower)

        camel_parts = re.findall(
            r".+?(?:(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])|$)", word
        )
        if len(camel_parts) > 1:
            for p in camel_parts:
                p_lower = p.lower()
                if len(p_lower) > 1 and p_lower not in STOPWORDS:
                    tokens.append(p_lower)

    return tokens


def _resolve_dir(dir_arg: str | Path | None, default_dir: Path) -> Path:
    """Resolve directory path, handling absolute, relative, and fallback paths.

    Args:
        dir_arg (str | Path | None): The directory path argument passed by the user.
        default_dir (Path): The default fallback Path if dir_arg is None or empty.

    Returns:
        Path: The fully resolved Path object.
    """
    if not dir_arg:
        return default_dir
    path = Path(dir_arg)
    if path.is_absolute():
        return path
    if path.exists() or str(path).startswith(".."):
        return path
    candidate = DATA_DIR.parent / path
    if candidate.exists() or str(path).startswith("data"):
        return candidate
    return path


def _load_index(processed_dir: str | Path | None = None) -> tuple[list[dict], BM25Okapi]:
    """Load corpus chunks and BM25 model from disk, utilizing an in-memory cache.

    Args:
        processed_dir (str | Path | None): Directory where processed index artifacts are stored.

    Returns:
        tuple[list[dict], BM25Okapi]: A tuple containing the list of corpus chunks and the loaded BM25 model.

    Raises:
        FileNotFoundError: If the index files do not exist in the target directory.
    """
    p_dir = _resolve_dir(processed_dir, PROCESSED_DIR)
    if p_dir in _INDEX_CACHE:
        return _INDEX_CACHE[p_dir]

    chunks_path = p_dir / "corpus_chunks.json"
    bm25_path = p_dir / "bm25_model.pkl"

    if not chunks_path.exists() or not bm25_path.exists():
        raise FileNotFoundError(
            f"Index files not found in {p_dir}. Run index command first."
        )

    chunks = json.loads(chunks_path.read_text(encoding="utf-8"))
    with open(bm25_path, "rb") as f:
        bm25: BM25Okapi = pickle.load(f)

    _INDEX_CACHE[p_dir] = (chunks, bm25)
    return chunks, bm25


def _rank_query(
    query: str,
    chunks: list[dict],
    bm25: BM25Okapi,
    k: int = 10,
) -> list[MinimalSource]:
    """Rank corpus chunks against a query using BM25 and return top-k sources.

    Args:
        query (str): The search query string.
        chunks (list[dict]): List of corpus chunks.
        bm25 (BM25Okapi): The initialized BM25 search model.
        k (int): Maximum number of top sources to return.

    Returns:
        list[MinimalSource]: A list of top-k retrieved source references.
    """
    if k <= 0:
        return []

    tokenizer_query = tokenize_text(query)
    scores = bm25.get_scores(tokenizer_query)
    top_indices = heapq.nlargest(k, range(len(scores)), key=scores.__getitem__)

    return [
        MinimalSource(
            file_path=chunks[idx]["file_path"],
            first_character_index=chunks[idx]["first_character_index"],
            last_character_index=chunks[idx]["last_character_index"],
        )
        for idx in top_indices
    ]


def search_query(
    query: str,
    k: int = 10,
    processed_dir: str | Path | None = None,
) -> list[MinimalSource]:
    """Perform BM25 search for a single query.

    Args:
        query (str): The user search query string.
        k (int): Maximum number of sources to return.
        processed_dir (str | Path | None): Directory where the search index is stored.

    Returns:
        list[MinimalSource]: A list of top-k retrieved source references.
    """
    chunks, bm25 = _load_index(processed_dir)
    return _rank_query(query, chunks, bm25, k=k)


def search_dataset(
    dataset_path: str,
    k: int = 10,
    save_directory: str = "data/output/search_results",
    processed_dir: str | Path | None = None,
) -> None:
    """Process a dataset of questions, perform batch search, and save results as JSON.

    Args:
        dataset_path (str): Path to the JSON question dataset file.
        k (int): Number of top results to retrieve per question.
        save_directory (str): Directory where the output JSON results will be saved.
        processed_dir (str | Path | None): Directory containing the pre-built search index.

    Returns:
        None

    Raises:
        FileNotFoundError: If the input dataset file cannot be found.
    """
    path = Path(dataset_path)
    if not path.exists():
        alt_path = DATA_DIR.parent / dataset_path.lstrip("./")
        if alt_path.exists():
            path = alt_path
        else:
            raise FileNotFoundError(f"Dataset not found at {dataset_path}")

    chunks, bm25 = _load_index(processed_dir)

    data = json.loads(path.read_text(encoding="utf-8"))
    questions = data.get("questions", [])

    search_results_list: list[SingleSearchResult] = []

    for item in questions:
        q_id = item.get("question_id", "")
        q_text = item.get("question", "")
        sources = _rank_query(q_text, chunks, bm25, k=k)

        search_results_list.append(
            SingleSearchResult(
                question_id=q_id,
                question=q_text,
                retrieved_sources=sources,
            )
        )

    results_obj = SearchResults(search_results=search_results_list, k=k)

    save_dir = Path(save_directory)
    if not save_dir.is_absolute() and str(save_directory).startswith("data/"):
        save_dir = DATA_DIR.parent / save_directory

    save_dir.mkdir(parents=True, exist_ok=True)
    out_file = save_dir / path.name

    out_file.write_text(
        json.dumps(results_obj.model_dump()), encoding="utf-8"
    )
    print(f"Saved student_search_results to {out_file}")
