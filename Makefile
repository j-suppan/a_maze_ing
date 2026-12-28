PYTHON := uv run python3

install:
	uv sync
	# Si tu installes un wheel local de MiniLibX :
	# uv pip install ./mlx-*.whl

run:
	$(PYTHON) a_maze_ing.py config.txt

debug:
	$(PYTHON) -m pdb a_maze_ing.py config.txt

lint:
	uv run flake8 --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs .
	uv run mypy .

clean:
	rm -rf __pycache__ .mypy_cache .pytest_cache build dist *.egg-info
