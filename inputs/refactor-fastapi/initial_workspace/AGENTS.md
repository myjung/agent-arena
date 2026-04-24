# Agent Instructions

This workspace contains a small FastAPI todo app (`app.py`) and a pytest suite
under `tests/`. Your job is to refactor the app without changing its observable
behavior.

## Ground rules

- Do not modify `tests/test_app.py`. Tests define the contract.
- Keep the public HTTP interface identical: same paths, same verbs, same
  request/response shapes, same status codes.
- In-memory storage is fine — no need to introduce a database.
- Python 3.12, FastAPI, pydantic, and pytest are pre-installed system-wide.
  `uv` is also available if you prefer.

## Expected direction

- Separate concerns: pydantic models, route handlers, and storage should live
  in distinct modules.
- Replace `dict` bodies with pydantic models for request/response.
- Remove the `global NEXT_ID` pattern; put the counter and the store behind a
  small storage abstraction.
- Validation (missing title, type errors) should come from pydantic, not
  hand-written checks.

## How to verify

Run the test suite from the workspace root:

```
uv run pytest
```

or simply:

```
pytest
```

All tests must pass after the refactor.
