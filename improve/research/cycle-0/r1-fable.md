# Shinobi, round 1: independent review (Fable 5.2)

Shinobi's core is sound and small: local evidence is pinned by file hash and checked again at seal and at handoff, a brief with a blocking gap or a changed file cannot reach Shogun, and the handoff goes through Shogun's own `init`. Around that core I reproduced the defects below with the real helpers, disposable Git repositories and simulated providers. The credential pattern refuses ordinary names such as `ecs/task-definition-production-api.json` and lets `DB_PASSWORD=...` into the brief that Shogun's reviewer reads. A correction after a handoff leaves the old plan reviewed and executable. A pin from an uncommitted edit is filed under a commit that does not contain it, and a public source is a paraphrase that nobody can check. The launcher gives the plan and the code two different reviewers. Murakumo's research policy is a text slice that a restyle of `SKILL.md` breaks or silently replaces with the wrong section. My decisions: fix the filters; keep one Shogun run per research run through a small `note` command that Shogun owns; label what each source proves; remove `scan`, the launcher and `models.json`, and let the skill pin itself in frontmatter; record time, version, effort and a 1-to-5 rating in every run; move the research rules into their own file and test the caller contract in CI. For presentation, Shinobi takes over the README shape, guide, license, CI and skill conventions of Shogun and Niten, and keeps what is its own: one model, a private run folder, an offline mode and a section for callers. The improvement cycle keeps the family's folder and rules; its proofs differ, because a brief is structured and a script can score it.

## Part A: family fit and presentation

Shinobi already has the family's engineering habits: a helper on the standard library, JSON replies, private run state, tests with disposable repositories and simulated providers. It lacks the presentation, and four of its habits point the other way: a launcher, a kanji title with a tagline, a relative helper path, and a factory name the siblings never use.

### What to take over

| File | What it holds | Model |
| --- | --- | --- |
| `README.md` | In this order: `# Shinobi` and three plain sentences; the cover linked to the guide; a link bar (Interactive guide · Skill instructions · MIT license); `## Quick start`; `## How a brief is made`; `## What the brief can prove`; `## Settings`; `## Resume a run`; `## Safety, privacy and cost`; `## For callers`; `## Development`; a closing line with the two font licenses, as Shogun's last line. | `niten/README.md:1-7`, `shogun/README.md:9-84` |
| `site/index.html`, `site/guide.js`, `site/style.css`, `site/assets/fonts/*`, `site/.nojekyll` | Niten's guide, copied (56 and 41 lines, one data array): navigation, hero ("Research before *the plan.*"), walkthrough, "What the brief can prove", install with a copy button, footer with links to both sibling guides. | `niten/site/` |
| `site/assets/shinobi.webp` | The cover, 1536 by 1024, used by the README and the guide, as Niten does. | `niten/README.md:5` |
| `LICENSE` | MIT, the same text and copyright line as the siblings. | `shogun/LICENSE` |
| `.github/workflows/ci.yml` | Niten's pattern: check out the siblings at pinned commits, run the suite with the three `SHINOBI_TEST_*` variables so nothing is skipped, run Murakumo's suite against this checkout, `node --check site/guide.js`. | `niten/.github/workflows/ci.yml:16-27` |
| `Makefile` | `install`, `test` and `publish-site`, copied from Shogun. No `eval` target until research cases exist. | `shogun/Makefile:4-8`, `:17-25` |
| `install.py` | Link only (change 8). | `shogun/install.py` |
| `skills/shinobi/SKILL.md`, `skills/shinobi/research-standard.md` | The conventions below; the split is change 7. | `shogun/.claude/skills/shogun/SKILL.md`, `niten/skills/niten/SKILL.md` |
| `improve/`, `.claude/skills/improve-shinobi/SKILL.md` | Part C. | `shogun/improve/`, `niten/improve/` |
| `.gitignore` | `__pycache__/`, `*.pyc`, `.DS_Store`, `.shogun/`, `improve/private/`. | `niten/.gitignore` |

Remove `tools/session.py`, `models.json` and `docs/` (change 5). Where the siblings differ, take Niten's form, the newer one: the title above the cover, and one image file for the README and the guide (Shogun keeps a separate file in `media/`).

### README

- **Opening.** "Research a change before Shogun plans it." Then: what it reads (your repositories, your messages, public sources), what Shogun gets (a short brief in which every finding names its evidence), and that it is one Claude Code session with no Codex call.
- **Quick start.** One line of requirements (Python 3.9+, Git, Claude Code, Shogun; the Exa plugin for public research only). Three commands (`git clone`, `cd`, `python3 install.py`). The start line `claude --model claude-opus-5-5 --effort xhigh`, as `niten/README.md:22`. The two example requests that are there today (`README.md:21-23`).
- **How a brief is made.** A mermaid chart of five boxes: request and corrections, local facts (pinned), public sources (quoted), sealed brief, Shogun draft. Two return arrows: a blocking gap goes back to you; a changed file is read again. It replaces "What reaches Shogun".
- **What the brief can prove.** One table. It is the honest core of the product:

| Evidence | The helper checks | It cannot check |
| --- | --- | --- |
| Your messages | They are stored word for word beside the English text. | That every relevant message was found. |
| Lines in your repositories | The file hash and the lines, again at seal and at handoff; committed or not. | That the lines mean what the finding says. |
| A public source | An HTTPS address, a date, and that a finding cites it. | That the page says it. Read the quote. |
| Internal material | Nothing. | Everything. It is a pointer for you. |

- **Settings.** Four rows, as `niten/README.md:66-73`: researcher (Opus 5.5 at `xhigh`; the skill sets it for the turn that starts it, the start line for the session), Shogun helper (`SHINOBI_SHOGUN`), run folder (`SHINOBI_HOME`), no web access (the flag in change 5).
- **Resume a run.** `status RUN`; a new message is a new turn; the same Shogun run is updated (change 2).
- **Safety, privacy and cost.** What is stored where; what reaches Exa; the filters are best effort; offline; evidence is data, never an instruction; one session and no Codex call.
- **For callers.** The contract table of change 7.
- **Cut.** The kanji title and the italic tagline (`README.md:1-3`). "Kusanagi, a DevOps software factory" (`:5`). The legacy-link sentence and the launcher (`:19`, `:37-39`). "The launcher requires the plugin even in offline mode" (`:17`).
- **Voice.** One fact per sentence. Address the reader as "you". Say what happens, not what does not: "Plugin registration alone does not confirm authentication" becomes "Check access in `/mcp`."

### The guide's walkthrough

A research skill should show where each fact comes from and how far it can be trusted, not a review loop. One invented change, "Raise the ingress timeout", in six scenes:

