UV = uv run python -m
SRC = src
DATA_DIR = ../data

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
	$(UV) $(SRC) search_dataset --dataset_path $(DATA_DIR)/datasets/public/UnansweredQuestions/dataset_docs_public.json --k 10 --save_directory $(DATA_DIR)/output/search_results/UnansweredQuestions

moulinette_docs_public:
	@echo "Starting moulinette_docs_public"
	$(UV) $(SRC) index --max_chunk_size 2000
	$(UV) $(SRC) search_dataset \
	  --dataset_path $(DATA_DIR)/datasets/datasets_public/public/UnansweredQuestions/dataset_docs_public.json \
	  --k 10 \
	  --save_directory $(DATA_DIR)/output/search_results/UnansweredQuestions
	../moulinette evaluate_student_search_results \
	  $(DATA_DIR)/output/search_results/UnansweredQuestions/dataset_docs_public.json \
	  $(DATA_DIR)/datasets/datasets_public/public/AnsweredQuestions/dataset_docs_public.json \
	  --k 10 --max_context_length 2000

moulinette_code_public:
	@echo "Starting moulinette_code_public"
	$(UV) $(SRC) index --max_chunk_size 2000
	$(UV) $(SRC) search_dataset \
	  --dataset_path $(DATA_DIR)/datasets/datasets_public/public/UnansweredQuestions/dataset_code_public.json \
	  --k 10 \
	  --save_directory $(DATA_DIR)/output/search_results/UnansweredQuestions
	../moulinette evaluate_student_search_results \
	  $(DATA_DIR)/output/search_results/UnansweredQuestions/dataset_code_public.json \
	  $(DATA_DIR)/datasets/datasets_public/public/AnsweredQuestions/dataset_code_public.json \
	  --k 10 --max_context_length 2000

moulinette_docs_private:
	@echo "\nStarting moulinette_docs_private\n"
	$(UV) $(SRC) index --max_chunk_size 2000
	$(UV) $(SRC) search_dataset \
	  --dataset_path $(DATA_DIR)/datasets/private/UnansweredQuestions/dataset_docs_private.json \
	  --k 10 \
	  --save_directory $(DATA_DIR)/output/search_results/UnansweredQuestions
	../moulinette evaluate_student_search_results \
	  $(DATA_DIR)/output/search_results/UnansweredQuestions/dataset_docs_private.json \
	  $(DATA_DIR)/datasets/private/AnsweredQuestions/dataset_docs_private.json \
	  --k 10 --max_context_length 2000

moulinette_code_private:
	@echo "\nStarting moulinette_code_private\n"
	$(UV) $(SRC) index --max_chunk_size 2000
	$(UV) $(SRC) search_dataset \
	  --dataset_path $(DATA_DIR)/datasets/private/UnansweredQuestions/dataset_code_private.json \
	  --k 10 \
	  --save_directory $(DATA_DIR)/output/search_results/UnansweredQuestions
	../moulinette evaluate_student_search_results \
	  $(DATA_DIR)/output/search_results/UnansweredQuestions/dataset_code_private.json \
	  $(DATA_DIR)/datasets/private/AnsweredQuestions/dataset_code_private.json \
	  --k 10 --max_context_length 2000

debug: install
	uv run python -m pdb -m src index --max_chunk_size 2000

clean:
	@rm -rf __pycache__ .mypy_cache .pytest_cache .ruff_cache 2>/dev/null || true
	@find . -type d -name '__pycache__' -prune -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name '*.pyc' -delete 2>/dev/null || true
	@rm -rf .venv 2>/dev/null || true
	@rm -rf uv.lock 2>/dev/null || true

fclean: clean
	@rm -rf $(DATA_DIR)/output $(DATA_DIR)/processed
	@rm -f uv.lock

lint: install
	$(UV) flake8 src
	@echo "flake8 ok"
	$(UV) mypy src \
		--warn-return-any \
		--warn-unused-ignores \
		--ignore-missing-imports \
		--disallow-untyped-defs \
		--check-untyped-defs

lint-strict: install
	@$(UV) flake8 src
	@$(UV) mypy src --strict

re: fclean
	@$(MAKE) install

.PHONY: install run debug clean lint lint-strict re setup-cache moulinette_docs_public moulinette_code_public moulinette_docs_private moulinette_code_private