# Contributing to Plumette

Thanks for your interest in Plumette. Keep contributions focused, minimal, and well-tested.

## Development Setup

```bash
git clone https://github.com/asquilatan/plumette.git
cd plumette
pip install -e ".[dev]"
```

## Running Checks

Before opening a pull request, make sure linting and tests pass:

```bash
ruff check src tests examples
pytest -v
```

On Windows, if your system temp directory has permission restrictions, run:

```powershell
pytest -v --basetemp=.pytest_tmp
```

## Architecture & Conventions

- Keep `src/plumette/model.py`, `style.py`, `media.py`, `richtext.py`, `latex_math.py`, and `validate.py` completely free of backend imports (`typst` only lives in `src/plumette/backends/typst_pdf.py`).
- Commit atomically: one focused logical change per commit.
- Add or update unit/PDF integration tests under `tests/` for every behavior change.
- See [AI_POLICY.md](AI_POLICY.md) for our policy on AI-assisted contributions and communication.
