# DEMO-SwarmForge-Studio

This is a demonstration project for the SwarmForge Studio environment. It contains a simple Python "Hello World" application designed to validate project structure initialization and GitHub integration.

## Project Structure

- `app/`: Contains the main application logic.
- `tests/`: Contains unit tests for the application.
- `requirements.txt`: Lists Python dependencies.
- `.gitignore`: Specifies files to be ignored by Git.

## Development

Install dev dependencies:
```bash
pip install -e ".[dev]"
```

Run the application:
```bash
python app/main.py
```

Run lint, type check, and tests:
```bash
ruff check .
mypy app
pytest
```

CI runs all of the above on every pull request (see `.github/workflows/ci.yml`).

## Mission Objective
The goal of this project is to automate the creation of a standard Python project structure, verify GitHub connectivity, and ensure baseline code quality through automated checks — and to grow into a platform for building and coordinating multi-agent swarms. See [ROADMAP.md](ROADMAP.md) for the phased plan.
