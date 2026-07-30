"""Structural guards for the first-run onboarding surface.

Stdlib-only (`unittest`), OS-agnostic, no network, no model calls, no API key.
These are file-content assertions that catch the specific ways an onboarding
docs set rots:

- ``AGENT_START_HERE.txt`` going missing or stopping being referenced from the
  README (the whole entry point depends on that pointer),
- the docs naming an environment variable the code does not read, or claiming a
  provider the code does not implement (the honesty guarantee),
- a real-looking secret, or a developer-local path, landing in a public file
  (``tests/test_no_dev_paths.py`` covers ``README.md``/``docs/**.md`` but not a
  root ``.txt``),
- the docs telling a user to paste a key into the chat,
- referenced example/doc files not existing.

They deliberately do NOT assert on command *output* (that drifts and would need
real model calls) — only that documented commands and variables exist in code.
"""

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
AGENT_FILE = REPO_ROOT / "AGENT_START_HERE.txt"
README = REPO_ROOT / "README.md"
PROVIDERS_DOC = REPO_ROOT / "docs" / "PROVIDERS.md"
ENV_EXAMPLE = REPO_ROOT / ".env.example"


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


class TestOnboardingFilesExist(unittest.TestCase):
    def test_agent_bootstrap_file_present(self):
        self.assertTrue(AGENT_FILE.is_file(), "AGENT_START_HERE.txt must exist at the repo root")

    def test_providers_doc_present(self):
        self.assertTrue(PROVIDERS_DOC.is_file(), "docs/PROVIDERS.md must exist")

    def test_readme_points_at_agent_bootstrap_file(self):
        self.assertIn("AGENT_START_HERE.txt", read(README),
                      "README.md must tell agent users which file to send")

    def test_agent_entry_appears_before_deep_reference_sections(self):
        """The agent entry must be near the top, not buried under architecture."""
        text = read(README)
        entry = text.index("AGENT_START_HERE.txt")
        for later_heading in ("## Modes", "## Presets and models", "## Roadmap"):
            self.assertLess(entry, text.index(later_heading),
                            f"the AGENT_START_HERE.txt pointer must appear before '{later_heading}'")


class TestReferencedFilesResolve(unittest.TestCase):
    """Files the onboarding docs point at must actually exist."""

    def test_agent_file_references_resolve(self):
        text = read(AGENT_FILE)
        for rel in ("README.md", "CLAUDE.md", ".env.example", "pyproject.toml",
                    ".python-version", "docs/PROVIDERS.md", "docs/agent-quickstart.md",
                    "backend/config.py", "backend/providers.py", "backend/doctor.py",
                    "examples/plans/feature-plan.md"):
            self.assertIn(rel, text, f"AGENT_START_HERE.txt should reference {rel}")
            self.assertTrue((REPO_ROOT / rel).exists(), f"referenced path missing: {rel}")

    def test_providers_doc_relative_links_resolve(self):
        text = read(PROVIDERS_DOC)
        targets = re.findall(r"\]\((?!https?://|#)([^)#]+)(?:#[^)]*)?\)", text)
        self.assertTrue(targets, "docs/PROVIDERS.md should link to repo files")
        for t in targets:
            self.assertTrue((PROVIDERS_DOC.parent / t).resolve().exists(),
                            f"docs/PROVIDERS.md links to missing {t}")


class TestProviderClaimsMatchCode(unittest.TestCase):
    """The docs must not promise a provider or env var the code lacks."""

    def test_documented_providers_match_supported_providers(self):
        from backend import providers
        self.assertEqual(set(providers.SUPPORTED_PROVIDERS), {"openrouter", "ollama"},
                         "onboarding docs are written for exactly these two providers; "
                         "update docs/PROVIDERS.md and AGENT_START_HERE.txt if this changes")
        for doc in (AGENT_FILE, PROVIDERS_DOC):
            text = read(doc)
            for name in providers.SUPPORTED_PROVIDERS:
                self.assertIn(name, text, f"{doc.name} should document provider '{name}'")

    def test_documented_env_vars_are_read_by_code(self):
        """Every provider/config variable the docs name must appear in the code."""
        code = "\n".join(read(REPO_ROOT / "backend" / f)
                         for f in ("config.py", "providers.py", "doctor.py"))
        documented = {"OPENROUTER_API_KEY", "VIBE_PROVIDER", "VIBE_OLLAMA_MODEL", "OLLAMA_HOST"}
        for var in documented:
            self.assertIn(var, code, f"docs name {var} but no backend module reads it")
            for doc in (AGENT_FILE, PROVIDERS_DOC):
                self.assertIn(var, read(doc), f"{doc.name} should document {var}")

    def test_unsupported_provider_keys_are_marked_unsupported(self):
        """`OPENAI_API_KEY` etc. must be named only to say they are NOT read."""
        for var in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY"):
            for module in ("config.py", "providers.py", "doctor.py"):
                self.assertNotIn(var, read(REPO_ROOT / "backend" / module),
                                 f"{module} unexpectedly reads {var} — the docs claim it is "
                                 f"not supported; reconcile them")
            for doc in (AGENT_FILE, PROVIDERS_DOC):
                text = read(doc)
                self.assertIn(var, text,
                              f"{doc.name} should explicitly tell users {var} is not read")

    def test_model_override_vars_match_config(self):
        from backend import config
        text = read(PROVIDERS_DOC)
        for var in config.MODEL_ENV_VARS:
            self.assertIn(var, text, f"docs/PROVIDERS.md should list the override {var}")

    def test_env_example_only_documents_supported_keys(self):
        """`.env.example` must not offer an unsupported provider key."""
        text = read(ENV_EXAMPLE)
        self.assertIn("OPENROUTER_API_KEY", text)
        for var in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY"):
            self.assertNotIn(var, text,
                             f".env.example must not suggest {var} — it is not read")


