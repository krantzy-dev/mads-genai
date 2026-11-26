# Machine Learning

This repo is based on the [Machine Learning](https://mbrede.github.io/generative_ai/) course taught by [Max Brede](https://github.com/mbrede) and [Alwin Klick](https://github.com/alwinklick) at the Kiel University of Applied Sciences. 
It is mainly used for learning purposes and working on the tasks of the course.

## Installation

### Requirements
-------------------------------------------------
- Python 3.13 or higher (refer to .python-version file)
- [uv](https://docs.astral.sh/uv/) (recommended), or pip

### Installation
-------------------------------------------------
With uv:
```
uv sync --all-groups
```

Also make sure to install the pre-commit-hooks by running:
```
uv run pre-commit install
uv run pre-commit run --all-files
```

### Configuration
-------------------------------------------------
Copy the `.env.example` file as `.env` and fill in your own values.

## Usage
All functionality is available through the console interface. Run `uv run mads-genai <command> --help` for all options.

## License
MIT