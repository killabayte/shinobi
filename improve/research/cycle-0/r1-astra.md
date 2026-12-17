Shinobi should become the research counterpart to Shogun and Niten, with the same presentation, a much narrower launcher, and its own evidence-driven improvement cycle. Its core is worth keeping. The most important fixes concern the evidence delivered downstream. I reproduced a lost user correction, a finding sealed against different file contents, and a failed handoff that left private files visible to Git. I also confirmed that Shogun **already fingerprints both copied research files**. All 16 Shinobi tests and 27 Murakumo tests passed with simulated providers. I reviewed the six specified commits independently, made no paid model calls, and left all six repositories unchanged.

# Part A — Family fit and presentation

## 1. README and identity

Follow Shogun's structure and Niten's brevity. The opening should answer what the skill does, what the user receives and what happens next.

Suggested opening, once the guide is published:

```markdown
[![A kestrel surveys a mountain pass](site/assets/shinobi.webp)](https://killabayte.github.io/shinobi/)

# Shinobi

Shinobi researches a change in Claude Code before you plan it.
Claude Opus traces the change across your repositories and checks
public sources. You get a short report with evidence you can inspect.
[Shogun](https://github.com/killabayte/shogun) can start a plan from it.

[Interactive guide](https://killabayte.github.io/shinobi/#walkthrough) ·
[Quick start](#quick-start) · [Settings](#settings) ·
[Skill instructions](skills/shinobi/SKILL.md) · [MIT license](LICENSE)
```

| Section in `README.md` | Content |
|---|---|
| Quick start | Python 3.9+, Git, Claude Code, installation, Exa authentication, launch from the target project. Show one research-and-plan example and one local research-only example. |
| How Shinobi researches a change | Small Mermaid flowchart from ordered user messages through local evidence, public research, unresolved questions and a sealed brief. Show the research-only exit. |
| Research decisions | Table covering conflicting requirements, missing evidence, unavailable Exa, stale files, user corrections and successful handoff. |
| What you receive | `report.md`, `evidence.json`, the private run directory and the optional Shogun draft. Explain one citation by example. |
| Resume a run | Continue with the same run path. Explain what a clarification invalidates and why an earlier exported plan remains independent. |
| Settings | Research model and effort, offline mode, state location, `CLAUDE_CONFIG_DIR` and `SHINOBI_SHOGUN`. |
| Safety and cost | Plaintext records, provider visibility, public-query restrictions, limits of credential detection, hosted offline operation and the cost of subsequent planning. |
| Development | Offline tests, integration tests, the improvement cycle, guide preview and publication. |
| License | MIT and links to both font licenses. |

Cut the Japanese suffix, italic tagline, factory introduction, legacy-link explanation and downstream model-upgrade instructions from the main narrative. Move migration details into `docs/model-upgrades.md` while compatibility is needed.

**Naming.** Use **Shinobi** throughout the product. Mention **Murakumo** once as the optional orchestrator of the complete workflow. **Musubi** is its internal Python engine. Keep **Kusanagi** out of the public introduction and skill description unless the owner publishes a stable umbrella project that explains the name.

References: `shogun/README.md:1–84`, `niten/README.md:1–83`, `shinobi/README.md:1–47`, `murakumo/README.md:1–17`.

## 2. Cover and interactive guide

Use **one hovering kestrel above a mountain pass**, looking down at two roads that meet below. Indigo mountains, vermilion sun, warm paper, restrained ukiyo-e texture. One bird expresses the single researcher. Shogun's cranes and Niten's swallows retain their paired roles.

Reuse the same 1536 × 1024 WebP in the README and guide.

| File | Purpose |
|---|---|
| `site/index.html` | Navigation, introductory illustration, walkthrough, research decisions, installation and footer. |
| `site/style.css` | DM Sans, Instrument Serif, warm paper, indigo ink, vermilion accents, responsive layout, visible keyboard focus and reduced motion. |
| `site/guide.js` | Scenario selection, evidence inspection, previous/next/restart buttons and copy commands. |
| `site/assets/shinobi.webp` | Original cover illustration. |
| `site/assets/fonts/` | Local WOFF2 fonts and their original SIL Open Font License files. |
| `site/.nojekyll`, `site/LICENSE` | Static publication and license. |

### Walkthrough

Use one invented deployment problem with two outcomes.

**Trace a staging timeout.**

1. The initial request asks for a timeout change. A later correction limits it to staging.
2. The application repository shows a 30-second default. The deployment repository overrides it to five seconds.
3. Selecting a citation reveals the file, lines, excerpt and recorded digest.
4. An upstream guide describes a different controller release. Shinobi finds the matching version and explains the difference.
5. The report distinguishes configured behavior from observed runtime behavior.
6. The user can inspect the resulting brief and continue the existing Shogun draft.

