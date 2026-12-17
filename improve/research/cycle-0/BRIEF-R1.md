# Shinobi: expert brief, round 1 (independent review, family fit and self-improvement design)

## Context

Shinobi is the owner's open-source Claude Code skill: https://github.com/killabayte/shinobi.
The experts read a clean clone of `main` (commit 5cc49aa, 13 commits, all made on 2026-12-17).
Shinobi researches a change before Shogun plans it. One Claude Code session (Opus 5.5, xhigh)
reconstructs the user's request from the conversation, pins local evidence (`read` stores a line
range with the SHA-256 of the whole file), looks up public sources with the official Exa plugin,
and seals a brief (`report.md` + `evidence.json`). `handoff` then calls Shogun's own `init` in the
first repository and copies the brief into the new Shogun run.

The family, each repository cloned side by side in one parent folder:

| Repository | Commit | Role | How it touches Shinobi |
| --- | --- | --- | --- |
| shogun | e6a372e | Plan: Opus writes, Codex Astra reviews | `handoff` runs `shogun.py init --source ...` and edits the seeded `context.md` headings |
| niten | b346afa | Implement a reviewed plan: Opus builds, Astra reviews each stage | Shinobi's integration test drives it; Shinobi's `models.json` and `tools/session.py` set its reviewer |
| kagami | 3b224d9 | Independent acceptance by one Codex thread | Routes `RESEARCH_GAP` back to Shinobi; its README says it accepts Shinobi's `models.json` |
| murakumo | 219bc21 | Orchestrator (package `musubi/`) for the whole chain | Calls `shinobi.py init/read/seal/handoff`, imports `tools/exa.py` and `scripts/sources.py`, and slices `SKILL.md` between `## 3.` and `## 4.` as the research policy (`musubi/clients.py`) |
| tengu | 9b18387 | Independent periodic reviewer of all five | Lists Shinobi as a target; `examples/shinobi_reads.py` imports `report.py` and `sources.py` |

Shogun and Niten are the mature members. Each went through this same expert exercise on
2026-12-06 and holds the result in `improve/` (`README.md` = the cycle, `IDEAS.md`, `LEDGER.md`,
`research/cycle-0/`) plus a project skill `.claude/skills/improve-<name>/SKILL.md`. Read both
`improve/README.md` files and both `improve/research/cycle-0/README.md` files. Their review rounds
found these traps; avoid them from the start: the promotion rule must fit each kind of proof;
every tracked change goes through a worktree and a pull request; a cycle starts by syncing `main`
and reconciling earlier cycle pull requests; private run content stays out of everything Git or
GitHub publishes; the installed skill is a link to the clone, so a fresh session runs the baseline,
not the candidate; shell snippets must work in zsh and bash.

Shogun and Niten also share a presentation: a README that opens with the cover art linked to a
GitHub Pages guide, then a link bar, a quick start, a short "how it works" section (a mermaid chart
or an illustration), tables for settings and decisions, resume and safety notes, development notes,
and a license line; plain, short sentences; a static guide in `site/` (DM Sans and Instrument Serif,
an indigo and vermilion ukiyo-e illustration, an interactive walkthrough with no framework); an MIT
`LICENSE`; CI in `.github/workflows/`. Shinobi has none of these. Its README uses the style of the
newer repositories (Kagami, Murakumo, Tengu: a Japanese title and an italic tagline) and names
"Kusanagi, a DevOps software factory", a name that Shogun and Niten never use.

Read all of these before you start:
- Shinobi: everything (about 1,100 lines). `python3 -m unittest discover -s tests` passes 15 tests
  and skips the full pipeline; with `SHINOBI_TEST_SHOGUN`, `SHINOBI_TEST_NITEN` and
  `SHINOBI_TEST_KAGAMI` set to the sibling clones, all 16 pass (Python 3.9+).
- Shogun: `README.md`, `.claude/skills/shogun/SKILL.md`, `plan-standard.md`, the `init`, `source`
  and `status` paths of `shogun.py`, `install.py`, `Makefile`, `site/`, `improve/`.
- Niten: `README.md`, `skills/niten/SKILL.md`, `install.sh`, `.github/workflows/ci.yml`, `site/`,
  `improve/`.
- Murakumo: `README.md`, `docs/design.md`, `musubi/clients.py`, `musubi/engine.py` (research and
  handoff), `musubi/cli.py` (`doctor`). Kagami: `README.md`, `verify.py`. Tengu: `README.md`,
  `skills/tengu/SKILL.md`, `examples/shinobi_reads.py`.

