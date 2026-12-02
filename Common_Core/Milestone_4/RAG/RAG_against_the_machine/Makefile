UV = uv run python -m
SRC = src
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
	$(UV) $(SRC) search_dataset --dataset_path data/datasets/UnansweredQuestions/dataset_docs_public.json --k 10 --save_directory data/output/search_results/UnansweredQuestions

moulinette_docs:
	$(UV) $(SRC) index --max_chunk_size 2000
	$(UV) $(SRC) search_dataset \
	  --dataset_path data/datasets/public/UnansweredQuestions/dataset_docs_public.json \
	  --k 10 \
	  --save_directory data/output/search_results/UnansweredQuestions
	../moulinette evaluate_student_search_results \
	  data/output/search_results/UnansweredQuestions/dataset_docs_public.json \
	  data/datasets/public/AnsweredQuestions/dataset_docs_public.json \
	  --k 10 --max_context_length 2000

moulinette_code:
	$(UV) $(SRC) index --max_chunk_size 2000
	$(UV) $(SRC) search_dataset \
	  --dataset_path data/datasets/public/UnansweredQuestions/dataset_code_public.json \
	  --k 10 \
	  --save_directory data/output/search_results/UnansweredQuestions
	../moulinette evaluate_student_search_results \
	  data/output/search_results/UnansweredQuestions/dataset_code_public.json \
	  data/datasets/public/AnsweredQuestions/dataset_code_public.json \
	  --k 10 --max_context_length 2000

test: install
	uv run pytest tests/ -v

debug: install
	$(UV) pdb -m src index --max_chunk_size 2000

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
	$(UV) flake8 src tests
	$(UV) mypy src tests \
		--warn-return-any --warn-unused-ignores \
		--ignore-missing-imports --disallow-untyped-defs \
		--check-untyped-defs

lint-strict: install
	$(UV) flake8 src tests
	$(UV) mypy src tests --strict

re: fclean
	@$(MAKE) install

.PHONY: install run debug clean lint lint-strict re setup-cache test