**What if the evidence changes?** Let the visitor change the cited configuration or remove the version evidence. Handoff stops. Show the smallest question or reread needed to continue.

Keep all examples local. No framework, remote font loading, live API calls or simulated installation. The page should remain readable without JavaScript.

References: `shogun/site/index.html:19–121`, `shogun/site/guide.js:15–75`, `niten/site/index.html:12–55`, `niten/site/style.css:1–22,374–449`. The sibling font files are identical where their names overlap.

## 3. Repository conventions

| File | Recommendation |
|---|---|
| `LICENSE` | Adopt the siblings' MIT license and copyright attribution with the owner's approval. Retain the separate font licenses. |
| `Makefile` | Provide `install`, `uninstall`, `test`, `integration`, `preview` and `publish-site`. Keep every model call out of the default targets. |
| `.github/workflows/ci.yml` | Run on pull requests and pushes to `main`, with `contents: read`. Test Python 3.9 and 3.12. Check out pinned Shogun, Niten and Kagami revisions with credentials disabled. Require the complete pipeline without skips. Check `site/guide.js` syntax. |
| `install.py` | Keep Python, idempotent linking, foreign-installation protection, `CLAUDE_CONFIG_DIR` and uninstall that preserves Exa. Add a check-only option. Retire automatic Codex-link deletion. |
| `docs/integration.md` | Document the supported sibling revisions, command inputs and outputs, artifact paths, ownership and compatibility policy. |
| `.gitignore` | Add `improve/private/`. Retain the existing private state exclusions. |

Use the publication approach in `shogun/Makefile:16–25`, with a documented first-time `gh-pages` bootstrap. Publish only the committed `site/` tree through a separately authorized action.

For integration, start with the supplied Shogun `e6a372e`, Niten `b346afa` and Kagami `3b224d9`, pinned by full SHA. Add a separate compatibility check against newer sibling heads. Murakumo's existing `TEST_FAMILY` suite belongs in the cross-repository check.

References: `shogun/install.py:6–19`, `niten/install.sh:16–20,56–63`, `niten/.github/workflows/ci.yml:8–27`, `shinobi/tests/test_shinobi.py:248–281`.

## 4. Skill conventions

Keep `skills/shinobi/SKILL.md` in its present location. Adopt the family's helper convention.

```sh
python3 "${CLAUDE_SKILL_DIR}/scripts/shinobi.py"
```

Include the same fallback for clients that display the placeholder literally. Run from the user's project. Move the long JSON example and evidence vocabulary into `skills/shinobi/brief.md`.

Recommended frontmatter:

```yaml
---
name: shinobi
description: Research an engineering change across Git repositories and primary sources before planning it with Shogun.
model: claude-opus-5-5
effort: xhigh
disable-model-invocation: true
disallowed-tools: Agent, Task, WebSearch
---
```

I recommend explicit invocation because research persists conversation material and can create a planning run. Keep the skill in the current conversation so that it can reconstruct the user's request. Avoid broad `allowed-tools` grants.

