from pathlib import Path
from typing import Any
import json
import pickle
import re
from rank_bm25 import BM25Okapi
from tqdm import tqdm

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT.parent / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"


def chunk_text(text: str, chunk_size: int) -> list[tuple[int, int]]:
    """Split text into character-index chunks of approximately chunk_size.

    Args:
        text (str): The input text to be split into chunks.
        chunk_size (int): The approximate maximum size of each chunk in characters.

    Returns:
        list[tuple[int, int]]: A list of tuples containing the start and end character indices.
    """
    chunks: list[tuple[int, int]] = []
    length = len(text)
    start = 0
    while start < length:
        end = min(start + chunk_size, length)
        chunks.append((start, end))
        start = end
    return chunks


STOPWORDS = {
    "the", "and", "for", "that", "this", "with", "from", "are", "was",
    "were", "been", "have", "has", "had", "does", "did", "can", "could",
    "would", "should", "will", "what", "when", "where", "which", "who",
    "whom", "whose", "why", "how", "into", "about", "than", "then",
    "there", "their", "they", "them", "these", "those", "such", "only",
    "own", "same", "too", "very", "just", "but", "not", "you", "your"
}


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
    """Resolve directory path, mapping 'data/...' to external '../data/...' relative paths.

    Args:
        dir_arg (str | Path | None): The directory path argument passed by the user.
        default_dir (Path): The default fallback Path if dir_arg is None or empty.

    Returns:
        Path: The fully resolved absolute or relative Path.
    """
    if not dir_arg:
        return default_dir
    path = Path(dir_arg)
    if not path.is_absolute() and not str(path).startswith(".."):
        candidate = DATA_DIR.parent / path
        if candidate.exists() or str(path).startswith("data"):
            return candidate
    return path


def index_corpus(
    max_chunk_size: int = 2000,
    raw_dir: str | Path | None = None,
    processed_dir: str | Path | None = None,
) -> None:
    """Index the corpus from raw directory using BM25 and save processed artifacts.

    Args:
        max_chunk_size (int): Maximum character length per chunk.
        raw_dir (str | Path | None): Directory containing the raw corpus files.
        processed_dir (str | Path | None): Directory where the built index and chunks will be saved.

    Returns:
        None

    Raises:
        FileNotFoundError: If the raw directory does not exist.
        ValueError: If no valid files, chunks, or corpus tokens are found.
    """
    print(f"Starting indexing with max_chunk_size={max_chunk_size}...")

    r_dir = _resolve_dir(raw_dir, RAW_DIR)
    p_dir = _resolve_dir(processed_dir, PROCESSED_DIR)
    p_dir.mkdir(parents=True, exist_ok=True)

    corpus_chunks: list[dict[str, Any]] = []
    corpus_tokens: list[list[str]] = []

    if not r_dir.exists():
        raise FileNotFoundError(f"Raw directory not found at {r_dir}")

    files = [f for f in r_dir.rglob("*") if f.is_file()]

    # 1. Chunking
    for file_path in tqdm(files, desc="Chunking"):
        try:
            text = file_path.read_text(encoding="utf-8", errors="ignore")
            chunks = chunk_text(text, max_chunk_size)
            relative_path = str(file_path.relative_to(DATA_DIR.parent))

            for start, end in chunks:
                corpus_chunks.append(
                    {
                        "file_path": relative_path,
                        "first_character_index": start,
                        "last_character_index": end,
                    }
                )
        except Exception:
            continue

    if not corpus_chunks:
        raise ValueError(f"No valid files or chunks found in {r_dir}")

    # 2. Tokenizing chunks using advanced code tokenization
    print("Tokenizing chunks...")
    for chunk in tqdm(corpus_chunks, desc="Tokenizing"):
        file_path = DATA_DIR.parent / chunk["file_path"]
        text = file_path.read_text(encoding="utf-8", errors="ignore")
        start_idx = chunk["first_character_index"]
        end_idx = chunk["last_character_index"]
        snippet = text[start_idx:end_idx]
        tokens = tokenize_text(snippet)
        corpus_tokens.append(tokens)

    if not corpus_tokens:
        raise ValueError("Corpus tokens list is empty. Cannot initialize BM25.")

    # 3. BM25 Indexing
    bm25 = BM25Okapi(corpus_tokens, k1=1.2, b=0.75)

    # 4. Save processed artifacts using pickle and compact JSON
    (p_dir / "corpus_chunks.json").write_text(
        json.dumps(corpus_chunks), encoding="utf-8"
    )
    with open(p_dir / "bm25_model.pkl", "wb") as f:
        pickle.dump(bm25, f, protocol=pickle.HIGHEST_PROTOCOL)

    print(
        f"Ingestion complete! Indexed {len(corpus_chunks)} "
        f"chunks under {p_dir}/"
    )
