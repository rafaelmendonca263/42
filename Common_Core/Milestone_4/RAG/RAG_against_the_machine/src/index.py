import pickle
import re
from pathlib import Path
from rank_bm25 import BM25Okapi
from tqdm import tqdm
from src.models import MinimalSource


class Chunker:
    """Classe responsável por dividir ficheiros com overlap e controlo de limite máximo."""

    def __init__(self, max_chunk_size: int = 2000, overlap: int = 250) -> None:
        self.max_chunk_size = max_chunk_size
        self.overlap = overlap

    def chunk(self, content: str, file_path: str) -> list[MinimalSource]:
        chunks = []
        content_len = len(content)
        if content_len <= self.max_chunk_size:
            return [MinimalSource(file_path=file_path, first_character_index=0, last_character_index=content_len)]

        start = 0
        while start < content_len:
            end = min(start + self.max_chunk_size, content_len)
            
            if end < content_len:
                natural_break = content.rfind('\n', start, end)
                if natural_break > start + int(self.max_chunk_size * 0.5):
                    end = natural_break + 1

            chunks.append(
                MinimalSource(
                    file_path=file_path,
                    first_character_index=start,
                    last_character_index=end,
                )
            )
            
            if end == content_len:
                break
            start = end - self.overlap

        return chunks

    def markdown(self, content: str, file_path: str) -> list[MinimalSource]:
        return self.chunk(content, file_path)


def save_index(sources: list[MinimalSource], bm25_index: BM25Okapi, output_dir: str = "data/processed") -> None:
    """Persiste os metadados das fontes e o índice BM25 em disco."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    with open(out_path / "sources.pkl", "wb") as f:
        pickle.dump(sources, f)
    with open(out_path / "bm25.pkl", "wb") as f:
        pickle.dump(bm25_index, f)


def index_corpus(max_chunk_size: int = 2000, raw_dir: str = "data/raw", processed_dir: str = "data/processed") -> None:
    raw_path = Path(raw_dir)
    chunker = Chunker(max_chunk_size=max_chunk_size, overlap=250)
    all_sources: list[MinimalSource] = []

    files = [f for f in raw_path.rglob("*") if f.is_file()]

    for file_path in tqdm(files, desc="Chunking"):
        try:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
            str_path = str(file_path)

            if file_path.suffix in [".py", ".md"]:
                chunks = chunker.chunk(content, str_path)
            else:
                continue

            all_sources.extend(chunks)
        except Exception as e:
            print(f"Erro ao processar {file_path}: {e}")

    stopwords = {
        "the", "a", "an", "in", "is", "it", "to", "for", "and", "of", "on", "with",
        "as", "by", "at", "from", "or", "that", "this", "be", "are", "was", "not"
    }

    corpus_tokens = []
    for source in tqdm(all_sources, desc="Tokenizing"):
        try:
            file_text = Path(source.file_path).read_text(encoding="utf-8", errors="ignore")
            chunk_text = file_text[source.first_character_index : source.last_character_index]
            
            # 1. Tokens normais do texto do chunk
            text_tokens = [w for w in re.findall(r'\w+', chunk_text.lower()) if w not in stopwords and len(w) > 1]
            
            # 2. Tokens do caminho do ficheiro (peso 3x)
            path_tokens = [w for w in re.findall(r'\w+', source.file_path.lower()) if w not in stopwords and len(w) > 1]
            
            # 3. Deteção e extração de cabeçalhos Markdown (linhas que começam com #)
            header_lines = [line for line in chunk_text.splitlines() if line.strip().startswith("#")]
            header_text = " ".join(header_lines)
            header_tokens = [w for w in re.findall(r'\w+', header_text.lower()) if w not in stopwords and len(w) > 1]
            
            # Combinação com reforço de peso nos cabeçalhos (2x) e no caminho (3x)
            tokens = text_tokens + (header_tokens * 2) + (path_tokens * 3)
            corpus_tokens.append(tokens)
        except Exception as e:
            corpus_tokens.append([])

    # BM25 ajustado para priorizar matches exatos
    bm25 = BM25Okapi(corpus_tokens, k1=1.5, b=0.4)

    save_index(all_sources, bm25, processed_dir)
    print(f"Ingestion complete! Indexed {len(all_sources)} chunks under {processed_dir}/")