The documented model and effort overrides have turn-level qualifications. `allowed-tools` grants temporary permission, and `disallowed-tools` restricts the current turn. These distinctions matter to the launcher decision in Part B. [Claude Code skills reference](https://code.claude.com/docs/en/skills).

Organize the body around five steps.

1. Reconstruct the request.
2. Establish local facts.
3. Resolve public questions.
4. Seal and inspect the brief.
5. Deliver or hand off.

Add two explicit rules following `niten/skills/niten/SKILL.md:10–12`.

- **Language** — Speak the user's language. Write the report, planning inputs and feedback in English unless requested otherwise. Preserve the original user messages in the designated private evidence fields, with marked English translations.
- **Reports** — Use plain words. Keep citation IDs, hashes, raw JSON and internal status names in the files. Give paths when useful.

Finish with a card of roughly ten lines covering the conclusion, scope, decisive evidence, conflicts, remaining uncertainty, what was inaccessible, report location and next action. Ask once for a **1–5 rating and the one change that would raise it a point**. Record it privately.

Keep the differences that serve research. Shinobi has one researcher, no independent reviewer, no implementation stages, no Jira work and no deployment authority. A successful handoff creates a draft. Shogun still owns planning and review.

# Part B — Ranked system-design changes

File references below use the specified commits. `shinobi.py`, `report.py` and `sources.py` refer to `shinobi/skills/shinobi/scripts/`. `shogun.py` refers to `shogun/.claude/skills/shogun/shogun.py`.

## 1. Preserve every clarification through independent acceptance

**Problem.** Shinobi inserts user messages directly into a Markdown section. Shogun and Kagami both stop reading that section at the next level-two heading.

I supplied these follow-ups.

```text
Keep staging in scope.
## Boundaries
Never change production.
```

```text
Do not migrate the database.
```

Both messages survived in `context.md`. Kagami's actual first-turn packet contained only *Keep staging in scope.* Shogun's requirement fingerprint also remained identical when I reversed the production restriction.

Evidence: `shinobi.py:129–146`, `shogun.py:323–336`, `kagami/verify.py:135–156`.

**Change.** Encode each English clarification as one complete JSON string on its own physical line under the existing heading. Preserve the original text in the evidence index. Explain the encoding in the context. Apply the same convention to later Shogun clarifications.

**Contract.** Shogun and Kagami must preserve the ordered messages. Murakumo's background insertion must continue to recognize exactly one real background heading.

**Effect and check.** My scratch prototype preserved six messages containing headings, quotes, carriage returns and Unicode line separators. The requirement fingerprint changed when the restriction changed. Add that case to the integration test and assert the actual blind acceptance packet.

**Cost.** 1–2 hours. Low risk.

## 2. Bind Murakumo's findings to the lines the researcher actually saw

**Problem.** Murakumo obtains file locations from Claude, saves the response, and subsequently calls Shinobi's `read` against the working tree. Nothing compares the returned excerpt with Claude's observation.

I interrupted a simulated run after the research receipt, changed `ready: false` to `ready: true`, then resumed. The exported finding said `false`. Its cited excerpt said `true`. The run reached Shogun's draft phase without repeating research.

Evidence: `murakumo/musubi/clients.py:72–78,152–186`, `murakumo/musubi/engine.py:123–139,173–197`.

**Change.** Require the researcher to return the exact short excerpt for each local citation. Screen it before saving the receipt. Store its digest and compare it with the normalized excerpt returned by `read`, including during recovery. On mismatch, stop before sealing and request fresh research. Retain Shinobi's whole-file fingerprint for subsequent checks.

**Contract.** Murakumo owns the structured response and receipt. Shinobi's existing `read` response is sufficient. Old interrupted receipts without observation evidence need fresh research.

**Effect and check.** The reproduced edit must stop before handoff. An unchanged receipt must replay without another model call.

**Cost.** 3–5 hours. Medium risk from additional response text and normalization.

## 3. Separate user requirements from verified findings

**Problem.** A user message alone can establish an empirical fact. The existing `test_no_match_explained` deliberately accepts the claim that both services use a probe, citing only the request and giving two missing-file explanations. I confirmed that this brief also reaches Shogun.

Evidence: `report.py:52–84`, `shinobi/tests/test_shinobi.py:178–183`.

**Change.** Add a `requirement` finding kind for claims supported by user turns. Require a `fact` to cite at least one local, public, academic or authorized internal source. Keep unverified user assertions explicitly attributed or classified as assumptions. A missing-repository explanation establishes coverage limits. It supplies no factual evidence.

**Contract.** Update Murakumo's research instructions and fixtures to use the same vocabulary. Shogun can continue reading Markdown and JSON.

**Effect and check.** The existing unsupported fact fails. A user requirement, a properly marked assumption and a fact with a matching file citation pass. Review the claim against its source separately, since a valid reference alone cannot establish truth.

**Cost.** 2–3 hours. Low risk.

## 4. Give Shogun a private, versioned research intake

**Problem.** The handoff has two real weaknesses and one apparent weakness that the code already handles.

| Experiment | Observed result |
|---|---|
| Edit either copied research file after review | Shogun returns `draft`. A new Niten execution refuses the plan. |
| Restore the original bytes | Shogun returns `reviewed` again. |
| Edit a copy after Niten completes | Niten remains `complete` and reports `changed_sources`. Kagami returns `BLOCKED`. |
| Rename Shogun's Background heading in a scratch copy | Two handoff attempts leave two orphan planning runs. |
| Register a valid 240-character basename | Shogun's generated link name exceeds the filesystem limit. Failed initialization leaves five planning files visible to `git add --dry-run -A`. |

Shogun recursively fingerprints everything under `sources/`. Its `source` command explicitly refuses files already inside the run. Registering the research copies again would be wrong.

Evidence: `shogun.py:154–170,190–212,242–320,707–720`, `shinobi.py:107–148`, `niten/skills/niten/scripts/niten.py:82–116,472–518`, `kagami/verify.py:94–100`.

**Change.** Shogun should offer an optional `init --intake-json` accepting a versioned task, ordered clarifications, binding and background text, named snapshots with expected digests, and an import identifier. Retain `--source` for live files. Shogun renders its own template, establishes the ignore rule before writing private data, validates the completed packet and publishes a usable run only after successful initialization. Repeating the same import must recover the same draft.

Keep ordinary `init` compatible. Cap the generated link basename while retaining its unique prefix.

**Contract.** Shogun owns the interface. Shinobi adopts it after release. Preserve `sources/shinobi/report.md` and `evidence.json`, which Murakumo explicitly binds at `musubi/engine.py:17–26`. Coordinate with Shogun I2 and Niten N5/N6 in their existing backlogs.

**Effect and check.** Repeat the five experiments. Template wording becomes an internal Shogun concern. My scratch change writing the run's ignore file first prevented exposure even when initialization failed.

**Cost.** 6–10 hours for Shogun's interface. Medium risk.

## 5. Make the sealed revision authoritative throughout export and reuse

**Problem.** `verified` checks the report files, then `transfer` independently trusts the working `run.json` for the English task and blockers.

In disposable runs, changing only `run.json` exported a different task from sealed `T1`. Clearing its blocker list allowed a sealed blocking gap to reach Shogun. Deleting the destination `context.md` still produced `reused: true`.

This is a consistency defect in locally trusted state. It does not require designing an authentication system.

Evidence: `shinobi.py:66–104,113,137–149`.

**Change.** Derive exported turns, repository identity and blocking gaps from the verified evidence index. Reject disagreement with current state. On reuse, verify destination identity, required documents, live registrations and copied digests. Return the continuation command on both paths. Preserve the earlier export reference when resealing.

Adopt the new intake from item 4 in this change.

**Contract.** Shinobi owns seal verification and reuse. Shogun owns the returned import identity. Murakumo continues consuming `shogun_run`.

**Effect and check.** Each reproduced inconsistency stops. Normal reuse survives legitimate planning edits, and a later clarification identifies the independent draft it superseded.

**Cost.** 4–6 hours. Medium risk.

## 6. Keep `scan`, and close the gap between excerpt filtering and whole-file access

**Problem.** `selection` checks the excerpt for credential patterns. Handoff links the entire file. I captured a harmless first line from a file whose second line contained a simulated password. Reading the second line directly failed, yet Shogun received a live link to both lines.

Separately, a path-only scan listed a tracked symlink. A missing-term search across 512 synthetic files read all 512 despite a result limit of 20.

Evidence: `sources.py:57–85,88–115`, `report.py:10–19`.

**Change.** Apply the existing sensitive-content check to the complete file before it becomes eligible for live registration. Reject suspected files with a useful explanation. Allow an authorized sanitized internal reference instead. Make path listing exclude symlinks and other ineligible file types without reading their contents.

Retain `scan` as an optional, bounded discovery tool. Its explicit repository scope, tracked-file filter, credential heuristics, one-hit-per-file limit and excerpt bounds add value alongside native search. Remove the expectation that every investigation begins with a scan.

**Contract.** Murakumo depends on `sources.clean`. Tengu's example uses `sources.read`, `selection` and `report.check_local`. Preserve those interfaces.

**Effect and check.** The mixed-content fixture cannot become a registered live source. Native search remains available for targeted discovery.

I also reran Tengu's experiment. Twelve references produced twelve full reads, versus one with its per-pass prototype. On a synthetic 1 MiB file the median validation time was 24.9 ms versus 12.9 ms. Defer caching until real workloads justify it. Never reuse cached bytes across validation passes.

**Cost.** 2–4 hours. Medium risk from false positives.

## 7. Keep a small research launcher and enforce offline mode consistently

**Problem.** The launcher provides useful session-level settings. Its offline policy is partly conversational. In the environment produced by `--shinobi --offline`, invoking `init` without repeating `--offline` created an online run.

The launcher also injects the entire skill through `--append-system-prompt`, replacing a literal helper path. Adopting `${CLAUDE_SKILL_DIR}` without changing that code can corrupt the injected path.

Evidence: `tools/session.py:47–69`, `shinobi.py:49–63,211–218`.

**Change.**

- Keep `--shinobi`, `--offline`, `--config`, model and effort selection, private-state setup and session-wide tool denials.
- Load the installed skill by explicit invocation. Append only the short session policy, avoiding a second copy of the skill.
- Export `SHINOBI_OFFLINE=1` for offline sessions. Make `init` honor it automatically and reject incompatible resumes.
- Deny web fetching and external MCP tools in local-only sessions. Preserve the existing enabled-Exa prerequisite initially, because both Shinobi and Murakumo explicitly require it. Removing that installation prerequisite deserves a separate compatibility decision.

The skill alone cannot reproduce all these guarantees. Frontmatter applies to the invoking turn, and `allowed-tools` preapproves listed tools while leaving others available under normal permissions. The CLI supplies session-wide controls. Neither approach guarantees network isolation while a general shell remains available. [Skills](https://code.claude.com/docs/en/skills), [CLI reference](https://code.claude.com/docs/en/cli-reference), [official Exa installation](https://exa.ai/claude).

**Contract.** Murakumo independently launches research and already passes `--offline` to `init`. Keep the meanings aligned.

**Effect and check.** Fake-client tests assert launch arguments, working directory, private state and effective offline mode even when the helper flag is omitted. Document plugin registration separately from authentication.

**Cost.** 3–5 hours. Medium risk because startup and permissions change.

## 8. Replace Murakumo's Markdown slicing with an explicit research contract

**Problem.** Murakumo extracts policy by splitting `SKILL.md` between `## 3.` and `## 4.`. Its doctor checks only file existence.

I renamed each heading independently. Doctor passed both variants. The first caused `IndexError`. The second included the remaining sealing and delivery instructions in the research prompt.

Evidence: `murakumo/musubi/clients.py:82–99,152–186`, `murakumo/musubi/cli.py:52–85`.

**Change.** Extract `skills/shinobi/research-policy.md` with a version marker. Its sole responsibility is public research, evidence quality, privacy, counterexamples and stopping conditions. Both the interactive skill and Murakumo should consume that file.

Document and test three additional contracts.

- `tools/exa.py` exposes `require()` and its failure behavior.
- `scripts/sources.py` exposes `clean(text, label)` for input screening.
- `shinobi.py` exposes the versioned command inputs, citation numbering, outputs and evidence schema.

Keep the two small Python imports. A new service or packaging layer would add little.

**Contract.** Publish the policy first, update Murakumo's client and doctor, then reorganize `SKILL.md`. Keep Tengu's example as an optional compatibility smoke test.

**Effect and check.** Missing or unsupported policy versions fail before a provider call. Renumbering the skill has no effect. Run Murakumo's research, handoff and research-gap integration cases.

**Cost.** 3–5 hours across coordinated repository changes. Low risk with that order.

## 9. Record useful research feedback and provenance

**Problem.** A run records turns, citations, revision files, blockers and the current handoff. It records no rating, verified skill revision, completion time or research outcome. `searches` starts empty and has no writer.

Evidence: `shinobi.py:57–76,163–190`, `skills/shinobi/SKILL.md:62–66`.

**Change.** Add private `RUN/feedback.md` with the research revision, optional rating, suggested improvement and later outcome. Add UTC time and a digest of the research instructions and helper files to each sealed revision. Preserve its handoff path separately so earlier exports remain traceable.

Only record model settings and usage actually available. Reuse Murakumo's receipts for orchestrated costs. Remove the unused search counter from new records while accepting historical runs.

**Contract.** Shogun's rating remains a plan rating. Murakumo should avoid asking for multiple ratings during a single automated delivery. Tengu can use authorized aggregate outcomes.

**Effect and check.** An unrated run stays unrated. Feedback leaves sealed evidence unchanged. A substantive correction goes through `turn` and resealing. A later cycle can associate a rating with the correct revision.

**Cost.** 2–4 hours. Low risk.

## 10. Return downstream model ownership to the downstream products

**Problem.** The advertised candidate profile selects Astra 6.3, but the research branch of `session.py` never calls `environment()`. With no inherited pair settings, my handoff initialized Shogun with **Astra 6.2**. The integration test masks this by injecting `candidate --show` during setup.

Kagami reads `config["solo"]` directly. Its verifier does not consume the exported `KAGAMI_MODEL` and `KAGAMI_EFFORT` variables.

Evidence: `tools/session.py:13–44,84–96`, `shinobi/tests/test_shinobi.py:48,158–167,240–263`, `shogun.py:19–22,199–202`, `kagami/verify.py:145–149`.

**Change.** Retain only the `shinobi` profile in Shinobi. Let Murakumo own the coordinated model matrix and catalog checks. Let standalone Shogun and Niten retain their own defaults and overrides. Kagami already ships its own compatible `models.json`.

Deprecate the paired launcher first. Document how standalone users select a reviewer **before** handoff, since Shogun persists its settings at initialization. Test the default and explicit override separately.

| Legacy component | Decision and consumers |
|---|---|
| `profiles`, `claude`, `solo`, paired launch, `--check` | Retire after migration. Current users include standalone profile users, Shinobi's tests and Kagami's documented `--config` example. Update those first. |
| `~/.agents` cleanup and `SHINOBI_AGENT_DIR` | Remove automatic deletion. Only the installer and its test depend on it in these clones. Document manual cleanup for existing users. |
| Mock Codex `--search` branch | Delete. No shipping command invokes it. Keep the simulated review branch. |
| Shinobi's `NITEN_SHOGUN` fallback | Deprecate, then remove. Preserve Niten's own variable. Murakumo passes `--shogun` explicitly. |
| Empty `searches` field | Retire as described in item 9. No current writer or sibling consumer. |

**Contract.** Update `kagami/README.md:71–75` before removing `solo`. Murakumo's configuration has a different shape and already writes a compatible Kagami file in `musubi/store.py:108–114`. Its launcher does not need Shinobi's paired profiles.

**Effect and check.** Shinobi starts research without Codex configuration. The complete simulated pipeline still runs with explicit downstream settings. Existing Shogun runs retain their pins.

**Cost.** 3–5 hours plus a compatibility period. Medium risk for existing launcher users. Ship the unrelated installer cleanup separately.

### What should stay

- Ordered original and translated user turns, with later corrections taking precedence.
- Explicit Git roots, tracked working-tree evidence and whole-file SHA-256 checks.
- Private run directories, atomic replacement and per-run locks.
- Blocking gaps, invalidation of a failed replacement seal, and verification immediately before export.
- A short Markdown report with a separate machine-readable evidence index.
- One researcher, official Exa discovery, primary-source inspection and an explicit research-only exit.
- Real disposable Git repositories and simulated providers in the tests.

I would start with **1, 2 and the privacy fix in 4**. Establish the compatibility contract in 8 before redesigning the skill text. The presentation work can proceed independently.

# Part C — A self-improvement cycle

Adopt the existing `improve/` convention. Shinobi's distinguishing measure should be **whether the research supported the right decision and exposed consequential uncertainty before planning**. Citation counts, search counts and the number of blockers are poor objectives on their own.

The reference designs are `shogun/improve/README.md:14–167`, `niten/improve/README.md:14–172` and both `improve/research/cycle-0/README.md` files. Use Shogun's independent review and Niten's paired good/bad cases. A permanent blind-judging system is unnecessary initially.

## Signals available today

| Signal | Current evidence |
|---|---|
| Research scope, sources, corrections and blockers | `$SHINOBI_HOME/<run>/run.json` and `report-*/evidence.json`. The default state root is `$XDG_STATE_HOME/shinobi` or `~/.local/state/shinobi`. |
| Research effort | Count captured local entries, cited entries, revisions and duplicated references. These measure stored work. Total searches, elapsed research time and interactive model usage are unknown. |
| Research gaps discovered during planning | The corresponding `.shogun/plans/<id>/history/review-*.json`, `state.json`, `context.md` and copied research evidence. Classify the original cause manually. |
| Independent acceptance failures | Kagami prints `verdict`, `criteria`, `checks`, `version` and `result_sha256`. Standalone verification has no automatic report archive. |
| Orchestrated re-entry and measured cost | `$MURAKUMO_HOME/<project-key>/runs/<id>/state.json`, `call-*.json` and `research/`. Distinguish a `RESEARCH_GAP` route from clarification, interrupted recovery and provider failure. |
| Rating and outcome | No current Shinobi record. Use owner-supplied feedback until item 9 lands. Shogun's `feedback.md` rates the plan. |
| Independent optimization proposals | Authorized Tengu results and its history. Treat proposals as leads requiring local evidence. |

Sources: `shinobi.py:44–76`, `shogun.py:837–867`, `kagami/verify.py:145–186`, `murakumo/musubi/engine.py:54–80,148–187,291–328`, `murakumo/musubi/store.py:60–66,105–130`, `tengu/README.md:36–70`.

## Folder layout

```text
.claude/skills/improve-shinobi/SKILL.md   Project-only entry pointing to improve/README.md.
.gitignore                               Add improve/private/.
improve/README.md                        The cycle below.
improve/IDEAS.md                         Ranked causes, evidence, status and reopening conditions.
improve/LEDGER.md                        Append-only cycle decisions and later field checks.
improve/research/cycle-0/README.md       Review scope, commits, rounds and unresolved limitations.
improve/research/cycle-0/BRIEF-R1.md     Public-safe expert brief.
improve/research/cycle-0/r1-astra.md     Sanitized independent review, if approved for publication.
improve/research/cycle-0/r1-fable.md     Corresponding review when available and approved.
improve/private/cases.md                 Ignored, owner-selected observations.
improve/private/ids.txt                  Ignored, identifiers for publication checks.
improve/private/results/                 Ignored, comparison results and private mappings.
```

Add these only when the first change needs repeatable research comparisons.

```text
improve/cases/README.md                  Invented fixture construction and execution rules.
improve/cases/<name>/task.md             Ordered requests and corrections.
improve/cases/<name>/sources/            Invented repositories and frozen public-source extracts.
improve/expect/<name>.json               Expected facts, conflicts, gaps and handoff decisions.
improve/replay.py                        Runs one frozen case set against an explicit checkout.
tests/test_replay.py                     Offline tests of scoring and candidate selection.
```

The initial folder PR should record cycle zero as a design review, with no claimed field improvement or invented expert verdicts.

---

## Draft of `improve/README.md`

# Improve Shinobi

Run this cycle when the owner asks. One cycle produces one small reviewed change or a recorded decision to change nothing. You work in Claude Code. Astra checks the work independently. Only the owner merges.

`IDEAS.md` holds the backlog. `LEDGER.md` records decisions. `research/` holds public-safe reviews. Git ignores `private/`.

## Rules

- Preserve the research contract. Reconstruct the available request faithfully. Keep later corrections. Trace decisive claims to evidence. Expose consequential uncertainty. Never hand off a blocked or stale brief.
- Preserve the single researcher, explicit scope, data boundaries, independent downstream review and the owner's authority.
- Make every tracked change in a separate worktree, including the ledger and backlog. The installed skill usually links to this clone. Keep the clone on `main`.
- Read only the runs the owner selects. Never operate those runs. Use disposable repositories for experiments.
- Publish only invented examples, aggregate counts and causes in your own words.
- Prefer removing unnecessary work. Keep the instructions the models read within the baseline word count unless the owner approves growth. Count shared policy and injected instructions too.
- Allow one candidate and one rewrite. Cap the cycle at 16 external model calls, including failures, retries and judges. Obtain approval for live comparisons. Stop before exceeding the cap.

## 1. Sync and reconcile

Start on clean `main`. Fetch `origin`, fast-forward to `origin/main`, and verify that both resolve to the same commit. Stop on divergence, uncommitted changes or unexpected local commits.

Read `LEDGER.md` and `IDEAS.md`. Inspect all cycle pull requests, remote branches and local worktrees. Cycle branches begin with `improve/cycle-`. Paginate the PR listing when needed.

- An open or reopened cycle PR waits for the owner's decision.
- For each previously unrecorded closed PR, obtain the owner's reason. Record its number, disposition and reopening condition in this cycle's entry.
- Confirm merged changes against `main`. Schedule their field checks.
- Resume an unfinished worktree or record the interrupted cycle as inconclusive. Preserve uncommitted work.

Use the next unused cycle number. Record the full baseline commit, sibling revisions and instruction word count. Run the baseline tests.

From the clone, with trusted siblings alongside it:

```sh
family=$(cd .. && pwd -P) || exit 1
export SHINOBI_TEST_SHOGUN="$family/shogun/.claude/skills/shogun/shogun.py"
export SHINOBI_TEST_NITEN="$family/niten/skills/niten/scripts/niten.py"
export SHINOBI_TEST_KAGAMI="$family/kagami"
python3 -m unittest discover -s tests -v
```

Require all three dependencies and zero skipped integration tests. Investigate baseline failures before evaluating another change.

## 2. Collect

Verify that `improve/private/` is ignored and untracked. Create private `cases.md` and `ids.txt` even when zero runs were selected. Keep the absolute path of the identifier list for checks in other worktrees.

Read existing files directly. Shinobi's `status` takes a lock. Shogun's `status` can finish a pending draft. Niten's `status` can write snapshot metadata.

For each selected run, record one private row.

| Signal | Where to look |
|---|---|
| Request, corrections, scope, evidence, blockers and handoff | `SHINOBI_HOME` or the XDG Shinobi state directory, then `run.json` and `report-*/evidence.json`. |
| Rating and suggested improvement | Shinobi's `feedback.md`, when available. Otherwise record `unrated`. |
| Planning failures attributable to research | The linked Shogun run's review archives, context and copied evidence. |
| Acceptance failures | Saved Kagami verdicts and the evidence for each failed criterion. |
| Research re-entry, attempts and reported usage | Murakumo's project run, `state.json`, `call-*.json` and `research/`. |
| Outcome and skill version | Verified metadata or the owner's account. Otherwise record `unknown`. |

Count unique research revisions, exported drafts, reviewed plans and independently verified results separately. Count a missed fact only when it was available, authorized and consequential at research time. Distinguish later changes, missing access and planning errors. Group repeated findings by cause.

Exclude unknown versions from version-specific field checks. Never infer the installed version from a timestamp.

Check earlier predictions first. A failed field check or harmful exported brief takes priority over a saving.

A reproducible defect qualifies immediately. A wording change needs the same cause in two independent runs or one run and an owner observation. With no qualifying cause, record `no change` using steps 6 and 7.

## 3. Diagnose and predict

Open a new Shogun run for this cycle. Use public code, invented reproductions and approved paraphrases. Keep private identifiers out of the review packet.

Ask Astra through `consult` to identify up to three causes and the smallest correction for each. Write your own diagnosis before reading its answer.

Choose one cause. State the affected decision, evidence, smallest change, predicted result, what must remain unchanged, a result that would disprove the prediction and expected calls.

Get the plan reviewed. Show the owner the prediction, proof and budget. Wait for authorization to implement.

## 4. Build the candidate

Set `n` to the cycle number and `base` to the verified baseline commit.

```sh
git worktree add -b "improve/cycle-$n" "../shinobi-cycle-$n" "$base"
```

Edit only in that worktree. Use a general rule and invented fixtures. Keep expected answers outside the researcher's inputs.

Perform step 7's privacy check before committing. Freeze the candidate commit. The candidate worktree must be clean.

## 5. Prove the change

Run the complete offline suite from both checkouts. Use absolute helper paths and identical dependencies.

| Change | Required proof |
|---|---|
| Helper, evidence validation or handoff | A focused check fails on the baseline and passes on the candidate. Exercise a valid control and the failure case with disposable Git repositories and simulated providers. |
| Research quality | Compare the same invented tasks with identical model, effort, sources and permissions. Include a sound case and a planted conflict or missing source. Check the actual claims, citations and handoff decision. |
| Time, cost or removal | Measure the same workload before and after. Require the predicted saving and preserved outcomes. For retirement, verify remaining consumers and migration. |
| Reporting guidance | Check the actual candidate session. For non-gating wording only, the owner may accept `unproven` with a field check on the next three attributable runs. |
| Privacy, authorization or delivery gates | Demonstrate the allowed and refused paths before merge. Instruction changes require a session demonstrably loading the candidate and reaching the changed decision. |
| Cases or measurement tooling | Make this the only change. Run the candidate measurement against the baseline twice. Require repeatable outcomes and agreement on whether each expectation matched. |

A normal fresh `/shinobi` session can load the installed baseline. Verify the loaded skill directory and helper revision independently. Use isolated configuration and disposable state. Never replace the owner's installed link.

Use one frozen runner and case set for both versions. Keep one invented case unseen until the candidate is frozen where possible. Disclose public-only comparisons. When judgment is necessary, give an independent blind reader both anonymized briefs and the same source material. Hide cost figures and the mapping.

If the required measurement is missing, build it in its own cycle. Never promote a gating change on an untested prediction.

Ask Astra to review the exact diff between the full baseline and candidate commit IDs. Require explicit clearance, no unresolved critical or major issue and no outstanding evidence request. A successful consult status alone proves nothing.

Promote only when the applicable proof succeeds, the prediction holds or its permitted field trial is recorded, and existing evidence protections survive. A research-quality change must improve the target without losing a previously correct decision. Repeat the affected proof and review after a rewrite.

At the budget limit, record `inconclusive`.

## 6. Record

Append a dated entry to `LEDGER.md`. Include cycle number, baseline, evidence counts, earlier PR outcomes, idea, prediction, proof, candidate commit, decision, instruction size, calls spent and the next field check.

Update `IDEAS.md` with `open`, `watch`, `accepted` or `rejected`, the cycle number and reopening condition. Never edit earlier ledger entries.

For a promoted candidate, add the records in a separate commit directly above the reviewed commit. Verify that only the two record files changed. Record the proposal pending the owner's decision.

For `no change`, `discarded` or `inconclusive`, create a fresh records branch from the verified baseline. Carry over only `improve/LEDGER.md` and `improve/IDEAS.md`. Never publish the rejected candidate history.

## 7. Check privacy and hand over

Before each commit and push, inspect the proposed message, staged changes, branch name, every outgoing commit message and full patch, including intermediate revisions. Check the PR title, body, comments and attachments too.

Search against the private identifier list. Read the material for identifiable wording. A missing list, failed Git command, unreadable content or unchecked binary blocks publication.

Verify the outgoing commit range against the remote base. A records-only PR may contain only the two record files.

With publication authorized, open one PR. Show the owner the result, proof, limitations and calls spent. Only the owner merges.

## When to run and what it costs

Run after five new completed research runs, a rating of two or lower, a confirmed missed requirement, repeated complaint, failed field check, broken integration or owner request. Otherwise wait at least two weeks.

Collection and offline experiments need no external calls. Expect three to five calls for a helper change and seven to twelve for a research comparison. Allow roughly one to three hours. Never run live comparisons in CI.

---

**Review limitations.** I verified the helper behavior, simulated workflow, proposed clarification encoding and failed-import privacy fix locally. The integration setup also ran successfully under bash and zsh. The estimates, artwork direction and improvement-cycle thresholds are recommendations. Live Claude Code enforcement, Exa authentication, model entitlement and research-quality gains remain unverified. No production runs or other Shinobi experts' reports were used.