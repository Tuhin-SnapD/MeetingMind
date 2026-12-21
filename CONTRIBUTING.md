# Contributing to MeetingMind

Thanks for taking the time to contribute. This guide keeps the project easy to work on for everyone.

## Ways to contribute

- Report a bug
- Suggest a feature
- Improve documentation
- Add or improve tests
- Fix an issue labelled `good first issue`
- Add a provider, integration, or accessibility improvement

## Before you start

- Search existing issues and pull requests to avoid duplicate work.
- For a large change, open an issue first so we can agree on the approach.
- Keep pull requests focused on one problem.

## Development setup

```bash
git clone https://github.com/Tuhin-SnapD/MeetingMind.git
cd MeetingMind

# Backend
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload

# Frontend, in a second terminal
cd frontend
npm install
npm run dev
```

You do not need real provider keys for most UI work. MeetingMind falls back to demo data when Microsoft Graph is unavailable.

## Code style

### Python

- Follow PEP 8 and keep lines readable.
- Use type hints for new public functions.
- Keep route handlers thin; put business logic in `app/services` or `app/integrations`.
- Use the existing logger instead of `print`.
- Read configuration from environment variables; never hardcode credentials, tenant URLs, or personal names.

### JavaScript / React

- Use functional components and hooks.
- Keep API calls in `src/services/api.js`.
- Use Material UI components and the existing theme tokens.
- Avoid inline magic colours; use the theme where possible.
- Run `npm run build` before opening a pull request.

## Tests

The todo API has a regression test that runs in CI. More test coverage is welcome. Suggested starting points:

- Unit tests for `app/utils/user_identity.py`
- API tests with FastAPI's `TestClient`
- Provider abstraction tests with mocked OpenAI and Bedrock clients
- Frontend component tests with Vitest and Testing Library

If you add tests, also add the command to the README and CI workflow.

## Commit messages

Use short, imperative messages:

```text
Add local Ollama provider
Fix Teams mention detection for hyphenated names
Document Windows WASAPI capture
```

## Pull requests

1. Fork the repository and create a branch.
2. Make your change and keep the diff focused.
3. Update documentation if behaviour or configuration changes.
4. Run the checks below.
5. Open a pull request and describe the problem, the solution, and how you tested it.

```bash
# Backend syntax check
python -m compileall -q backend/app

# Frontend production build
cd frontend && npm run build
```

## Reporting bugs

Include:

- Operating system and versions (Python, Node, browser)
- Steps to reproduce
- Expected and actual behaviour
- Relevant backend logs with secrets removed
- Whether you used Docker or a local install

## Security

Do not report security vulnerabilities in public issues. See [SECURITY.md](SECURITY.md).

## Code of conduct

By participating, you agree to follow our [Code of Conduct](CODE_OF_CONDUCT.md).
