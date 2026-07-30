# Providers & API keys

Everything on this page is derived from [`backend/providers.py`](../backend/providers.py),
[`backend/config.py`](../backend/config.py), [`backend/doctor.py`](../backend/doctor.py), and
[`.env.example`](../.env.example). If a command's behavior ever disagrees with this page, the
code wins — please open an issue.

---

## The two things people get wrong

**1. vibe-council supports exactly two providers.**

```text
openrouter   (default, remote, needs an API key)
ollama       (local, no API key, no dollar cost)
```

That's the whole list (`SUPPORTED_PROVIDERS` in `backend/providers.py`). There is **no direct
OpenAI provider, no direct Anthropic provider, and no direct Gemini provider.** vibe-council
does **not** read `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `GEMINI_API_KEY` — setting them
has no effect.

GPT, Claude, and Gemini models *are* what the presets use — but they are reached **through
OpenRouter** as model IDs (`openai/gpt-5.1`, `anthropic/claude-sonnet-4.5`,
`google/gemini-2.5-pro`). One OpenRouter account pays for all of them. A bare OpenAI or
Anthropic key **cannot** substitute for an OpenRouter key.

**2. A chat subscription is not API access.**

| You have | Usable by vibe-council? | Why |
|---|---|---|
| **ChatGPT** Plus / Pro / Team | **No** | Consumer subscription. It does not include OpenAI API credit — the API is billed separately at platform.openai.com. |
| **Claude** Pro / Max | **No** | Consumer subscription. It does not include Anthropic API credit — the API is billed separately at console.anthropic.com. |
| **OpenAI** API key | **Not directly** | Real programmatic access, but vibe-council has no OpenAI provider. Use OpenRouter (which can route to GPT models) or Ollama. |
| **Anthropic** API key | **Not directly** | Same — no Anthropic provider. |
| **Google / Gemini** API key | **Not directly** | Same — no Gemini provider. |
| **OpenRouter** API key | **Yes** | The default and recommended path. Unlocks every preset. |
| **Ollama** + a pulled model | **Yes** | Free, fully local, no cloud egress. Lower review quality; reports no cost. |

There is no subscription detection and no unofficial-endpoint workaround, by design. If you
only have a chat subscription, your two honest options are an OpenRouter key or Ollama.

---

## Support matrix

| Provider | Status | What you need | Configuration | Local/remote | Diagnostic | Common failure | Usage/cost reported |
|---|---|---|---|---|---|---|---|
| **OpenRouter** | Supported (default) | API key **with credit** | `OPENROUTER_API_KEY` | Remote | `vibe doctor` | 401 invalid key · 402 no credit · 404 stale model ID | Yes — provider-reported |
| **Ollama** | Supported | Local server + a pulled model | `VIBE_PROVIDER=ollama`, `VIBE_OLLAMA_MODEL`, optional `OLLAMA_HOST` (loopback only) | Local | `vibe doctor` | server not running · model not pulled · unset `VIBE_OLLAMA_MODEL` | Tokens only — **no dollar cost**, so `--max-cost` can't be enforced |
| OpenAI API | Not supported directly | — | — | — | — | — | — |
| Anthropic API | Not supported directly | — | — | — | — | — | — |
| Google / Gemini API | Not supported directly | — | — | — | — | — | — |

Select the provider with `VIBE_PROVIDER` (default `openrouter`). An unsupported value fails
clearly rather than falling back silently.

---

## Environment variables

Complete list of what the code actually reads. Full annotated version:
[`.env.example`](../.env.example).

| Variable | Provider | Purpose |
|---|---|---|
| `OPENROUTER_API_KEY` | openrouter | **Required.** Your OpenRouter key. Never printed. |
| `VIBE_PROVIDER` | both | `openrouter` (default) or `ollama`. |
| `VIBE_OLLAMA_MODEL` | ollama | A model you've `ollama pull`ed. Maps preset IDs onto one local model. |
| `OLLAMA_HOST` | ollama | Default `http://127.0.0.1:11434`. **Loopback only** — non-loopback is refused. |
| `MODEL_GEMINI_FLASH`, `MODEL_GEMINI_PRO`, `MODEL_CLAUDE_HAIKU`, `MODEL_CLAUDE_SONNET`, `MODEL_CLAUDE_OPUS`, `MODEL_GPT`, `MODEL_GROK`, `MODEL_TITLE` | openrouter | Optional overrides for preset model IDs. Use when a default 404s. |
| `VIBE_PYTHON`, `VIBE_COUNCIL_HOME`, `VIBE_CALLER_CWD` | launcher | Interpreter / repo-location / caller-directory escape hatches for the `vibe` wrappers. |

**Not read by vibe-council:** `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`,
`GOOGLE_API_KEY`.

---

## Where to put the key

Two supported mechanisms — a local `.env` file, and ordinary process environment variables.
There is no keychain integration and no `vibe config set` command.

> **Never** paste a key into chat, source code, a test, `.env.example`, a commit, or an issue.
> Examples below use `your_key_here` deliberately.

### Persistent — `.env` in the repo root (recommended)

`backend/config.py` calls `load_dotenv()` and `python-dotenv` is a declared dependency, so
this is genuinely supported.

