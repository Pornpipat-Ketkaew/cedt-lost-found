# Contributing

Thanks for helping CEDT students get their things back. Bug reports, ideas from students and TAs, and small pull requests are all welcome.

## Reporting a problem

Open an issue with the **Bug report** template. Include what you did, what you expected, and a screenshot. Please don't post real names, emails or photos of other people in issues.

Security problems go through [SECURITY.md](SECURITY.md), not public issues.

## Development setup

Follow [Run it on your computer](README.md#run-it-on-your-computer) in the README. You need Python 3.12+, Node.js 20+ and PostgreSQL (or SQLite for quick tests).

## Making a change

1. Fork the repository and create a branch from `main`.
2. Backend: put the rules about who may do what in the router, and add a pytest test in `backend/tests/` for every new endpoint or rule, including the "not allowed" case.
3. Frontend: keep every call to the backend in `frontend/src/api.js`.
4. Run `pytest` in `backend/` and `npm run build` in `frontend/`. Both must pass, as they do in CI.
5. Open a pull request and fill in the template. Add a screenshot for visual changes.

## Style

- Python: type hints, FastAPI dependencies for "who is calling?", SQLAlchemy 2 style `select()`.
- React: function components and hooks, plain CSS, one accent colour for the main action only.
- One logical change per commit, with a short imperative message such as `Hide claimer email until approval`.
- Add a line under `[Unreleased]` in [CHANGELOG.md](CHANGELOG.md) for anything a user would notice.

By contributing, you agree that your contribution is licensed under the [MIT License](LICENSE) and that you follow the [Code of Conduct](CODE_OF_CONDUCT.md).