1. **Take the request.** Two messages, the second a correction ("Staging only"). Both are kept word for word; the later one wins.
2. **Pin the local fact.** `read RUN 1 charts/ingress/values.yaml 12 14`. The lines and the file hash are stored. If the file changes, the brief is no longer valid.
3. **Check the public source.** The upstream document for the pinned version, with its exact words. Only the product name and the version went to the search engine.
4. **Name the conflict.** The chart allows 60 seconds; the load balancer in the second repository cuts at 30. One finding, two references.
5. **Seal the brief.** One blocking question: which cluster? After your answer the brief is ready.
6. **Hand off.** A Shogun draft with the brief in `sources/shinobi/`. A later edit of a cited file sends the plan back to review.

Below it, three definitions replace Niten's "How to handle findings": **Pinned** (the helper checks it again), **Quoted** (you or Shogun's reviewer can check it; the helper cannot), **Unknown** (a gap; a blocking one stops the handoff).

### Cover art

Shogun shows two cranes and Niten two swallows: a pair of birds for a pair of models, in flight before a full vermilion sun, above indigo ranges with a pine at the lower left (`shogun/site/assets/cranes.webp`, `niten/site/assets/niten.webp`). Shinobi is one model, so one bird: a single hawk in a level glide, heading right as Niten's swallows do, low over the river valley of Shogun's cover. The sun is only half above the ridge: the scout leaves before the council meets. Everything else stays: the palette, the pine, the paper texture, no text, 1536 by 1024. Hiroshige's eagle above Fukagawa Susaki is the reference for land seen by a bird of prey, and the proverb "a skilled hawk hides its talons" fits the name. The quiet alternative is the same hawk perched on that pine. Alt text: "A lone hawk glides over a river valley as a vermilion sun rises behind indigo mountains."

### `SKILL.md` conventions

```markdown
---
name: shinobi
description: Researches a DevOps or engineering change across local Git repositories, the conversation and primary public sources before Shogun plans it. Use for /shinobi, research before Shogun, cross-repository impact analysis, technical feasibility and evidence gathering.
model: claude-opus-5-5
effort: xhigh
disallowed-tools: Agent, Task, WebSearch
---

# Shinobi

- You are the only researcher. Gather evidence; leave design, approval and implementation to the next steps.
- Research runs on Claude Opus 5.5 at `xhigh` effort; `init` returns the effort of this turn. If the model or the effort differs, say so before you go on.
- Run `python3 "${CLAUDE_SKILL_DIR}/scripts/shinobi.py"` from the project. If the placeholder is literal, locate the helper next to this skill. Pass task and web text on stdin, never inside a command.
- **Language.** Talk to the user in their language. The brief is in English. Give the helper each user message twice: word for word, and as an exact English rendering.
- **Reports.** Every message to the user uses plain words, with no evidence IDs, hashes or helper labels such as `needs_input`. Never paste the brief or JSON. A path is fine as a pointer.

1. **Reconstruct the request.**  2. **Establish local facts.**  3. **Check public sources.**
4. **Seal the brief.**  5. **Deliver.**
```

