setup-cache:
	@if [ -d $$HOME/sgoinfre ]; then \
		mkdir -p $$HOME/sgoinfre/.cache; \
		if [ -d $$HOME/.cache ] && [ ! -L $$HOME/.cache ]; then \
			cp -rn $$HOME/.cache/. $$HOME/sgoinfre/.cache/ 2>/dev/null || true; \
			rm -rf $$HOME/.cache; \
		fi; \
		if [ ! -e $$HOME/.cache ]; then \
			ln -s $$HOME/sgoinfre/.cache $$HOME/.cache; \
		fi; \
	else \
		echo "AVISO: sgoinfre não encontrado. A usar cache local."; \
		mkdir -p $$HOME/.cache; \
	fi

install:
	uv sync --python 3.10 --link-mode=copy

run: install
	uv run python -m src search_dataset --dataset_path data/datasets/UnansweredQuestions/dataset_docs_public.json --k 10 --save_directory data/output/search_results/UnansweredQuestions

run_all: setup-cache install
	@echo "\n--- 1/6: Indexação ---\n"
	uv run python -m src index --max_chunk_size 2000
	@echo "\n--- 2/6: Search Individual ---\n"
	uv run python -m src search --query "how to create a pipeline" --k 5
	@echo "\n--- 3/6: Search Dataset ---\n"
	uv run python -m src search_dataset --dataset_path data/datasets/datasets_public/public/UnansweredQuestions/dataset_docs_public.json --k 5 --save_directory data/output/search_results
	@echo "\n--- 4/6: Answer Individual ---\n"
	uv run python -m src answer --query "how to create a pipeline" --k 3
	@echo "\n--- 5/6: Answer Dataset ---\n"
	uv run python -m src answer_dataset --student_search_results_path data/output/search_results/dataset_docs_public.json --save_directory data/output/answers
	@echo "\n--- 6/6: Evaluate ---\n"
	uv run python -m src evaluate --student_search_results_path data/output/search_results/dataset_docs_public.json --dataset_path data/datasets/datasets_public/public/UnansweredQuestions/dataset_docs_public.json
	@echo "✅ Pipeline completo validado com sucesso!"

test: install
	uv run pytest tests/ -v

debug: install
	uv run python -m pdb -m src index --max_chunk_size 2000

clean:
	@rm -rf __pycache__ .mypy_cache .pytest_cache .ruff_cache
	@find . -type d -name '__pycache__' -prune -exec rm -rf {} +
	@find . -type f -name '*.pyc' -delete
	@rm -rf .venv 2>/dev/null || true
	@rm -rf uv.lock

fclean: clean
	@rm -rf data/output data/processed
	@rm -f uv.lock

lint: install
	uv run flake8 src tests
	uv run mypy src tests \
		--warn-return-any --warn-unused-ignores \
		--ignore-missing-imports --disallow-untyped-defs \
		--check-untyped-defs

lint-strict: install
	uv run flake8 src tests
	uv run mypy src tests --strict

re: fclean
	@$(MAKE) install

.PHONY: install run debug clean lint lint-strict re setup-cache test