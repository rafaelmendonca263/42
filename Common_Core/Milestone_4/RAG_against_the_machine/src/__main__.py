import fire
from src.dataset import run_search_dataset
from src.generate import RAGGenerator, run_answer_dataset
from src.index import index_corpus
from src.search import search_query


class RAGCLI:
    """Command Line Interface for the RAG against the machine system."""

    def index(
        self,
        max_chunk_size: int = 2000,
        raw_dir: str = "data/raw",
        processed_dir: str = "data/processed",
    ) -> None:
        """Ingest data from the raw folder and build the search index.

        Args:
            max_chunk_size (int): Maximum character length per chunk.
            raw_dir (str): Directory containing the raw corpus files.
            processed_dir (str): Directory where the built index will be saved.

        Returns:
            None
        """
        print(f"Starting indexing with max_chunk_size={max_chunk_size}...")
        index_corpus(
            max_chunk_size=max_chunk_size,
            raw_dir=raw_dir,
            processed_dir=processed_dir,
        )

    def search(
        self,
        query: str,
        k: int = 5,
        processed_dir: str = "data/processed",
    ) -> None:
        """Return the top-k sources for a single query.

        Args:
            query (str): User search query string.
            k (int): Maximum number of sources to return.
            processed_dir (str): Directory where the search index is stored.

        Returns:
            None
        """
        try:
            results = search_query(
                query=query, k=k, processed_dir=processed_dir
            )
            for res in results:
                print(
                    f"{res.file_path} "
                    f"[{res.first_character_index}:{res.last_character_index}]"
                )
        except Exception as e:
            print(f"Error during search: {e}")

    def search_dataset(
        self,
        dataset_path: str,
        k: int = 5,
        save_directory: str = "data/output/search_results",
    ) -> None:
        """Perform search over a full dataset and save results as JSON.

        Args:
            dataset_path (str): Path to the JSON question dataset.
            k (int): Number of top results to retrieve per question.
            save_directory (str): Directory where the output JSON will be saved.

        Returns:
            None
        """
        try:
            run_search_dataset(
                dataset_path=dataset_path,
                k=k,
                save_directory=save_directory,
            )
        except Exception as e:
            print(f"Error processing dataset: {e}")

    def answer(self, query: str, k: int = 5) -> None:
        """Answer a single query using the retrieved context.

        Args:
            query (str): Question to answer.
            k (int): Number of sources to retrieve as context for the LLM.

        Returns:
            None
        """
        try:
            sources = search_query(query=query, k=k)
            generator = RAGGenerator()
            answer_text = generator.generate_answer(query, sources)
            print(f"\nQuestion: {query}\n")
            print(f"Answer:\n{answer_text}")
        except Exception as e:
            print(f"Error generating answer: {e}")

    def answer_dataset(
        self,
        student_search_results_path: str,
        save_directory: str = "data/output/search_results_and_answer",
    ) -> None:
        """Generate answers for a dataset of search results.

        Args:
            student_search_results_path (str): Path to the search results JSON file.
            save_directory (str): Directory where the generated answers JSON will go.

        Returns:
            None
        """
        try:
            run_answer_dataset(
                student_search_results_path=student_search_results_path,
                save_directory=save_directory,
            )
        except Exception as e:
            print(f"Error processing answer_dataset: {e}")

    def evaluate(
        self,
        student_search_results_path: str,
        dataset_path: str,
        k: int = 10,
    ) -> None:
        """Evaluate recall@k against a ground-truth dataset.

        Args:
            student_search_results_path (str): Path to the student search results.
            dataset_path (str): Path to the ground-truth dataset.
            k (int): Cutoff rank k for recall evaluation.

        Returns:
            None
        """
        print(
            f"Assessing the results of {student_search_results_path} "
            f"with k={k}"
        )


if __name__ == "__main__":
    try:
        fire.Fire(RAGCLI)
    except BaseException as e:
        raise e
