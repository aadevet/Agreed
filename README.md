# Agreed

**Better agreements, faster.**

Agreed is a multi-agent negotiation system. AI agents represent each party in a
deal and reach optimal, transparent agreements inside a chosen moderation
framework, with every agent move traced in W&B Weave and visible to the user.
Built at WeaveHacks 4 (the Weights & Biases hackathon, June 6 to 7, 2026).
Theme: self-improving agents.

Agreeing is an optimization problem. Standard human negotiation anchors on one
dimension (usually price) and resolves issues one at a time, leaving
cross-dimensional trades on the table. Agreed keeps every dimension open at
once, so agents can discover Pareto-efficient outcomes that a price-first
negotiation would miss, and it does so observably, with a human approving every
step.

---

## Repository layout

This is a monorepo with two clearly separated bodies of work.

```
.
├── app/         Full-stack product: negotiation engine, multi-agent harness,
│                FastAPI backend, Next.js + CopilotKit frontend, deploy config
├── research/    Negotiation experiments and notebooks: inference engine,
│                protocol variants (SNT, probe-phase), result charts, analysis
├── docs/        Cross-cutting docs: hackathon rules and the project deck
└── media/       Demo recording
```

- **`app/`** is the deployable application. See [`app/README.md`](app/README.md)
  for architecture, quick start, and the self-improvement loop.
- **`research/`** is the exploratory work behind the negotiation logic: how
  agents infer an opponent's hidden priorities and discover logrolling trades.
  See [`research/README.md`](research/README.md).

## What it does

Legal and business negotiations are slow, opaque, and biased toward whoever has
better information. Agreed turns agreement-finding into an observable
optimization problem:

- **Representation agents** learn each party's priorities from a short
  onboarding.
- **Negotiator agents** trade concessions under a moderator's fairness rules
  (Pareto, Rawlsian, or fixed rules).
- **A self-improvement loop** reads Weave traces and tunes negotiator strategy,
  so the next deal measurably moves up and to the right on a 2D utility plot.
- **You stay in control.** Nothing binds without a human signature. You approve
  the intent summary, the negotiation brief, and the final terms.

Useful for procurement, B2B contracts, commercial leases, salary talks,
insurance settlements, M&A term sheets, and multi-stakeholder decisions.

## Quick start

Backend and frontend live in `app/`. In short:

```bash
# Backend (offline-safe heuristic agents by default)
cd app/backend
python -m venv .venv && source .venv/bin/activate
pip install -e .
python -m agreed.scripts.run_negotiation

# Frontend
cd app/frontend
pnpm install && pnpm dev   # http://localhost:3000
```

Everything runs offline with deterministic agents. Add sponsor keys in a local
`.env` (copy from `app/.env.example`) to enable the hosted Weave dashboard and
real model reasoning. Full instructions: [`app/README.md`](app/README.md) and
[`docs/`](docs).

## Sponsor tools and protocols

W&B Weave (tracing on every agent, LLM, tool, and agent-to-agent call), W&B
Inference, the W&B MCP server, OpenAI, CopilotKit / AG-UI, Redis, Mem0, E2B,
Exa, and Twilio. A custom A2A message format gates plug-in agents behind a
capability check, and a LangGraph moderator orchestrates turn-taking. See
[`app/SUBMISSION.md`](app/SUBMISSION.md) for the full breakdown.

## Team

Built by Alexander de Vet and Milan Liessens Dujardin at WeaveHacks 4.

## License

Released under the [MIT License](LICENSE).
