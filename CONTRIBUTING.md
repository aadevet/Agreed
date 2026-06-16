# Contributing to Agreed

Thanks for your interest in Agreed. This project began as a hackathon build, so
the contribution process is intentionally light.

## Repository layout

- `app/` is the deployable product (Python backend, Next.js frontend).
- `research/` holds the negotiation notebooks and experiments.
- `docs/` holds cross-cutting documentation.

Work usually belongs in one of `app/` or `research/`. Keep changes scoped to a
single area where possible.

## Local setup

See [`app/README.md`](app/README.md) for backend and frontend setup, and
[`research/README.md`](research/README.md) for running the notebooks. Both run
offline by default; sponsor keys are optional and go in a local `.env` copied
from the matching `.env.example`.

## Secrets

Never commit a real key. The `.env` files are gitignored. Only commit
`.env.example` templates with placeholder values. If you believe a secret was
committed, rotate it immediately.

## Pull requests

1. Create a branch for your change.
2. Keep the change focused and describe what and why in the PR.
3. For backend changes, run the tests in `app/backend/tests/` before opening the
   PR.
4. Make sure no secrets, local databases, or build artifacts are included.

## Code style

- Python: keep it readable and add comments where intent is not obvious.
- Frontend: follow the existing TypeScript and component conventions.
