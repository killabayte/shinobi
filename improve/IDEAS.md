# Ideas

One entry per idea. Status is `open`, `accepted N` (merged in cycle N), `rejected N` with the condition that reopens it, or `watch`. Code references are for commit 5cc49aa, the state before cycle 0, unless an entry says otherwise.

Two independent reviews at maximum effort, Fable 5.2 and Astra 6.3 (2026-12-17), produced these ideas; see `research/cycle-0/`. Cycle 0 also brought Shinobi in line with Shogun and Niten, so it applied the Shinobi side of most ideas at once. What is still open needs a sibling change or a tool that does not exist yet.

## S1. Every clarification reaches Shogun and Kagami (accepted 0)

- **Problem.** The handoff pasted each later user turn into `context.md` as plain Markdown (`shinobi.py:137-139`). Shogun and Kagami read the clarifications only up to the next `## ` line (`shogun.py:323-331`, `kagami/verify.py:135-142`). A correction that held such a line lost everything after it. Reproduced by Astra.
- **Change.** Each clarification goes in as a Markdown quote. The exact wording stays in `evidence.json`.
- **Check.** `test_full_pipeline` hands over a correction with a `## ` line and finds it quoted, with no new section.

## S2. A caller binds each citation to the lines its researcher saw (open, Murakumo)

- **Problem.** Murakumo saves Claude's research answer, then calls `read` on the working tree (`musubi/clients.py:152-186`). A file edited between the two is sealed against a claim it no longer supports. Reproduced by Astra with a simulated run.
- **Change.** In the caller: carry a short excerpt per local citation and compare it with the `excerpt` that `read` returns before `seal`. Shinobi's output already has what is needed. Wait until the caller's rename is done.

## S3. A fact needs evidence beyond the user's words (accepted 0; caller prompt open)

- **Problem.** A `fact` could cite only user turns (`report.py:57-71`). The old `test_no_match_explained` sealed a fact on the request alone. Found by Astra.
- **Change.** New kind `requirement` for what the user asked, citing a T source. A `fact` that cites only user turns is recorded as a `requirement`, so the brief never shows a fact on the user's words alone. Refusing it instead would cost Murakumo a paid research call, because its prompt (`musubi/clients.py:159-162`) does not offer the kind yet (Fable, round 2). Refuse only after the caller lists `requirement`.
- **Check.** `test_no_match_explained`.

## S4. Shogun owns the text it receives (open, Shogun; Shinobi side accepted 0)

- **Problem.** Shinobi edits Shogun's seeded headings by text (`shinobi.py:129-146`). A renamed heading left half-made runs behind (Fable R3; Astra Part B item 4), and a failed `init` left private files visible to `git add`.
- **Change.** Done in Shinobi: `.shogun/plans/.gitignore` is written before `init` with `*` as its last rule, `git check-ignore` confirms every file of the run before each write, and a run the handoff could not finish is removed. Open in Shogun: a `note RUN SECTION` command (Fable) or an intake that takes the task, clarifications and snapshots as data (Astra), so that the headings become Shogun's concern. Coordinate with Shogun I2 and Niten N5 and N6.
- **Check.** `test_failed_handoff_leaves_nothing`.

## S5. The sealed brief decides what a handoff exports (accepted 0)

- **Problem.** `transfer` checked the report files, then took the task and blockers from the working `run.json` (`shinobi.py:93-113`). Editing `run.json` exported a task the brief never saw. Reproduced by Astra.
- **Change.** The exported turns and blockers come from the verified `evidence.json` and must match `run.json`.
- **Check.** `test_sealed_brief_is_authoritative`.

## S6. Credential filters that hold in both directions (accepted 0)

