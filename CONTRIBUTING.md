# Contributing to ScriptCare

Thank you for your interest in contributing! Here's how to get started.

## Development Setup

1. **Fork** the repository and clone your fork
2. Create a virtual environment: `python -m venv venv && venv\Scripts\activate`
3. Install dependencies: `pip install -r requirements.txt`
4. Install frontend deps: `cd frontend && npm install`
5. Copy `.env.example` to `.env` and add your API keys

## Making Changes

- Create a feature branch from `main`: `git checkout -b feature/your-feature`
- Keep commits focused and write descriptive commit messages
- For backend changes, ensure the FastAPI server starts without errors
- For frontend changes, ensure `npm run dev` works and the UI is responsive

## Code Style

- **Python**: Follow PEP 8. Add docstrings to all public functions.
- **JavaScript/JSX**: Use consistent formatting (Prettier recommended).
- **No secrets**: Never commit `.env` files, API keys, or model weights.

## Pull Request Process

1. Ensure your branch is up-to-date with `main`
2. Describe what your PR does and why in the PR description
3. Link any related issues

## Reporting Issues

Use GitHub Issues to report bugs. Include:
- Steps to reproduce
- Expected vs actual behaviour
- OS, Python version, Node version
- Any relevant log output

## Important Notes

- Model weight files (`.pt`, `.pth`) must **not** be committed — they are in `.gitignore`
- The `.env` file must **never** be committed — use `.env.example` as a template
- Large datasets go in `data/` which is also gitignored