```powershell
# Windows PowerShell, from the repo root
Copy-Item .env.example .env
# then edit .env and set:  OPENROUTER_API_KEY=your_key_here
```

```sh
# macOS / Linux, from the repo root
cp .env.example .env
# then edit .env and set:  OPENROUTER_API_KEY=your_key_here
```

`.env` is gitignored. Confirm it yourself:

```bash
git check-ignore -v .env
```

### Session-only — environment variable

Disappears when the terminal closes. Good for a quick test; the usual cause of "it worked
yesterday".

```powershell
$env:OPENROUTER_API_KEY = "your_key_here"
```

```sh
export OPENROUTER_API_KEY="your_key_here"
```

On Windows, `setx` makes a variable persistent but stores it in plain text in your user
registry — prefer `.env` unless you specifically want a machine-wide variable.

### Verify without printing it

```powershell
if ($env:OPENROUTER_API_KEY) { "set" } else { "not set" }
```

```sh
[ -n "$OPENROUTER_API_KEY" ] && echo set || echo "not set"
```

The real check, either platform:

```bash
vibe doctor --offline
```

### Replace or remove

Edit or delete `.env`; or `$env:OPENROUTER_API_KEY = ""` (PowerShell) / `unset
OPENROUTER_API_KEY` (POSIX). Then re-run `vibe doctor`. If a key was ever exposed, rotate it
at the provider — treat the old one as burned.

---

## Ollama setup (local, free)

```sh
# 1. install from https://ollama.com and start it, then:
ollama pull llama3.1
```

```powershell
# 2. point vibe at it (session-only; use .env to persist)
$env:VIBE_PROVIDER = "ollama"
$env:VIBE_OLLAMA_MODEL = "llama3.1"
vibe doctor
```

`VIBE_OLLAMA_MODEL` is effectively required: presets carry OpenRouter-style IDs like
`anthropic/claude-sonnet-4.5`, which a local server won't recognize. Without it, runs fail
with a model-not-found error. (Per-provider preset config is future work.)

Ollama reports token counts but **no dollar cost** — `--usage` says so honestly and
`--max-cost` cannot be enforced for Ollama runs. Nothing is ever fabricated.

---

## Verifying with `vibe doctor`

`vibe doctor` runs **no inference and spends no tokens**. For OpenRouter it probes the
model-**list** endpoint (`GET /models`), never chat/completions. The key value is never
printed.

```bash
vibe doctor --offline
```

```bash
vibe doctor
```

Exit codes: `0` all checks passed · `1` a check failed · `2` unsupported provider.

| Message | What it means | Fix |
|---|---|---|
| `openrouter:key … is not set` | No key in the environment or `.env`. | [Where to put the key](#where-to-put-the-key) |
| `openrouter:key … is still the .env.example placeholder` | You copied `.env.example` but never edited it. The literal placeholder counts as unconfigured, on purpose. | Set a real key. |
| `openrouter:reachability … check failed: HTTP 401` | Key present but rejected — invalid, revoked, or stray quotes/whitespace in `.env`. | Re-copy and replace the key. |
| `openrouter:reachability … network error` | DNS, proxy, or offline. | Check connectivity, or use `--offline`. |
| `ollama:host … Refusing non-loopback` | `OLLAMA_HOST` isn't loopback. Refused by design; **no request is made**. | Use `http://127.0.0.1:11434`. |
| `ollama:reachability … server not reachable` | Ollama installed but not running, or a different port. | Start Ollama. |
| `ollama:models … no local models installed` | Nothing pulled yet. | `ollama pull llama3.1` |
| `ollama:model-availability … is not installed locally` | `VIBE_OLLAMA_MODEL` names a model you never pulled. | `ollama pull <model>`, or use one the doctor lists. |

**A passing doctor does not prove you have credit.** The model-list probe succeeds with a
zero-balance key; you'll see HTTP 402 on the first real run. Add credit at openrouter.ai.

`vibe project doctor` is a *different* command — read-only **repository** readiness for agent
onboarding (docs present, no dangerous staged files, context health). No provider checks.

---

## Cost & safety notes

- Presets decide which models run: `cheap` → `balanced` (default) → `premium`. `premium` is
  **blocked** unless you pass `--allow-premium`.
- Always pass `--usage` so tokens/cost are visible. Cost is **provider-reported**, never a
  fabricated figure.
- `--max-tokens N` is the only **hard pre-run** block (exit 4). `--max-cost` is best-effort
  and post-run (exit 6), because exact cost is only known after the provider responds.
- With OpenRouter, the prompts, files, and diffs you review **leave your machine**. Only
  Ollama is local inference. See [Privacy & local-first](../README.md#privacy--local-first).

## Adding a provider

Out of scope for now — see the roadmap in [`README.md`](../README.md). A new provider means
an adapter implementing the `Provider` protocol in
[`backend/providers.py`](../backend/providers.py), registration in `_PROVIDER_INSTANCES`,
diagnostics in [`backend/doctor.py`](../backend/doctor.py), and per-provider preset model IDs
(the open problem — presets are OpenRouter-shaped today).
