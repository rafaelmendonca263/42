import json
from pathlib import Path
from typing import Any
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from src.models import (
    MinimalAnswer,
    StudentSearchResultsAndAnswer,
    MinimalSource,
)
from tqdm import tqdm

MODEL_NAME = "Qwen/Qwen3-0.6B"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT.parent / "data"


class RAGGenerator:
    """Load the Qwen causal language model and generate answers from context.

    Attributes:
        model_name (str): Identifier of the pretrained Hugging Face model.
        tokenizer (Any): Loaded tokenizer instance, or None before initialization.
        model (Any): Loaded causal LM instance, or None before initialization.
    """

    def __init__(self, model_name: str = MODEL_NAME) -> None:
        """Initialize the RAGGenerator with a target model name.

        Args:
            model_name (str): Hugging Face model identifier to load.
        """
        self.model_name: str = model_name
        self.tokenizer: Any = None
        self.model: Any = None

    def _load_model(self) -> None:
        """Lazy-load the tokenizer and model onto GPU (if available) or CPU.

        Returns:
            None
        """
        if self.model is None:
            print(f"Loading model {self.model_name}...")
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            is_cuda: bool = torch.cuda.is_available()
            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_name,
                dtype=torch.float16 if is_cuda else torch.float32,
                device_map="auto" if is_cuda else None,
            )
            if not is_cuda:
                self.model = self.model.to("cpu")

    def generate_answer(
        self,
        question: str,
        sources: list[MinimalSource],
        max_new_tokens: int = 256,
    ) -> str:
        """Generate a concise answer for a question grounded in retrieved sources.

        Args:
            question (str): The user query to answer.
            sources (list[MinimalSource]): Retrieved source spans forming the context.
            max_new_tokens (int): Maximum number of new tokens to generate.

        Returns:
            str: Generated response grounded in the context, or a fallback message
                if no relevant context is available.
        """
        if not sources or not question.strip():
            return "Information not found in context."

        context_parts: list[str] = []
        for src in sources:
            try:
                real_file_path = DATA_DIR.parent / src.file_path
                file_text = real_file_path.read_text(
                    encoding="utf-8", errors="ignore"
                )
                snippet = file_text[
                    src.first_character_index:src.last_character_index
                ]
                context_parts.append(f"Source ({src.file_path}):\n{snippet}")
            except Exception:
                continue

        context = "\n\n".join(context_parts)
        if not context.strip():
            return "Information not found in context."

        self._load_model()

        messages: list[dict[str, str]] = [
            {
                "role": "system",
                "content": (
                    "You are a precise coding assistant. Answer the user's "
                    "question directly and concisely using ONLY the "
                    "provided context. If the context does not contain the "
                    "answer, reply strictly: 'Information not found in context.'"
                ),
            },
            {
                "role": "user",
                "content": f"Context:\n{context}\n\nQuestion: {question}",
            },
        ]

        prompt: str = self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=False,
        )

        if self.tokenizer.pad_token_id is None:
            self.tokenizer.pad_token_id = self.tokenizer.eos_token_id

        inputs = self.tokenizer(prompt, return_tensors="pt")
        device = next(self.model.parameters()).device
        inputs = {k: v.to(device) for k, v in inputs.items()}

        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                do_sample=False,
                repetition_penalty=1.1,
                pad_token_id=self.tokenizer.pad_token_id,
                eos_token_id=self.tokenizer.eos_token_id,
            )

        input_len: int = inputs["input_ids"].shape[1]
        generated_tokens = outputs[0][input_len:]
        answer: str = self.tokenizer.decode(
            generated_tokens, skip_special_tokens=True
        ).strip()
        return answer


def run_answer_dataset(
    student_search_results_path: str,
    save_directory: str = "data/output/search_results_and_answer",
) -> None:
    """Generate answers for all questions in a search results JSON file and save them.

    Args:
        student_search_results_path (str): Path to the JSON file containing
            retrieved sources for each question.
        save_directory (str): Directory where the output JSON with generated
            answers will be saved.

    Returns:
        None

    Raises:
        FileNotFoundError: If student_search_results_path does not exist.
    """
    path = Path(student_search_results_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found at {student_search_results_path}")

    data: Any = json.loads(path.read_text(encoding="utf-8"))
    search_results: list[dict[str, Any]] = data.get("search_results", [])
    k: int = data.get("k", 5)

    generator = RAGGenerator()
    minimal_answers: list[MinimalAnswer] = []

    print(f"Generating answers for {len(search_results)} questions...")

    for item in tqdm(search_results, desc="Progress"):
        q_id: str = item.get("question_id", "")
        q_text: str = item.get("question", "")
        raw_sources: list[dict[str, Any]] = item.get("retrieved_sources", [])

        sources = [MinimalSource(**src) for src in raw_sources]
        answer_text = generator.generate_answer(q_text, sources)

        minimal_answers.append(
            MinimalAnswer(
                question_id=q_id,
                question=q_text,
                retrieved_sources=sources,
                answer=answer_text,
            )
        )

    student_answer_results = StudentSearchResultsAndAnswer(
        search_results=minimal_answers, k=k
    )

    save_dir = Path(save_directory)
    if not save_dir.is_absolute() and not str(save_dir).startswith(".."):
        save_dir = DATA_DIR.parent / save_directory

    save_dir.mkdir(parents=True, exist_ok=True)
    out_file = save_dir / path.name

    out_file.write_text(
        json.dumps(student_answer_results.model_dump(), indent=2),
        encoding="utf-8",
    )
    print(f"Saved student_search_results_and_answer to {out_file}")