The owner's request (translated from Russian): "Study this repository and bring it to the same
design and presentation as Shogun and Niten. Also go fully through its system design and see what
can be improved, what should be finished and what should be removed, so that this skill fully joins
our new interaction system together with Shogun and Niten. Use Fable 5.2 at max effort and Astra 6.3
at max effort in Codex for this." The owner prefers designs that are simple but very effective.

## Your task

Work alone. Do not read other experts' output for Shinobi. Do not change any file in any of the six
repositories. For reproductions, copy what you need into your own scratch folder and use disposable
Git repositories and simulated providers there; make no paid model call. You may use the web and
documentation for current facts about Claude Code skills (frontmatter such as `effort`, `model`,
`allowed-tools`, `disable-model-invocation`; `${CLAUDE_SKILL_DIR}`; `--append-system-prompt`), the
official Exa plugin, `claude -p` and the Codex CLI. Cite what you rely on with a link or a `file:line`.

### Part A: family fit and presentation

List what Shinobi must take over from Shogun and Niten to look and work like a member of the same
family, and what must stay different and why. Cover the README (structure, voice, what to cut), the
`site/` guide (what its walkthrough should show for a research skill), the cover art (a subject that
fits a scout next to Shogun's cranes and Niten's two swallows), `LICENSE`, CI, `Makefile`, the
installer, `SKILL.md` conventions (`${CLAUDE_SKILL_DIR}`, frontmatter, the "Language" and "Reports"
rules, the delivery card and the 1-to-5 rating), and the naming (Kusanagi, Murakumo, Musubi).
Be concrete: give file names and the sections each file should hold.

### Part B: 5 to 10 system-design changes (improve, finish, remove)

Rank them by value to the user: correctness of the evidence that reaches Shogun first, then the
user's time and cost, then fit with the family, then maintainability. For each give:
- **Problem:** what goes wrong today, with evidence (`file:line`, a quote, or a reproduction).
- **Change:** the smallest change that fixes it, concrete enough to become one pull request.
  A removal counts as a change; say who still uses the removed part.
- **Contract:** which sibling (Shogun, Niten, Kagami, Murakumo, Tengu) depends on what you change,
  and the matching change it needs, or "none".
- **Effect and check:** how anyone can tell it worked (a test, a reproduction, an observable result).
- **Cost:** rough size (hours) and risk.

Answer at least these questions, each with a decision and its reason:
1. Shinobi's `tools/session.py` and `models.json` also launch and configure the Shogun and Niten
   pair and Kagami (`profiles`, `solo`), and Murakumo now has its own `models.json`. Which parts
   belong in Shinobi, which belong elsewhere, and what breaks if they move?
2. Does Shinobi need its own launcher at all, or can the skill itself pin model, effort and tool
   limits the way Shogun's and Niten's skills do? What does the launcher guarantee that a skill
   cannot (for example the blocked `Agent`, `Task`, `WebSearch` tools and offline mode)?
3. Is `scan` worth keeping next to Claude Code's own search tools? What does it add (secret
   filtering, bounded output) and what does it cost?
4. Is the handoff into Shogun sound? It edits Shogun's seeded `context.md` by heading text and
   copies `report.md` and `evidence.json` into `sources/shinobi/` without registering them as Shogun
   sources. What happens when someone edits those copies after a review, or when Shogun changes its
   template? Should Shogun offer an interface for this, and which side should own it?
5. Murakumo slices `SKILL.md` between `## 3.` and `## 4.` and imports `tools/exa.py` and
   `scripts/sources.py`. Which of these should become an explicit, tested contract, and how?
6. What is dead or legacy and should go (for example the `~/.agents` link removal in `install.py`,
   the `--search` branch of the mock Codex in `tests/test_shinobi.py`, `NITEN_SHOGUN` as a fallback)?
7. What feedback does a finished Shinobi run leave behind that a later improvement cycle could
   count, and what should it leave (Shogun stores a 1-to-5 rating in `feedback.md`)?

Prefer real defects and gaps over polish. Say plainly what works well and must stay.

### Part C: a self-improvement cycle for Shinobi

Design the folder (adapt Shogun's and Niten's `improve/`, or argue for another shape). Cover the
signals and where each lives today (Shinobi runs under `SHINOBI_HOME`, Shogun findings that a
research gap caused, Kagami `RESEARCH_GAP` verdicts, Murakumo research re-entries, the user's
rating), the proof for each kind of change, the guardrails, the memory, the cadence and the cost.
Give the folder layout (one line per file) and a full draft of the model-facing `improve/README.md`,
at most about 1,500 words. The draft must stand alone.

## Output

Write your report in English, in Markdown. Start with a one-paragraph summary. Then Part A, Part B
and Part C. Keep it as short as the content allows.