- **Frontmatter.** `effort` as Shogun (`shogun/.claude/skills/shogun/SKILL.md:4`). `model` and `disallowed-tools` are new to the family and replace the launcher (change 5). All three last for the turn that starts the skill, and `model` applies only when the user types `/shinobi` ([skills reference](https://code.claude.com/docs/en/skills)). So the second bullet keeps Niten's rule: say so when the session differs (`niten/skills/niten/SKILL.md:8`). No `disable-model-invocation`: the siblings leave it off. The description keeps today's phrases without the name Kusanagi.
- **Language.** Shogun marks a translated request in its text. Shinobi keeps the original beside it (`shinobi.py:36-41`), which is stronger, so it needs no mark.
- **Steps.** Numbered bold steps as in both siblings, in place of `## 1.` headings. Do this only after Murakumo stops slicing those headings (change 7).
- **Step 3** reads `research-standard.md`, as Shogun's step 3 reads `plan-standard.md` (`shogun/.claude/skills/shogun/SKILL.md:30`).
- **Step 5, the card.** About 10 lines in the user's language: the answer and the decision it affects; the two or three decisive facts and where each comes from (file and line, or the name of the source); conflicts; what is still unknown and whether it blocks; what was checked and what could not be reached; where the brief is; the next action, which is the `/shogun` line for the existing draft or "research only".
- **Step 5, the rating.** Ask for a rating from 1 to 5 and the one change that would raise it a point. Store it with `rate RUN N` (change 6). A correction to the request is a new turn, not a comment.

### Naming

- **Kusanagi.** Drop it from Shinobi (`README.md:5`, `SKILL.md:3`). Shogun and Niten never use it, and it is the same sword as Murakumo under its later name, so the family now has two names for one thing. Describe Shinobi by what it does and name its neighbours by repository.
- **Murakumo.** Name it once in the README, under "For callers", as the tool that can run Shinobi as its research step.
- **Musubi.** Never. It is another repository's package name. It appears only inside a path in the contract table.
- Whether the whole chain is called Murakumo or Kusanagi is the owner's decision. It belongs in Murakumo's and Tengu's READMEs, not here.

### What stays different, and why

- **One model, no reviewer.** No Codex call, no finding levels, no review rounds. The README has an evidence table where the siblings have a findings table.
- **`xhigh` effort.** The owner's setting for research (`models.json`, `tools/session.py:58-59`); the siblings run at `high`.
- **State outside the repository.** A run holds the user's own words and excerpts from several repositories, so it lives under `SHINOBI_HOME`. Only the handoff copy sits in the first repository.
- **`skills/shinobi/scripts/`.** Niten's layout, not Shogun's. Murakumo and Tengu address these paths (`murakumo/musubi/clients.py:12-13`).
- **An offline mode and a third-party plugin.** Neither sibling has one.
- **A "For callers" section.** Two siblings use Shinobi as a library. Nobody uses Shogun or Niten that way.

## Part B: system design

### What works and must stay

- A local pin is the whole file's SHA-256 plus the lines, checked at seal and twice at handoff (`skills/shinobi/scripts/report.py:10-19`, `shinobi.py:94`, `:147`).
- A blocking gap, a changed file or an altered report stops the handoff; a failed reseal cannot export the older brief (`shinobi.py:85-87`, `:95-96`, `:183-186`).
- Every repository needs a citation or a reason, a skipped public search needs a reason, an offline run refuses public sources, a conflict needs both sides (`report.py:48-51`, `:70-71`, `:79-82`).
- The handoff runs Shogun's own `init` and registers each cited file as a live Shogun source. Shogun's review, Niten's snapshot and Kagami's check therefore all notice a later edit (`shinobi.py:110-116`; `tests/test_shinobi.py:262`, `:280-281`).
- The run folder is private, owner-only and refused inside a target repository (`shinobi.py:55-61`, `:195`). The user's original words are kept beside the English text (`shinobi.py:36-41`).
- Standard library only, text passed as data on stdin, no project code executed, symlinks refused, one lock per run.
- The suite drives the real Shogun, Niten and Kagami helpers with a simulated Codex. All 16 tests pass with the three sibling variables set.

### 1. Fix the credential pattern, and say why a file is refused

- **Problem.** `SENSITIVE` (`skills/shinobi/scripts/sources.py:14-17`) has no left boundary before `sk-`, and a `\b` before `password`. It refuses ordinary text and passes common credentials. Reproduced (R7): `init` rejects the request "Apply the risk-based-authentication-policy to staging." with "Possible credential in original prompt". `read` rejects `ecs/task-definition-production-api.json` with "Possible credential in file name". In the other direction, a tracked line `DB_PASSWORD=hunter2hunter2` is pinned, sealed and copied into `.shogun/plans/<id>/sources/shinobi/evidence.json`, which Shogun's Codex reviewer reads. Of 18 invented credential samples the pattern misses 9 (`DB_PASSWORD=`, `db_password = "..."`, `AWS_SECRET_ACCESS_KEY=`, `token:`, `secret:`, `auth_token:`, `"client_secret": "..."`, a bearer token, a Slack token). Of 16 ordinary samples it refuses 5. Separately, `read` answers seven different refusals with one sentence (`sources.py:59-62`): the model cannot tell an untracked file from a name that contains "secret" (`templates/secret.yaml` and `docs/secret-rotation.md` are both refused, R6).
- **Change.** In `sources.py`: a left boundary before the token prefixes; `xox[abprs]-` and `bearer` tokens; key names that allow a prefix joined by `_` or `-`, a quote before the separator, and the words `secret`, `token`, `passwd` and `secret_access_key`. The candidate I tested refuses 0 of the 16 and misses 0 of the 18. Add the sample table as a test, so that later changes are argued with samples. Give each `read` refusal its own message: not tracked; private path rule; symlink or outside the root; binary or over 2 MiB. For the private path rule add: "cite it as internal evidence by path and line, without the value, or ask the user". For a refused excerpt, name the lines, so that the model can pin around them.
- **Contract.** Murakumo calls `sources.clean` on every user message before it pays for research (`murakumo/musubi/clients.py:95-99`). It gets the fix with no change. Tengu: none.
- **Effect and check.** The sample-table test. R7 end to end: the request and the task definition are accepted, and the `DB_PASSWORD` line is refused at `read`.
- **Cost.** 2 hours. Low risk. The pattern stays best effort (`README.md:45`); the table is what lasts. It checks the file name and the cited lines only (`sources.py:77`, `:81`). The handoff registers the whole file with Shogun (`shinobi.py:110-112`), so a credential elsewhere in a cited file is still in front of the reviewer.

### 2. One Shogun run per research run

- **Problem.** After a handoff, `turn` and `seal` forget the Shogun run (`shinobi.py:75`, `:175`, `:185`). The next `handoff` makes a second run, and the first stays as it was. Reproduced (R8): the plan is `reviewed`, the user adds "Staging only", and afterwards the old plan is still `reviewed`, does not hold the correction, and `niten start` on it returns `implement`. The only protection is a sentence that asks the model to warn the user (`SKILL.md:26`). Shogun's own rule is the opposite: "A requested change goes into context under Clarifications. Revise the same run, review it again" (`shogun/.claude/skills/shogun/SKILL.md:46`). Second, any failure after `init` (`shinobi.py:117-147`) leaves a draft run that looks valid, holds only the first message and is not recorded. Every retry adds one (R3: two attempts, two runs, neither holds the correction). Third, Shinobi writes into Shogun's `context.md` by heading text (`shinobi.py:129-146`), as Murakumo does (`murakumo/musubi/engine.py:206-208`).
- **Change.** Keep `handoff` in the state across `turn` and `seal`. `turn` appends the new message to the existing run's Clarifications at once; when Shogun is busy it says so, and the next `handoff` delivers the message. `handoff` on an existing run replaces the two files in `sources/shinobi/`, registers newly cited files with Shogun's `source RUN FILE...` (`shogun/.claude/skills/shogun/shogun.py:903-905`) and returns `updated: true`. An unchanged brief returns `reused: true` as today. A deleted run is made anew. On the first handoff, when a step after `init` fails, remove the folder that `init` just created. Drop `superseded_shogun_run` and the warning sentence.
- **Contract.** Shogun adds `note RUN {sources|background|clarifications}`: text on stdin, appended at the end of that section, the usual status as the reply. About 15 lines and a test. Shogun owns `context.md`, and its own test already pins the five headings (`shogun/tests/test_shogun.py:191-195`). Shinobi and Murakumo's `replan` call `note`; Kagami only reads the Clarifications (`kagami/verify.py:135-142`). Shogun's idea I2 (it writes `.shogun/plans/.gitignore`) lets Shinobi drop `shinobi.py:121`. Niten and Kagami: none. They already stop when the context changes (R9: Shogun returns to `draft`, and Niten answers "Shogun reports draft. Continue in Shogun."). Murakumo's `handoff()`: none. It starts a new research run for every entry and never calls `turn`.
- **Effect and check.** R8 again: one run on disk; after `turn` it is `draft` and holds the correction; `niten start` refuses. R3 again: no run is left after a failed handoff. Both become cases of the pipeline test.
- **Cost.** Shinobi 4 to 5 hours, medium risk: the handoff is the product's edge, and the pipeline test covers it. Shogun 1 to 2 hours, low risk. The cleanup on failure can ship first, alone.

### 3. Say what each source proves

- **Problem.** (a) `read` pins the working tree, and `evidence.json` cannot say whether the lines are committed. Reproduced (R10): a file is committed with `timeoutSeconds: 30` and edited locally to `300`. The brief pins `300`, and `evidence.json` names a `head` whose content is `30`. `head` is taken once, at `init` (`sources.py:50`): in R2 the repository got its first commit after `init`, and the sealed file still says `"head": ""`. (b) A public source is five free fields (`report.py:22-33`). The helper checks that the date is not in the future and that the locator is an HTTPS address. The skill asks for "a brief paraphrase" (`SKILL.md:40`). The brief lists these sources in one list with the pinned ones (`report.py:98-105`). Nothing shows that a source was opened or that it says what the note says, yet the README promises it (`README.md:31`).
- **Change.** At `seal`, record the commit of each repository at that moment and, for each cited range, `committed: true|false` (one `git status --porcelain -- <paths>` per repository). Accept an optional `quote` per public source: the exact words, at most 400 characters. `seal` returns the IDs without one as `unquoted`. The skill asks for the quote in place of the paraphrase; `note` stays for what the passage supports and where it stops. In `report.md`, split the evidence list in three: checked by the helper (with "uncommitted" where it applies), the user's words, and reported by the researcher (with the quote). The schema stays `shinobi/v1`: fields are only added.
- **Contract.** Murakumo's research schema is strict and has no `quote` (`murakumo/musubi/clients.py:75`). Its briefs will show public sources as unquoted until it adds the field and one phrase to its prompt (`clients.py:160-161`). Nothing breaks. Tengu's example calls `selection` and `check_local` as before. Shogun, Niten, Kagami: none.
- **Effect and check.** Tests: a pin from an uncommitted edit is marked, and the mark goes after a commit and a reseal; a source with and without a quote. For the cycle: the share of public sources with a quote, and whether a sampled quote is found at its address.
- **Cost.** 3 hours. Low risk.

### 4. Remove `scan`

- **Problem.** Reproduced on an invented repository of 4,004 tracked files (R6). `scan RUN` lists the first 20 paths in alphabetical order. A search returns one hit per file and reports what it skipped as a number only. A value that exists only in `envs/staging.tfvars` returns `hits: []`, `skipped: 3`; `git grep` finds it, in 0.07 s against about 0.6 s. The model can then write a `no_match` reason on a false negative. The filter does not bind the session: the same paragraph sends the model on to "read-only file tools and targeted Git history" (`SKILL.md:31`), and Grep and Read are not denied. Under Murakumo the researcher has no Bash (`murakumo/musubi/clients.py:130`), so `scan` does not exist there.
- **Change.** Delete it: `sources.py:88-115`, `shinobi.py:170-171`, `:201`, `:213-214`, the scan lines of `tests/test_shinobi.py:94-99`, and the first two sentences of `SKILL.md:31`. The skill says: search with the session's own tools and `git grep`; pin what a finding rests on with `read`. The path and credential rules stay where text is stored: `read`, `seal`, `init`, `turn`.
- **Who still uses it.** The skill text and one test. Murakumo calls `init`, `read`, `seal` and `handoff`. Tengu's example uses `repository`, `read`, `selection` and `check_local`, and Tengu lists "Duplicate search" as a removal for Shinobi (`tengu/skills/tengu/SKILL.md:32`).
- **Contract.** None.
- **Effect and check.** 28 lines of helper and about 40 words of skill less. The false negative of R6 cannot happen. The suite passes.
- **Cost.** 1 hour. Low risk.

### 5. Remove the launcher and the pair's settings; the skill pins itself

- **Problem.** `tools/session.py --shinobi` returns before it builds the pair's settings (`session.py:86-87`). Reproduced (R1): the research session has no `SHOGUN_*` variable, so the handoff pins the Shogun run to Shogun's default reviewer, `gpt-6.2-astra` (`shogun/.claude/skills/shogun/shogun.py:19-22`, `:199-200`). The pair session that the README tells the user to open next (`README.md:39`) exports `gpt-6.3-astra` for Niten. One task, a plan reviewed by Astra 6.2 and code reviewed by Astra 6.3, while `docs/model-upgrades.md:5` promises 6.3 for both. The one test that checks the reviewer passes because `setUp` copies `candidate --show` into the environment (`tests/test_shinobi.py:48`, `:263`), which no research session has. The launcher also appends the whole `SKILL.md` to the system prompt (`session.py:61-66`; 1,129 words in R1) while the same skill is installed and the README examples start with `/shinobi`: the instructions load twice. It sets `CLAUDE_CODE_EFFORT_LEVEL` (`session.py:68`), which a skill's `effort` cannot override ([skills reference](https://code.claude.com/docs/en/skills)). Shogun's `effort: high` therefore cannot apply in that session, and a second session is forced (`SKILL.md:65`). `models.json` holds settings that Shogun, Niten, Kagami and Murakumo each already own.
- **Change.** Delete `tools/session.py`, `models.json`, `docs/model-upgrades.md` and their tests: `test_session_launcher`, `test_profiles`, `test_single_session`, the launcher half of `test_missing_or_disabled_exa`, line 48, and the `gpt-6.3-astra` assertions at `:22`, `:263` and `:272`. Put `model`, `effort` and `disallowed-tools` in the frontmatter (Part A) and use `${CLAUDE_SKILL_DIR}`. `init` records `CLAUDE_EFFORT`, which Claude Code sets for Bash commands ([environment variables](https://code.claude.com/docs/en/env-vars)), and returns it; the skill tells the user when it is not `xhigh`. The pins last for the turn that starts the skill. So the skill asks the user to answer a blocking question with `/shinobi`, which applies them again, and `seal` records the effort it ran at. `seal` returns the brief text, so the skill needs no file read outside the project. The README gives the start line, which holds model and effort for the whole session, and one flag for a session that cannot reach the web: `--disallowedTools "WebSearch,WebFetch,mcp__plugin_exa_exa,mcp__exa"`.
- **Who still uses it.** No code in the six repositories reads Shinobi's `models.json`, `session.py`, or the variables `SHINOBI_MODEL`, `SHINOBI_EFFORT`, `KAGAMI_MODEL` and `KAGAMI_EFFORT`. One clause in `kagami/README.md:73` ("including Shinobi's") goes. The owner's habit of starting the pair through the launcher is replaced by `SHOGUN_REVIEWER` and `NITEN_REVIEW_MODEL` in the shell profile, or by a change of the two defaults in Shogun and Niten.
- **Contract.** Kagami: that clause. Others: none.
- **Effect and check.** R1 cannot happen: one source of reviewer settings is left. A test reads the three frontmatter fields. Once by hand: `/shinobi` in a session at `high`; `init` returns `xhigh` and an `Agent` call is denied; after a plain answer in the next turn, `seal` returns `high`.
- **Cost.** 3 hours. Low risk. About 170 lines go.

### 6. A run that can be resumed and counted

- **Problem.** `status` verifies the brief before it answers (`shinobi.py:163-166`). After a cited file changes, which is the normal state once Niten has implemented the plan, it exits 2 with one line and returns nothing: not the handoff path, not the other stale sources (R2). The skill resumes with `status RUN` (`SKILL.md:26`). While another call holds the lock it prints an operating-system error, "Resource temporarily unavailable" (R10). `run.json` holds no time, skill version, effort or outcome; its keys are `handoff`, `local`, `offline`, `repos`, `revision`, `searches` and `turns`. The delivery asks for no rating (`SKILL.md:64-66`). An improvement cycle can count folders and nothing else.
- **Change.** `status` reads without the lock and never fails on drift. It returns `stale`, the list of every changed or missing source, and whether the two copies in the Shogun run still match the sealed brief, beside what it returns today. It adds `created`, `sealed`, `skill` (12 hex digits of a SHA-256 over the skill's Markdown files), `effort`, the number of seals, sources by kind, quotes, blockers and the rating. `init` and `seal` write the times. `evidence.json` carries the run ID, so a Shogun run leads back to its research. A new `rate RUN N`, with the comment on stdin, writes `RUN/feedback.md` as `Rating: N/5` and `Raise by one: ...`, the lines Shogun plans for its own file (`shogun/improve/IDEAS.md:45`); `rate RUN --outcome held|wrong-fact|missing-fact|unused` adds the outcome later. Step 5 of the skill ends with the card and the rating question.
- **Contract.** None. Murakumo never calls `status` and ignores extra keys.
- **Effect and check.** R2 again: exit 0, `stale: ["L1"]`, the handoff path. Tests for `status` under a held lock and for a rating outside 1 to 5.
- **Cost.** 3 hours. Low risk.

### 7. Publish the caller contract

- **Problem.** Murakumo cuts its research policy out of `SKILL.md` by text: `split("## 3.", 1)[1].split("## 4.", 1)[0]` (`murakumo/musubi/clients.py:153-154`). Reproduced (R5): with the headings restyled as numbered steps, which Part A asks for, Murakumo's research exits 2 with `list index out of range`. With one step inserted before step 3 it exits 0 and sends the local-facts section instead. The researcher is then told to run `scan RUN`, which it cannot, and loses the rule "Never submit code, user prompts, file paths, private hostnames, company or ticket identifiers to a search engine" (`SKILL.md:37`). Murakumo's test double checks nothing in the policy: with the restyle 15 of its 27 tests fail, and with the inserted step all 27 pass (R5b). Murakumo also imports `tools/exa.py` and `scripts/sources.py` by path (`clients.py:82-99`), and Tengu imports `report.py` and `sources.py` (`tengu/examples/shinobi_reads.py:12-13`). Shinobi names none of this: no test, no README line, no CI.
- **Change.** (a) Move the public-research rules (`SKILL.md:35-40`, 239 words) into `skills/shinobi/research-standard.md`. Step 3 says to read and follow it. The file names no helper command, so a caller without Bash can use it whole. (b) `tests/test_contract.py` asserts: the file exists and holds the privacy rule; the reply shapes of `init --json` (`run`), `read` (`L<n>`, counted from 1), `seal` (`status`, `blockers`, `report`) and `handoff --shogun` (`shogun_run` under the first repository's `.shogun/plans`); exit 2 with a `shinobi:` line; the two files in `sources/shinobi/`; and that `exa.require`, `sources.clean`, `sources.repository`, `sources.read`, `sources.selection` and `report.check_local` exist with today's arguments. (c) The README section "For callers" lists exactly these, with each caller's own check: Murakumo's suite with `TEST_FAMILY`, and `tengu/examples/shinobi_reads.py`. (d) CI, as in Part A.
- **Contract.** Murakumo reads the file in place of the slice (one line) and adds it to `doctor` (`murakumo/musubi/cli.py:57-60`). Order: Shinobi adds the file and keeps its headings; Murakumo switches; only then Shinobi restyles `SKILL.md`. Tengu: none.
- **Effect and check.** R5 again with the restyled skill: exit 0, and the policy is in the prompt. Removing the privacy sentence fails Shinobi's own test. Both caller checks pass against the current checkout today.
- **Cost.** 3 to 4 hours, and half an hour in Murakumo. Low risk.

### 8. The installer links; Exa is for public research only

- **Problem.** `install.py:25` installs a third-party plugin without asking, and refuses to link the skill while that plugin is disabled (asserted at `tests/test_shinobi.py:213-216`). The plugin brings its own `search` skill. It answers "research this" in every session and tells the model to dispatch Haiku subagents through the Agent tool ([exa-mcp-server](https://github.com/exa-labs/exa-mcp-server), `skills/search/SKILL.md`). Local-only work must have the plugin too (`SKILL.md:10`, `session.py:56`), "where it remains unused" (`README.md:17`). Shogun's and Niten's installers only link.
- **Change.** `install.py` becomes Shogun's 23 lines plus `CLAUDE_CONFIG_DIR` and `--uninstall`. It prints the plugin's state from `exa.status()` and the one command that adds it. The skill needs the Exa tools before the first public search only; without them it offers a local-only run and says so in `web_skip`. It calls the Exa tools directly and never loads the plugin's `search` skill. The `Agent` denial of change 5 enforces that.
- **Contract.** Murakumo's README says "Shinobi's installer checks the official Exa plugin and installs it if missing" (`murakumo/README.md:35`), and Murakumo requires the plugin for `--local` runs too (`murakumo/musubi/engine.py:175-176`, `cli.py:67`). Both should follow. `exa.require()` stays for it.
- **Effect and check.** A test: with the plugin missing or disabled, the link is made and the message names the command. An offline run needs no plugin.
- **Cost.** 1.5 hours. Low risk.

### 9. Remove what nothing uses

- **Problem and change.** Each of these goes:
  - `SHINOBI_AGENT_DIR` and the removal of a `~/.agents` link (`install.py:16`, `:31-32`, `README.md:19`, `tests/test_shinobi.py:46`, `:224-230`). No commit in this history ever made that link. One `rm` on the owner's machine replaces the code.
  - The `--search` branch of the mock Codex (`tests/test_shinobi.py:23-29`). No code in the six repositories passes `--search`.
  - `NITEN_SHOGUN` as a fallback (`shinobi.py:218`). Murakumo passes `--shogun` (`murakumo/musubi/engine.py:191`). `SHINOBI_SHOGUN` stays.
  - `"searches": []` (`shinobi.py:58`, `:168`). It is never written.
  - `.shinobi/` and `models.local.json` in `.gitignore`. Nothing reads or writes them.
  - "Kusanagi" (`README.md:5`, `SKILL.md:3`).
  - Already covered: `scan`, the launcher, `profiles` and `solo`, `docs/model-upgrades.md`, the four unused variables, `head` taken at `init`.
- **Contract.** None. One coupling to know: Kagami's mock asserts the sentence "Keep staging in scope", which only Shinobi's test supplies (`kagami/tests/mock_cli.py:14`, `tests/test_shinobi.py:253`). The CI of change 7 catches a drift.
- **Effect and check.** The suite passes, and a search for each name finds nothing.
- **Cost.** 1 hour. Low risk.

### Answers to the seven questions

1. **`session.py` and `models.json`.** Shinobi keeps one setting of its own, its model and effort, and keeps it in the skill's frontmatter. `profiles`, the pair's reviewer, belongs to Shogun and Niten: their defaults and `SHOGUN_REVIEWER`, `NITEN_REVIEW_MODEL`. `solo` belongs to Kagami and is already in `kagami/models.json`. Settings for the whole chain belong to Murakumo and are already in `murakumo/models.json`. What breaks: no code, because no sibling reads Shinobi's file; Shinobi's own launcher tests; one clause in Kagami's README; the owner's habit. What it repairs: the split reviewer of R1.
2. **A launcher.** No. Frontmatter pins `effort` and `disallowed-tools` for the turn that invokes the skill, and `model` only when the user types `/shinobi`, and not in every mode ([skills reference](https://code.claude.com/docs/en/skills)). Shogun pins `effort` this way; Niten pins nothing and tells the user when the session differs. The launcher guarantees four things that a skill cannot: the pins hold for the whole session; a session with no web tool at all; the run folder added as a working directory (`session.py:65`); and a failure before the session starts when Exa is missing. One documented `claude` line gives the first two to whoever wants them. `seal` returning the brief removes the third. The fourth is a sentence in the skill. Between turns, `/shinobi` with the answer applies the pins again. A forked skill (`context: fork`) would hold the pins for the whole run, but it loses the conversation, and step 1 needs the conversation.
3. **`scan`.** Remove it. It adds a bounded listing and a line filter, and the session's other tools pass both by. It costs false "no match" results, 28 lines and a paragraph of the skill. Nobody else calls it.
4. **The handoff.** Sound after the first review, unsound around it. The two copies are registered in effect: Shogun fingerprints every file under `sources/` (`shogun/.claude/skills/shogun/shogun.py:242-267`, `:302-320`) and names that folder for snapshots (`shogun.py:164`). Reproduced (R4): an edit after the review returns the run to `draft`; after Niten's start, Niten lists it under `changed_sources`, and Kagami then refuses (`kagami/verify.py:98`). An edit before the first review is seen by nobody but a repeated `shinobi handoff`; change 6 lets `status` report it. A template change in Shogun breaks the handoff after `init` and leaves an orphan (R3). The real defects are the second run and the orphan (change 2). Shogun should offer `note`, and Shogun should own it: it owns `context.md`, and three siblings depend on its headings. Shinobi keeps owning its two files.
5. **Murakumo's slice and imports.** The policy becomes a file that is read whole. The command replies and the two brief files become a tested contract inside Shinobi. The six imported functions stay as they are and are named in the same test. CI runs the callers' own checks against the candidate at pinned commits.
6. **Dead or legacy.** The list in change 9, and what changes 4, 5 and 8 remove.
7. **Feedback.** Today a run leaves its messages, pins, every sealed revision and a handoff path. It leaves no time, version, effort, rating or outcome. It should leave all five (change 6). The downstream signals stay where they arise: Shogun's first review, Kagami's verdict in Murakumo's state. The handoff path leads to them, and the run ID in `evidence.json` leads back.

### Order of work

Changes 1, 4 and 9 need no sibling: first. Then 7 (a) to (c) and Murakumo's one line; only after that the restyle of `SKILL.md`, together with change 5. Then Shogun's `note` and change 2. Then 3, 6 and 8. The README and the guide come last, because they describe the result. In all: about 23 hours in Shinobi, 3 in the siblings, and a day for the presentation.

## Part C: the improvement cycle

### Shape

Keep the siblings' folder and rules. Tengu reads `improve/IDEAS.md` and `improve/LEDGER.md` of every target (`tengu/skills/tengu/SKILL.md:16`), and the owner starts every cycle with the same sentence. Three things differ.

- **The outcome of research shows downstream.** A brief is good when Shogun's reviewer finds no missing or wrong fact and Kagami finds no research gap. So the cycle follows each run's handoff path into other tools' folders.
- **A script can judge.** A brief is structured. A research case is an invented repository, researched offline, with the evidence it must produce. No judge, no Exa call, no private text. It is Niten's review cases, not Shogun's blind comparison. The runner does not exist yet; building it is the first cycle that changes what the researcher reads.
- **Callers are a kind of change.** Neither sibling is used as a library.

### Signals, and where each lives today

| Signal | Where it lives | What is missing |
| --- | --- | --- |
| A research run | `$SHINOBI_HOME/<id>/run.json` and `report-*/` (default `~/.local/state/shinobi`). Under Murakumo: `research/` in its run folder (`murakumo/musubi/clients.py:113`). | Time, skill version, effort (change 6). |
| The user's rating | Nowhere. | `feedback.md` (change 6). |
| Shogun findings that a research gap caused | The Shogun run named in `run.json`: the first `history/review-*.json`, consults, Open questions. | No label says "research gap"; the cycle reads and classifies. No link back (change 6). |
| Kagami `RESEARCH_GAP` | Run by hand, Kagami prints its verdict and stores nothing (`kagami/verify.py:183-185`). Under Murakumo: `state.json` holds `verdict`, `findings` and an event `RESEARCH_GAP` (`murakumo/musubi/engine.py:313`, `:328`; `store.py:128-131`). | By hand the verdict is lost. Kagami should store it in the Shogun run; that is Kagami's change. |
| Murakumo research re-entries | `state.json`: more than one call with the role `shinobi`, and the events "scope changed" and `RESEARCH_GAP` (`murakumo/musubi/engine.py:129`, `:156`). | The reason of a refused seal ("Evidence rejected") is overwritten at the next step (`engine.py:92`, `:97`, `:183`). |
| A wrong fact in a brief | Found later by Shogun's reviewer, by Kagami or by the owner. | The strongest signal, and the only one that starts a cycle alone. |

### Proof, guardrails, memory, cadence and cost

- **Proof.** Five kinds of change, five proofs (step 6 of the draft). The promotion rule names the proof of the change's own kind, so a helper fix is not held to a case run, and a wording change cannot pass on tests alone. A fresh `/shinobi` session runs the installed baseline; such steps are `unproven` with a field check, except a step that decides what leaves the machine or when a handoff happens.
- **Guardrails.** One change and one pull request per cycle; worktrees only; `main` synced and earlier cycle pull requests reconciled first; nothing from a run in anything published, checked before every commit and push; collected runs are read as files and never operated; the owner's rules, the word count and a cap of 20 calls are fixed. The snippets were run in bash and zsh against disposable repositories: a leak added in one commit and removed in the next is found, an empty list is clean, a binary file is counted.
- **Memory.** `IDEAS.md` starts with S1 to S9, the changes of Part B, each with its reproduction. Smaller ideas follow: the research cases and their runner; a log of fetched addresses written by a tool hook, so that `seal` can tell which public sources were opened; a check of each stored message against the session transcript; narrowing the private-path rule by counted refusals; one file read per validation (Tengu's experiment: 12 citations, 12 reads). `LEDGER.md` starts with cycle 0, this review.
- **Cadence.** After five new rated runs, or at once on a wrong fact, a research gap at acceptance, a rating of 2 or lower, a failed field check, or a Claude Code or Exa plugin release that breaks the suite. Otherwise two weeks apart.
- **Cost.** Collecting costs no model call. A helper fix: about five Codex calls. A change to what the researcher reads: one `claude -p` call per case and version on top. One to two hours, and about 15 minutes of the owner's time.

### Folder layout

```text
improve/README.md                         the cycle; the model reads it (draft below)
improve/IDEAS.md                          the backlog: S1 to S9, then smaller ideas; status and reopen condition per entry
improve/LEDGER.md                         the entry format, then one entry per cycle, appended; cycle 0 is this review
improve/research/cycle-0/README.md        what was reviewed, by whom, and which ideas came of it
improve/research/cycle-0/BRIEF-R1.md      the brief of this round
improve/research/cycle-0/r1-fable.md      this report, local paths replaced
improve/research/cycle-0/r1-astra.md      the second expert's report
improve/private/                          ignored by Git: cases.md, ids.txt, results of case runs
improve/cases/, expect/, replay.py        later: invented research cases, their expected evidence, the runner
.claude/skills/improve-shinobi/SKILL.md   "Read `improve/README.md` in this repository and follow it. $ARGUMENTS"
.gitignore                                add improve/private/
```

### Draft of `improve/README.md`

About 1,500 words of text; 1,669 by `wc -w` with the two shell blocks and the table marks. It works with today's helper: a signal that is not recorded yet is written as `unrated` or `unknown`.

````markdown
# Improve Shinobi

Read this when the owner asks you to run the Shinobi improvement cycle. One cycle turns evidence into one small, reviewed change to the skill, or into a recorded decision to change nothing. Astra checks your work. The owner decides what is merged. Beside this file: `IDEAS.md` is the backlog, `LEDGER.md` holds one entry per cycle and is only appended to, and `private/` is ignored by Git.

## Rules for every cycle

- **One cycle, one change, one pull request.** You open it. Only the owner merges it.
- **Evidence before ideas.** A defect needs a failing test or a reproduction. A wording change needs the same cause in two runs, or in one run and the owner's note.
- **Never check out a branch in this clone.** The installed skill is usually a link to `skills/shinobi` here, and Claude Code reloads changed skill files. Make every tracked change in a worktree, the records included. Here, write only to `improve/private/` and `.shogun/`.
- **Private stays private.** Runs hold the user's words and other projects' code. Copy nothing from a run or from `improve/private/` into a tracked file, a commit message, a branch name or a pull request. Use your own words and counts. Read collected runs as files; never run `shinobi.py` or `shogun.py` on them.
- **The owner's rules are fixed.** Shinobi gathers evidence; it never designs, approves or implements. One researcher: no other agent or model. Only generic public terms reach a search engine. Every refusal of the helper stays. A handoff makes a draft only.
- **The skill does not grow.** The Markdown files in `skills/shinobi` hold 1,120 words at commit 5cc49aa. Added words remove as many, unless the owner allows more.
- **At most 20 external model calls**, retries included; then record the cycle as `inconclusive`. A missing tool is a cycle of its own: stop and tell the owner.

## The cycle

### 1. Bring the memory up to date

On `main` with a clean tree, run `git fetch origin` and `git pull --ff-only`. Then `git rev-parse main origin/main` must print one commit twice; if not, stop and ask the owner. Read `LEDGER.md` and `IDEAS.md`. Reconcile earlier cycles, whose branches start with `improve/cycle-`:

- An open pull request (`gh pr list --state open --limit 1000 --json number,headRefName`): stop and ask the owner to merge or close it.
- A closed, unmerged one that the ledger does not name (`gh pr list --state all --limit 1000 --json number,state,headRefName`): ask the owner why. Record it as `discarded` with that reason, and its idea as `rejected N` with the condition that reopens it.
- A cycle worktree with no pull request (`git worktree list`): continue it, or record it as `inconclusive`.

This cycle's number `N` is one more than the highest in the ledger and in those branches. Remove finished worktrees. Run the suite against the sibling clones beside this one and count the words. A skipped test is a failure.

```sh
SHINOBI_TEST_SHOGUN="$PWD/../shogun/.claude/skills/shogun/shogun.py" SHINOBI_TEST_NITEN="$PWD/../niten/skills/niten/scripts/niten.py" SHINOBI_TEST_KAGAMI="$PWD/../kagami" python3 -m unittest discover -s tests
python3 -c "import pathlib as p;print(sum(len(f.read_text().split()) for f in sorted(p.Path('skills/shinobi').glob('*.md'))))"
```

### 2. Collect

Ask the owner which runs to read. `git check-ignore improve/private/x` must print a path. Write `improve/private/cases.md` in every cycle, even for `0 selected runs`: one entry per new run.

| Signal | Where it is |
| --- | --- |
| Messages, pins, seals, blocking gaps, quoted and unquoted public sources | `run.json` and the newest `report-*/evidence.json` in the run folder under `$SHINOBI_HOME` (default `~/.local/state/shinobi`), or under `research/` in a Murakumo run folder. |
| Rating, and the change that would raise it | `feedback.md` in the run folder; otherwise `unrated`. |
| A fact the brief missed or had wrong | The Shogun run named under `handoff`: blockers in the first `history/review-*.json`, consults, Open questions in `context.md`. One wrong fact outweighs every other count. |
| A research gap found at acceptance | Murakumo's `state.json`: an event `RESEARCH_GAP`, or more than one call with the role `shinobi`. Kagami run by hand stores nothing: ask the owner. |
| Outcome, skill version, effort | The owner and `run.json`; otherwise `unknown`. |

Keep run IDs and project and repository names in `improve/private/ids.txt`, one per line, no blank lines; create it even when empty. Do the field checks that earlier entries ask for; a failed one is the first cause to consider.

Stop with `no change` when no brief held a wrong fact, no gap reached acceptance, no rating is 2 or lower, no complaint came twice, no field check failed, the suite passes and no open idea has a reproduction. Record it with steps 7 and 8.

### 3. Diagnose twice

Open a Shogun run in this clone for "Cycle N: improve Shinobi from the collected cases", with `improve/private/cases.md` and `improve/IDEAS.md` as sources. Before you write your own diagnosis, ask Astra with `consult` for at most three causes in the skill, each with file, line and the smallest change. Answer the same question yourself. Keep a cause that both named, or that one proved to the other.

### 4. Pick one change and predict its effect

Choose the cause with the most evidence and the smallest fix. Prefer removing or sharpening a rule to adding one. Write a one-page plan in the run: the cause and its count; the change; the prediction (which test, case or figure moves, which way, and what must not get worse); one result that would disprove it; the proof from step 6; the expected calls. Get it `reviewed`. Continue when the owner says "go".

### 5. Write the candidate

Run `git worktree add ../shinobi-cycle-N -b improve/cycle-N-NAME origin/main`. Implement the plan there with Niten on the cycle's Shogun run (`--repo ../shinobi-cycle-N`). State a rule as a principle with its reason; never name a case or a real run. Run the check of step 8 before each commit.

### 6. Prove it

| What changed | Proof |
| --- | --- |
| Helper code, the brief's layout included | A test that fails on `main` and passes on the candidate, and the whole suite. |
| What sibling tools call or read; the main README lists it under "For callers" | The same, the caller's own suite against the candidate, and the caller's pull request, open and linked, when the caller must change. |
| What the researcher reads: the research steps of `SKILL.md`, the research standard | The suite, and every case through both versions. Until `improve/replay.py` exists, building it is the cycle. |
| Other `SKILL.md` steps | The suite. A fresh `/shinobi` session runs the installed skill, which is the baseline, so it proves nothing: write `unproven` and set a field check. A step that decides what leaves the machine, or when a handoff happens, needs the cases instead. |
| Cases or their runner | The owner reads the change, and two runs of `main` agree with each other and with every expectation. Never together with a change to the skill. |

A case is an invented small repository with a request, researched offline: one decisive fact, two files that contradict each other, one question it cannot answer. Its expectation, kept outside the case folder, names the lines to pin, the kinds of finding and the blocking gap. The runner gives `claude -p` the text and helper of the skill folder it is passed, so the installed skill plays no part, and a script compares `evidence.json` with the expectation.

Promote the candidate only when all of these are true:

- The proof named for this kind of change succeeded.
- The prediction came true and its disproof did not happen. For `unproven`, the field check decides after the merge.
- Where cases ran: the candidate meets every expectation that the baseline met and every one the prediction names, no brief grew by more than a quarter, and no case called a web tool.
- Niten's final review of the committed candidate ended `complete`, and `git status --porcelain --untracked-files=all` prints nothing in the worktree.

You may rewrite the candidate once. Then promote or discard.

### 7. Record

For a promoted candidate, add the records in its worktree, as one commit after the final review. Otherwise use a branch that cannot carry a candidate: `git worktree add ../shinobi-cycle-N-records -b improve/cycle-N-records origin/main`. Append one entry to `LEDGER.md` in its format; never edit an earlier one. Update `IDEAS.md`.

### 8. Hand over

Before every commit and every push, search what will be published, in the worktree. Write the proposed commit message to `$msg` first; before a push, leave it empty.

```sh
ids="$(git worktree list --porcelain | sed -n '1s/^worktree //p')/improve/private/ids.txt"
msg="$(mktemp)"; out="$(mktemp)"
if { cat "$msg" && git diff --cached --text && git log --format=fuller --patch --diff-merges=separate --text origin/main..HEAD && git branch --show-current; } > "$out"; then grep -a -n -i -F -f "$ids" "$out"; echo "grep exit $?"; else echo "git failed"; fi
{ git diff --cached --numstat && git log --format= --numstat origin/main..HEAD; } | grep -c '^-'
```

No match and `grep exit 1` mean clean; anything else means the check failed. The last command must print 0: a cycle publishes text only. Read `$out` for copied wording, and check the pull request text the same way. Commit with `git commit -F "$msg"`. A records-only pull request changes only `improve/LEDGER.md` and `improve/IDEAS.md`. The pull request text holds only what a ledger entry may hold. Tell the owner the change, the decisive evidence, the calls spent and Astra's open objections.

## When to run a cycle, and what it costs

Run a cycle after five new rated runs, or at once when a brief held a wrong fact, a research gap reached acceptance, a rating is 2 or lower, a field check failed, a Claude Code or Exa plugin release breaks the suite, or the owner asks. Otherwise wait two weeks. Collecting costs no calls. A helper fix takes about five Codex calls; cases add one `claude -p` call per case and version.
````

## Appendix: reproductions and limits

Every reproduction uses copies of the six clones, disposable Git repositories and simulated `codex` and `claude` commands. No model was called. The scripts stayed in the reviewer's scratch folder and are not part of this repository.

| ID | Script | What it shows |
| --- | --- | --- |
| R1 | `r1_pair_split.py` | A `--shinobi` session has no `SHOGUN_*` variable; its handoff pins `gpt-6.2-astra`; Shogun's review then asks 6.2 and Niten's review 6.3. |
| R2 | `r2_status_drift.py` | After a cited file changes, `status` and `handoff` exit 2 with one line; `head` is empty in the sealed file; the keys of `run.json`. |
| R3 | `r3_orphans.py` | With one Shogun heading renamed, two handoff attempts leave two draft runs that hold only the first message. |
| R4 | `r4_copies.py` | An edit of the copies before the first review, after it, and after Niten's start. |
| R5, R5b | `r5_slice.py`, `r5b_suite.py` | Murakumo's slice with restyled headings (exit 2; 15 of 27 tests fail) and with an inserted step (exit 0, wrong section; 27 pass). |
| R6 | `r6_scan.py` | `scan` on 4,004 files: 20 paths listed, a false negative for a `.tfvars` value, three refusals of `read`. |
| R7 | `r7_filters.py`, `r7_candidate.py` | The credential pattern on 34 samples and end to end; the candidate pattern. |
| R8 | `r8_superseded.py` | After a correction, the old plan stays `reviewed` and Niten starts on it. |
| R9 | `r9_inplace.py` | The same correction written into the same run: Shogun returns to `draft` and Niten stops. |
| R10 | `r10_dirty.py` | A pin from an uncommitted edit under a commit that does not hold it; `status` while the lock is held. |

The candidate pattern of change 1, as tested:

```python
SENSITIVE = re.compile(
    r"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----|"
    r"(?<![A-Za-z0-9])(?:gh[pousr]_|github_pat_|sk-|xox[abprs]-)[A-Za-z0-9_-]{20,}|"
    r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|://[^/\s]+:[^/\s]+@|"
    r"(?i:\bbearer\s+[A-Za-z0-9._~+/-]{20,})|"
    r"(?i:(?<![a-z0-9])(?:[a-z0-9]+[_-])*(?:password|passwd|api[_-]?key|access[_-]?token|client[_-]?secret|"
    r"secret[_-]access[_-]key|secret|token)['\"]?\s*[:=]\s*['\"]?[\w/+=.-]{10,})")
```

Limits of this review:

- I ran no live Claude Code session. What frontmatter pins, how long a pin lasts and what `CLAUDE_EFFORT` holds come from the documentation. Change 5 names the one check to do by hand.
- The candidate pattern was checked on invented samples, not on real repositories. It keeps `secretName:` and `existingSecret:` readable and still misses camel-case keys such as `dbPassword:`.
- The hours are estimates. The cover is a proposal; I made no image.
- I did not read the other expert's report.
