default:
    just --list

# run app
run:
    uv run streamlit run app.py

# linting code
lint:
    uv run black .
    uv run ruff check --fix