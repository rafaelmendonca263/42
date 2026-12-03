import json
from pathlib import Path
from typing import Any
from src.models import MinimalSearchResults, StudentSearchResults
from src.search import search_query


def run_search_dataset(
    dataset_path: str,
    k: int = 5,
    save_directory: str = "data/output/search_results",
    processed_dir: str = "data/processed",
) -> None:
    """Read a question dataset, search for each query, and save results.

    Args:
        dataset_path (str): Path to the input JSON dataset file.
        k (int): Number of top sources to retrieve per question.
        save_directory (str): Directory where the output JSON will be saved.
        processed_dir (str): Directory containing the pre-built search index.

    Returns:
        None

    Raises:
        FileNotFoundError: If the specified dataset_path does not exist.
    """
    path = Path(dataset_path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found at {dataset_path}")

    data: Any = json.loads(path.read_text(encoding="utf-8"))

    questions: list[dict[str, Any]] = []
    if isinstance(data, dict) and "rag_questions" in data:
        questions = data["rag_questions"]
    elif isinstance(data, list):
        questions = data

    search_results_list: list[MinimalSearchResults] = []

    print(f"Processing {len(questions)} dataset questions with k={k}...")
    for q in questions:
        q_id: str = q.get("question_id", "")
        q_text: str | None = q.get("question")

        if not q_text:
            continue

        retrieved_sources = search_query(
            query=q_text, k=k, processed_dir=processed_dir
        )

        search_results_list.append(
            MinimalSearchResults(
                question_id=q_id,
                question=q_text,
                retrieved_sources=retrieved_sources,
            )
        )

    student_results = StudentSearchResults(
        search_results=search_results_list, k=k
    )

    save_dir = Path(save_directory)
    save_dir.mkdir(parents=True, exist_ok=True)
    out_file = save_dir / path.name

    out_file.write_text(
        json.dumps(student_results.model_dump(), indent=2),
        encoding="utf-8",
    )
    print(f"Saved student_search_results to {out_file}")