- **Problem.** `read` screened only the excerpt, but the handoff links the whole file (Astra). The pattern had no left boundary before `sk-` and a word boundary before `password`: it refused `ecs/task-definition-production-api.json` and "risk-based-authentication-policy", and passed `DB_PASSWORD=...` into the brief Shogun's reviewer reads; 9 of 18 invented credentials passed and 5 of 16 ordinary lines were refused (Fable R7). Seven refusals shared one message.
- **Change.** `read` screens the whole file, so the pattern must be narrow: a value after a key counts only when it is quoted, holds a digit, or fills the rest of its line without being a dotted reference such as `var.db_password` (Fable's round-2 candidate; the first version refused 18 of 31 ordinary samples and 16 standard-library modules). A quoted value may hold any character but a template or variable start (Astra, round 3), and a line may end in CRLF. The separator stays on one line, so a `secret:` key followed by `secretName:` is not taken for a value. Each refusal names its rule and suggests an internal source without the value.
- **Check.** `test_credential_patterns` (a table of invented samples: argue a pattern change with it), `test_credential_anywhere_in_file`, `test_read`.
- **Known misses (watch).** Letter-only values after a dotted or flag-style key, or before a trailing comment, pass: `db.password=correcthorsebattery`, `password: SuperSecretValue # prod`, `--password=correcthorsebattery` (Fable, round 3: 12 of 40 further samples). Widening the pattern for them refused more ordinary code; add such samples to the table before any change.
- **Later (watch).** The private-path rule refuses `templates/secret.yaml`, common in Helm charts. Narrow it when counted refusals in real runs show the cost.

## S7. One Shogun run per research run (accepted 0)

- **Problem.** After a handoff, a new user turn made the next handoff create a second Shogun run; the first stayed `reviewed`, did not hold the correction, and Niten started on it (Fable R11). Only a sentence in the skill asked the model to warn the user.
- **Change.** `turn` appends the new message to the exported run's Clarifications at once. Shogun's review fingerprint covers `context.md`, so the plan returns to draft and Niten refuses it (Fable R12). The next `handoff` registers newly cited files with Shogun's `source`, removes the links Shinobi made for files no longer cited, and replaces the two copies, verified as bytes, in the same run. If the run cannot take the turn, `turn` records nothing and asks for a repair: a recorded turn that never reached the plan would leave it reviewed (Astra, round 2). A missing run is never dropped silently; `detach RUN` forgets it on the user's word (Astra, round 3). Shinobi writes only under Shogun's run lock, registers new links before it removes old ones, and swaps the two copies in as one folder (Astra, round 3).
- **Check.** `test_full_pipeline`: reviewed, corrected, back to draft, updated, reviewed again; a quoted heading, a symlinked copy folder, a moved run, a held lock, a later ignore exception, a failed registration, a dropped and a removed source link, and a brief with Windows line endings. `test_publish_keeps_the_old_pair_on_failure`, `test_missing_shogun_run_is_never_dropped`.

## S8. Say what each source proves (accepted 0; fetch log open)

- **Problem.** `read` pins the working tree, and `evidence.json` named the `head` taken at `init`, which need not hold the pinned lines (Fable R13, R2). A public source was a paraphrase nobody could check.
- **Change.** `seal` records each repository's `head` at that moment and `committed` for each cited file; the brief marks an uncommitted change. A public source takes an optional `quote` of at most 400 characters; `seal` lists sources without one as `unquoted`. `evidence.json` carries the `run` ID, so a Shogun run leads back to its research.
- **Check.** `test_committed_lines`, `test_dirty_worktree_and_drift`, `test_academic_source_and_counterexample`.
- **Open.** A log of fetched addresses, written by a Claude Code hook, so that `seal` can tell which public sources were actually opened.
- **Open.** A file marked `skip-worktree` or `assume-unchanged` whose working copy differs from the last commit is sealed as `committed` (Fable, round 2). Compare the blob with `HEAD` instead of asking `git status`.

## S9. Remove `scan` (accepted 0)

- **Problem.** On 4,004 tracked files `scan` listed the first 20 paths and answered `hits: []` for a value that existed only in a skipped `.tfvars` file, while `git grep` found it (Fable R6). The session's own tools bypass its filter, Murakumo's researcher has no Bash, and Tengu already listed it as duplicate search. Astra preferred to keep it as a bounded, filtered search.
- **Decision.** Removed: a false "no match" is worse than no tool. The path and credential rules stay where text is stored: `read`, `seal`, `init` and `turn`.
- **Reopen when** real runs show the model reading private files through its own search tools.

## S10. No launcher; the skill pins itself; downstream models belong downstream (accepted 0; Kagami note open)

- **Problem.** `tools/session.py --shinobi` returned before it built the pair's settings, so the handoff pinned Shogun's default reviewer while the pair session gave Niten another one (Fable R1). The launcher pasted the whole skill into the system prompt while the installed skill loaded too. `models.json` held settings that Shogun, Niten, Kagami and Murakumo each own.
- **Decision.** `tools/session.py` and `models.json` are gone. The skill's frontmatter pins `model`, `effort` and `disallowed-tools` for the `/shinobi` turn; the README gives one `claude` start line for a whole session and one for a session without web tools, and `SHINOBI_OFFLINE=1` makes every new run local-only. Astra preferred a small launcher for the hard offline mode; the start line gives the same guarantee, and Shogun and Niten have no launcher.
- **Also removed.** The `~/.agents` link cleanup, the `--search` branch of the mock Codex, the `NITEN_SHOGUN` fallback in the helper, the `searches` field, the name Kusanagi and `docs/model-upgrades.md`.
- **Open.** `kagami/README.md` still says it accepts Shinobi's `models.json`.
- **Reopen when** users often need the profile for a whole session and forget the start line.

## S11. A run that can be resumed and counted (accepted 0)

- **Problem.** `status` failed with one line as soon as a cited file changed, the normal state after Niten implements the plan, and printed an operating-system error while the lock was held (Fable R2, R13). A run recorded no time, version, effort or rating (both reviews).
- **Change.** `status` reads without the lock and returns `stale`, the changed sources, and whether the Shogun copies still match. `init` records `created` and `effort` (from `CLAUDE_EFFORT`, which Claude Code exports to Bash). `evidence.json` records `sealed_at` and `skill`, a digest of the instructions and helper code. `feedback RUN` stores the user's 1-to-5 rating and the change that would raise it.
- **Check.** `test_dirty_worktree_and_drift`, `test_feedback`.
- **Field check.** Whether `CLAUDE_EFFORT` shows the skill's `xhigh` in a session started at `high` is unverified. Compare it on the first real runs before any cycle relies on it.

## S12. A published caller contract (accepted 0; research-policy file open)

- **Problem.** Murakumo cuts its research policy out of `SKILL.md` between `## 3.` and `## 4.` (`musubi/clients.py:153-154`). A restyle made it exit with `IndexError`; an inserted step made it send the wrong section, and all its tests still passed (Fable R5, R5b). Nothing in Shinobi named the contract.
- **Change.** `docs/integration.md` lists every command, reply and imported function. `test_murakumo_contract` keeps the slice and the imports working. CI and `make test-callers` run Murakumo's suite and Tengu's example against the checkout at pinned commits.
- **Open.** A `skills/shinobi/research-policy.md` that the skill and the caller both read whole. Order: Shinobi adds it and keeps its headings, the caller switches, then Shinobi may restyle `SKILL.md`. Wait until the caller's rename is done.

## S13. The installer only links (accepted 0; caller note open)

- **Problem.** `install.py` installed a third-party plugin without asking and refused to link the skill while the plugin was disabled (Fable). The siblings' installers only link. Local-only research does not need Exa.
- **Change.** `install.py` links the skill and reports the plugin's state with the one command that installs it. `exa.require()` stays for Murakumo.
- **Check.** `test_install`.
- **Open.** Murakumo's README says Shinobi's installer installs Exa, and Murakumo requires the plugin for local runs too.

## S14. Research cases and their runner (open)

The proof for a change to how Shinobi researches (`improve/README.md`, step 6). Invented repositories with frozen public pages, run offline, in a `sound` and a `planted` variant, scored by a script against `expect/`. Building them is the first cycle that changes `SKILL.md` steps 1 to 3 or `brief.md`.

## S15. Check the recorded messages against the conversation (open)

Step 1 relies on the model to capture every relevant user turn. A check that compares the recorded turns with the session transcript would show a missed correction. It needs a source of the transcript that the helper may read; find one before building anything.

## S17. Line numbers that match an editor (watch)

`read` splits lines with Python's `splitlines()`, which also breaks at a form feed and U+2028, so its line numbers can differ from an editor's in files that hold them (Fable, round 3). Unchanged since 5cc49aa.

## S16. Read each file once per validation (watch)

`check_local` reads a file once per citation; Tengu's experiment counted 12 reads for 12 citations of one file. Cache per validation pass when real runs show the cost.
