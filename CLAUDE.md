# CLAUDE.md — agent guidance for vibe-council

Notes for coding agents (and humans) working in this repository. Read this before making
changes.

## Project identity

**vibe-council** is a **local-first AI "council" workflow tool**: multiple LLMs
collaboratively review or answer, with anonymized peer ranking, decision memory, and cost/
safety guardrails. The product is the **command-line interface** — everything runs on the
user's machine with their own API key; nothing is sent anywhere except the model calls the
user explicitly triggers.

The project began as a fork of [`karpathy/llm-council`](https://github.com/karpathy/llm-council)
and has diverged substantially. **Preserve that attribution/provenance** — do not remove or
weaken credit to the upstream project.

## What it does (CLI)

- **Modes** (which stages run): `extract`, `mini`, `review`, `full`.
- **Presets** (which models fill the roles): `cheap`, `balanced`, `premium` (premium is
  gated behind `--allow-premium`).
- **Project-local `.council/` workspace** for reviews, decisions, stages, usage, and locks.
- **Decision memory** (`vibe extract --save`, `vibe decisions ...`).
- **Guardrails**: premium guard, pre-run token guard, best-effort cost guard, loop guard,
  first-run API-key guard, `--usage` reporting.

## Important commands

```sh
# Version (global launcher)
scripts\vibe.ps1 --version          # Windows PowerShell
scripts/vibe.sh --version           # macOS / Linux

# Run the CLI directly (from repo root)
python -m backend.cli review --preset balanced --file plan.md --yes --usage
python -m backend.cli extract --preset balanced --file plan.md --save --yes

# Tests (stdlib unittest; use the repo venv interpreter)
.venv\Scripts\python.exe -m unittest discover -s tests -t .     # Windows
.venv/bin/python -m unittest discover -s tests -t .             # POSIX
```

The global `vibe` launcher (`scripts/vibe.ps1` / `.cmd` / `.sh`) wraps `python -m
backend.cli` while remembering the caller's working directory so `.council/` artifacts land
in the caller's project.

## Important directories

- **`backend/`** — the application. CLI entry `cli.py`; council orchestration `council.py`;
  model client `openrouter.py`; config/presets/modes `config.py`; guards `guards.py`;
  decision memory `decision_memory.py`; project workspace `project_workspace.py`. (`main.py`
  + `storage.py` are the older web-UI subsystem; the CLI does not depend on them.)
- **`scripts/`** — global launchers (`vibe.ps1`/`.cmd`/`.sh`) and installers (`install-vibe.*`).
- **`tests/`** — stdlib `unittest` suite; CI runs on Ubuntu/macOS/Windows.
- **`docs/`** — README-adjacent docs, `docs/plans/` (committed plan documents reviewed by
  the council), `docs/releases/`, release checklist, examples guidance.
- **`.council/`** — **local runtime workspace, gitignored.** Per-project reviews, decisions,
  stages, usage, locks. Never committed; can contain prompts/outputs.

## Safety rules (do not violate)

- **Never commit** `.council/`, `data/`, `.env`, `.venv/`, raw council outputs, or any API
  key/secret. Only `.env.example` is tracked. The API key is never printed.
- **Stay in scope.** Do not *expand* the provider, app/TUI/web, MCP, persona/advisor, or
  community surfaces unless a task explicitly scopes it. (Provider abstraction and the
  read-only MCP surface already exist — the rule is "don't grow them uninvited", not "don't
  start them".)
- **Preserve attribution/provenance** to `karpathy/llm-council`. Do not add or change a
  `LICENSE`, and do not alter legal/attribution wording, unless a task explicitly asks.
- **No history rewrite, no force-push, no merge** unless explicitly requested.
- Default council preset for real runs is `balanced`; do not use `premium`/`full` unless
  asked (premium needs `--allow-premium`; `full` is simply slower/more expensive).

## Known issues

- **Upstream / license / provenance cleanup is in progress.** Several files still descend
  from the unlicensed upstream; see `docs/plans/clean-repo-migration-manifest.md` and
  `docs/plans/rehome-repo-identity-strategy.md`. Licensing is unresolved — do not add a
  `LICENSE` yet.
- **Stale agent-facing wording is a recurring defect class.** `vibe project doctor` still
  reports preferences as "not applied to any behavior" (`backend/cli.py` ~859 and
  `backend/preferences.py` ~267), which v0.9.0 made untrue — see the preference note below.

> The old "`full` mode None-content ranking fragility" issue is **fixed** (PR #23):
> `parse_ranking_from_text` now returns `[]` for `None`/empty/unparsable input instead of
> raising. `review` is still the right default for plan/diff critique on cost grounds, not
> because `full` is broken.

## Current state & direction

- **Released: v0.9.1** (`pyproject.toml` is the source of truth). This is a mature `0.x`
  CLI, not an early prototype — v0.2's provider abstraction, `vibe doctor`, the read-only
  MCP surface, the Workbench, decision memory, and the context pack have **all shipped**.
  Don't plan work as if these are missing.
- **Preferences are partly applied (v0.9.0).** `docs/context/project/PREFERENCES.md`'s
  validated block is read by `review`/`diff` only, via the clamped, fail-closed
  `effective_suggestions()` reader in `backend/preferences.py`. It is **advisory and
  tighten-only**: it may raise the review preset floor or advise `--usage`, always announced
  on stderr; it can never lower a preset, never select `premium`, and never grant authority.
  `--preset` and `--no-preferences` override it. `PROFILE.md`/`AGENT-ROLES.md` are still
  presence-checked only — nothing parses them for behavior. Guards, executor, trust boundary,
  and the council prompt/ranking/synthesis paths stay preference-blind.
- **Current focus: onboarding.** Making the repo installable and understandable by another
  person or coding agent without the maintainer explaining it — see `AGENT_START_HERE.txt`,
  `docs/PROVIDERS.md`, and the README first-run path.
- **Persona / reviewer-role behavior is deferred**, per the council-backed v0.10.x surface
  decision gate in `docs/context/project/ROADMAP.md`. The maintainer has since named
  personalities as the next product task; that conflict is unresolved and must be settled as
  an explicit decision before any persona work starts.
- **Out of scope:** hosted SaaS, credit wallet, pricing, subscriptions, and any other
  commercialization (see `docs/plans/hosted-service-strategy.md`).

## Conventions

- Run the backend as `python -m backend.cli` from the repo root; backend modules use relative
  imports.
- Keep stdout clean (machine-readable); diagnostics and usage go to stderr.
- Tests are stdlib-only (`unittest`) — avoid adding new runtime dependencies without a reason.