class TestSubscriptionHonesty(unittest.TestCase):
    """The consumer-subscription vs API-access distinction must stay explicit."""

    def test_docs_distinguish_subscription_from_api_access(self):
        for doc in (AGENT_FILE, PROVIDERS_DOC):
            lowered = read(doc).lower()
            self.assertIn("chatgpt", lowered, f"{doc.name} should address ChatGPT subscriptions")
            self.assertIn("subscription", lowered)
            self.assertTrue("not api access" in lowered or "not programmatic" in lowered
                            or "does not include" in lowered,
                            f"{doc.name} must state a subscription is not API access")


class TestSecretHygieneInOnboardingDocs(unittest.TestCase):
    """No real-looking secret, and no instruction to paste one, in public files."""

    ONBOARDING_FILES = (AGENT_FILE, README, PROVIDERS_DOC, ENV_EXAMPLE)

    # A plausible live key: a provider prefix followed by a long opaque token. The
    # `.env.example` placeholder (`sk-or-v1-...`) is short and dotted, so it does
    # not match.
    SECRET_LIKE = re.compile(r"\b(?:sk|sk-or-v1|sk-ant|xai)-[A-Za-z0-9_-]{16,}", re.IGNORECASE)

    def test_no_secret_like_strings(self):
        offenders = []
        for p in self.ONBOARDING_FILES:
            for i, line in enumerate(read(p).splitlines(), 1):
                for m in self.SECRET_LIKE.finditer(line):
                    offenders.append(f"{p.name}:{i}: {m.group(0)[:12]}…")
        self.assertEqual(offenders, [],
                         "possible real-looking secret in onboarding docs:\n" + "\n".join(offenders))

    def test_placeholder_style_is_used(self):
        self.assertIn("your_key_here", read(AGENT_FILE),
                      "AGENT_START_HERE.txt should use a placeholder in key examples")

    def test_docs_never_ask_for_a_key_in_chat(self):
        """The bootstrap file must forbid, not request, pasting a key into chat."""
        text = read(AGENT_FILE)
        self.assertIn("Do not send me the key", text,
                      "AGENT_START_HERE.txt must instruct the agent to refuse the key")
        lowered = text.lower()
        for bad in ("paste your api key into this chat", "paste your key here",
                    "send me your api key", "share your api key with me"):
            self.assertNotIn(bad, lowered, f"AGENT_START_HERE.txt must not contain: {bad}")

    def test_no_developer_local_path(self):
        """Mirrors tests/test_no_dev_paths.py, which does not scan a root .txt."""
        win = re.compile(r"C:\\Users\\([A-Za-z0-9_.-]+)", re.IGNORECASE)
        posix = re.compile(r"/(?:Users|home)/(?!<)([A-Za-z0-9_.-]+)")
        placeholders = {"dev", "you", "user", "me", "name", "runner", "username", "path"}
        offenders = []
        for i, line in enumerate(read(AGENT_FILE).splitlines(), 1):
            for pattern in (win, posix):
                for m in pattern.finditer(line):
                    if m.group(1).lower() not in placeholders:
                        offenders.append(f"AGENT_START_HERE.txt:{i}: {line.strip()}")
        self.assertEqual(offenders, [],
                         "developer-local path(s) found:\n" + "\n".join(offenders))

    def test_never_commit_warnings_present(self):
        for doc in (AGENT_FILE, PROVIDERS_DOC):
            text = read(doc)
            self.assertIn(".env", text)
            lowered = text.lower()
            self.assertTrue("never commit" in lowered or "not commit" in lowered
                            or "gitignore" in lowered,
                            f"{doc.name} must warn against committing .env/.council/")


class TestDocumentedCommandsExist(unittest.TestCase):
    """Documented CLI commands must be real subcommands, not invented aliases."""

    def test_documented_subcommands_are_registered(self):
        cli = read(REPO_ROOT / "backend" / "cli.py")
        for cmd in ("doctor", "review", "extract", "diff", "status", "presets",
                    "models", "last", "project", "init-agent", "guide"):
            self.assertIn(f'"{cmd}"', cli, f"'{cmd}' is documented but not registered in cli.py")

    def test_doctor_offline_flag_exists(self):
        self.assertIn("--offline", read(REPO_ROOT / "backend" / "cli.py"),
                      "docs document `doctor --offline`")

    def test_premium_requires_explicit_flag(self):
        """The docs promise premium is gated; keep the flag real."""
        cli = read(REPO_ROOT / "backend" / "cli.py")
        self.assertIn("--allow-premium", cli)
        for doc in (AGENT_FILE, PROVIDERS_DOC):
            self.assertIn("--allow-premium", read(doc),
                          f"{doc.name} should document the premium guard flag")

    def test_first_run_example_plan_exists(self):
        """The README/bootstrap first-run command points at a committed example."""
        example = REPO_ROOT / "examples" / "plans" / "feature-plan.md"
        self.assertTrue(example.is_file(), "the documented first-run example plan must exist")
        for doc in (AGENT_FILE, README):
            self.assertIn("examples/plans/feature-plan.md", read(doc),
                          f"{doc.name} should show the first review on the example plan")

    def test_first_run_is_not_premium(self):
        """A first run must never be documented as premium."""
        for doc in (AGENT_FILE, README):
            text = read(doc)
            self.assertNotIn("--preset premium --file examples/", text,
                             f"{doc.name} must not lead a first run with premium")


if __name__ == "__main__":
    unittest.main()
