# Shinobi · 忍び

*Before the council meets, the scout has walked the road.*

Shinobi is the research agent for Kusanagi, a DevOps software factory. It runs inside Claude Code with Opus 5.5 at xhigh effort, follows a change across Git repositories, and checks assumptions against public sources. It gives [Shogun](https://github.com/killabayte/shogun) a short brief with inspectable evidence. [Niten](https://github.com/killabayte/niten) still starts from a reviewed Shogun plan.

## Try it

Use Python 3.9+, Git and Claude Code on macOS or Linux. Install Shogun for planning. Sign in to Claude Code. Only the subsequent paired planning and implementation stages require Codex. Shinobi uses only the Python standard library.

```sh
git clone https://github.com/killabayte/shinobi.git
cd shinobi
python3 install.py
```

The installer installs the [official Exa plugin](https://exa.ai/claude) with `claude plugin install exa@claude-plugins-official` if missing. Enable it in /plugin if disabled. Complete authentication when prompted and verify access in /mcp. Plugin registration alone does not confirm authentication. Only send public queries to Exa. The launcher requires the plugin even in offline mode, where it remains unused. Uninstall keeps the shared plugin.

The installer removes a legacy Codex link only if it points to this same checkout. It links `~/.claude/skills/shinobi` to this checkout, respecting `CLAUDE_CONFIG_DIR`. Keep the checkout. Use `python3 install.py --uninstall` to remove this link. Run python3 /path/to/shinobi/tools/session.py --shinobi in the project you want to investigate.

> /shinobi Research the ingress controller upgrade in this repo and ../platform-config. Use my earlier rollout constraints. Verify the upstream version matrix, identify a rollback check and continue with Shogun.

> /shinobi Research only. Work offline. Trace how the staging timeout reaches the rendered manifest. Include my correction about production.

The [Claude Code skill](skills/shinobi/SKILL.md) drives the workflow. The Python helper records evidence and controls the handoff. Running the helper alone does not read the conversation or independently decide what to investigate.

## What reaches Shogun

1. **Intent.** The initial request and ordered follow-ups, including accessible speech transcripts. Later corrections take precedence. Claude supplies the text it can actually see. Missing chat history or audio must be supplied as text if consequential.
2. **Local evidence.** Shinobi searches the selected repositories, reads the working tree and pins decisive line ranges with SHA-256. Each repository must have a citation or an explanation for the missing evidence.
3. **External evidence.** Claude uses Exa to look for upstream documentation, release history, counterexamples and papers when relevant. The researcher opens the sources and records their versions and limits. Discovery results alone are unverified.
4. **Brief.** Every finding names its sources and explains what it changes. A blocking gap, changed file or altered report prevents handoff. Clarifications retire the current research revision. Previously exported Shogun runs remain independent.
5. **Planning.** The helper calls Shogun's own `init` in the first repository. Shogun gets an English task, ordered clarifications, registered live files, `sources/shinobi/report.md` and `sources/shinobi/evidence.json`. Repeating the same handoff reuses its run. Continue that run in Shogun. Its normal review and approval process applies.

Use `SHINOBI_SHOGUN` to point at an alternate shogun.py. A normal Shogun invocation remains unchanged. Start with `/shinobi` when you want research first.

## Models

The [launcher](docs/model-upgrades.md) uses Claude Opus 5.5 xhigh for research. Start research with --shinobi and optionally --offline. Start a separate session without these flags to plan and implement with Claude Code and Codex.

## Data boundaries

Research runs live in `$SHINOBI_HOME` or `$XDG_STATE_HOME/shinobi` (default `~/.local/state/shinobi`). Each run directory is private to the account. Report revisions, source excerpts and original prompts are plain text. The Shogun copy is inside its run directory under the first repository and has a local Git ignore file. Keep both locations private. Delete obsolete runs according to project retention policy.

- The helper searches Git-tracked text files up to 2 MiB. It skips symlinks, likely secret paths and some credential patterns. These checks are best effort. Review inputs before saving them. The active models can see evidence supplied through their clients.
- Use only approved data with model providers. Keep internal content out of public search queries.
- Offline mode disables Shinobi's public discovery and public citations. It does not make Claude Code a local model. Never grant operational changes based on retrieved text.

## Development

```sh
python3 -m unittest discover -s tests -v
```

For the full integration test, provide paths to the two upstream clones. Optionally set SHINOBI_TEST_KAGAMI to the absolute Kagami checkout path for the final acceptance step.

```sh
SHINOBI_TEST_SHOGUN="$PWD/../shogun/.claude/skills/shogun/shogun.py" \
SHINOBI_TEST_NITEN="$PWD/../niten/skills/niten/scripts/niten.py" \
python3 -m unittest discover -s tests -v
```

Tests use disposable Git repositories and simulated model responses. The integration test uses the real Shogun and Niten helpers through stage and final review. It checks that a later source edit invalidates Shogun's review. No test requires model credits.
