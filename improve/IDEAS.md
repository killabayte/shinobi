# Ideas

One entry per idea. Status is `open`, `accepted N` (merged in cycle N), `rejected N` with the condition that reopens it, or `watch`. Code references are for commit 5cc49aa, the state before cycle 0, unless an entry says otherwise.

Two independent reviews at maximum effort, Fable 5.2 and Astra 6.3 (2026-12-17), produced these ideas; see `research/cycle-0/`. Cycle 0 also brought Shinobi in line with Shogun and Niten, so it applied the Shinobi side of most ideas at once. What is still open needs a sibling change or a tool that does not exist yet.

## S1. Every clarification reaches Shogun and Kagami (accepted 0)

- **Problem.** The handoff pasted each later user turn into `context.md` as plain Markdown (`shinobi.py:137-139`). Shogun and Kagami read the clarifications only up to the next `## ` line (`shogun.py:323-331`, `kagami/verify.py:135-142`). A correction that held such a line lost everything after it. Reproduced by Astra.
- **Change.** Each clarification goes in as a Markdown quote. The exact wording stays in `evidence.json`.
- **Check.** `test_full_pipeline` hands over a correction with a `## ` line and finds it quoted, with no new section.

## S2. A caller binds each citation to the lines its researcher saw (accepted, Kurama follow-up)

- Kurama now asks for an exact excerpt per local citation and compares it with `read` before `seal`. A stale citation stops the run before planning.

## S3. A fact needs evidence beyond the user's words (accepted 0; Kurama follow-up)

- **Problem.** A `fact` could cite only user turns (`report.py:57-71`). The old `test_no_match_explained` sealed a fact on the request alone. Found by Astra.
- **Change.** Kurama now offers `requirement` with a T source. Keep relabelling a user-only fact for other researchers too. The brief stays accurate without another call.

- **Check.** `test_no_match_explained`.

## S4. Shogun owns the text it receives (open, Shogun; Shinobi side accepted 0)

- **Problem.** Shinobi edits Shogun's seeded headings by text (`shinobi.py:129-146`). A renamed heading left half-made runs behind (Fable R3; Astra Part B item 4), and a failed `init` left private files visible to `git add`.
- **Change.** Done in Shinobi: `git check-ignore` confirms every file of the run before each write, and a run the handoff could not finish is removed. Shinobi also wrote `.shogun/plans/.gitignore` before `init`, with `*` as its last rule. Shogun's `init` writes that rule since 1.0.0, so Shinobi stopped (issue #5) and only refuses a symlink on the way before `init`. Data from the Tengu review of 2026-12-19: `quoted()` normalises every line boundary, so a run that Shinobi feeds reads the same in Shogun and Kagami. Open in Shogun: a `note RUN SECTION` command (Fable) or an intake that takes the task, clarifications and snapshots as data (Astra), so that the headings become Shogun's concern. Coordinate with Shogun I2 and Niten N5 and N6.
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

- **Problem.** On 4,004 tracked files `scan` listed the first 20 paths and answered `hits: []` for a value that existed only in a skipped `.tfvars` file, while `git grep` found it (Fable R6). The session's own tools bypass its filter, Kurama's researcher has no Bash, and Tengu already listed it as duplicate search. Astra preferred to keep it as a bounded, filtered search.
- **Decision.** Removed: a false "no match" is worse than no tool. The path and credential rules stay where text is stored: `read`, `seal`, `init` and `turn`.
- **Reopen when** real runs show the model reading private files through its own search tools.

## S10. No launcher; the skill pins itself; downstream models belong downstream (accepted 0, note closed)

- **Problem.** `tools/session.py --shinobi` returned before it built the pair's settings, so the handoff pinned Shogun's default reviewer while the pair session gave Niten another one (Fable R1). The launcher pasted the whole skill into the system prompt while the installed skill loaded too. `models.json` held settings that Shogun, Niten, Kagami and Kurama each own.
- **Decision.** `tools/session.py` and `models.json` are gone. The skill's frontmatter pins `model`, `effort` and `disallowed-tools` for the `/shinobi` turn; the README gives one `claude` start line for a whole session and one for a session without web tools, and `SHINOBI_OFFLINE=1` makes every new run local-only. Astra preferred a small launcher for the hard offline mode; the start line gives the same guarantee, and Shogun and Niten have no launcher.
- **Also removed.** The `~/.agents` link cleanup, the `--search` branch of the mock Codex, the `NITEN_SHOGUN` fallback in the helper, the `searches` field, the name Kusanagi and `docs/model-upgrades.md`.
- Kagami removed the stale shared settings note.
- **Reopen when** users often need the profile for a whole session and forget the start line.

## S11. A run that can be resumed and counted (accepted 0)

- **Problem.** `status` failed with one line as soon as a cited file changed, the normal state after Niten implements the plan, and printed an operating-system error while the lock was held (Fable R2, R13). A run recorded no time, version, effort or rating (both reviews).
- **Change.** `status` reads without the lock and returns `stale`, the changed sources, and whether the Shogun copies still match. `init` records `created` and `effort` (from `CLAUDE_EFFORT`, which Claude Code exports to Bash). `evidence.json` records `sealed_at` and `skill`, a digest of the instructions and helper code. `feedback RUN` stores the user's 1-to-5 rating and the change that would raise it.
- **Check.** `test_dirty_worktree_and_drift`, `test_feedback`.
- **Field check.** Whether `CLAUDE_EFFORT` shows the skill's `high` in a session started at `medium` is unverified. Compare it on the first real runs before any cycle relies on it. When Kurama drives a run, `init` runs outside the researcher's session, so `run.json` held the effort of the session that ran Kurama, or none. Kurama now sets `CLAUDE_EFFORT` to its researcher's effort for that call (issue #5).

## S12. A published caller contract (accepted 0; policy in the Kurama follow-up)

- Heading edits used to break the caller’s prompt. Both readers now use the whole `research-policy.md`. The seal includes it in the skill digest. Keep the two public preflights and the caller suite.
- Kagami K18 and Tengu T5. Update the caller name and pins. Tengu now runs its own read experiment.

## S13. The installer only links (accepted 0; caller in the Kurama follow-up)

- **Problem.** `install.py` installed a third-party plugin without asking and refused to link the skill while the plugin was disabled (Fable). The siblings' installers only link. Local-only research does not need Exa.
- **Change.** `install.py` links the skill and reports the plugin's state with the one command that installs it. `exa.require()` stays for Kurama.
- **Check.** `test_install`.
- Kurama corrected its setup and skips Exa for local research.

## S14. Research cases and their runner (accepted, replay kit)

The proof for a change to how Shinobi researches (`improve/README.md`, step 6). Invented projects, run offline, in a `sound` and a `planted` variant, scored by a script against `expect/`.

- **Done.** `replay.py` with a Python case and a Terraform case, built for issue #9.
- **Open.** No case holds frozen public pages, a conflict between two sources or more than one repository.

- Issue #8 changed `SKILL.md` step 2, the policy and `brief.md` outside a cycle, on the owner's request. A case for it can compare `coverage` in `evidence.json` with the expected value.

## S15. Check the recorded messages against the conversation (open)

Step 1 relies on the model to capture every relevant user turn. A check that compares the recorded turns with the session transcript would show a missed correction. It needs a source of the transcript that the helper may read; find one before building anything.

## S17. Line numbers that match an editor (watch)

`read` splits lines with Python's `splitlines()`, which also breaks at a form feed and U+2028, so its line numbers can differ from an editor's in files that hold them (Fable, round 3). Unchanged since 5cc49aa.

## S16. Read each file once per validation (watch)

`check_local` reads a file once per citation; Tengu's experiment counted 12 reads for 12 citations of one file. Cache per validation pass when real runs show the cost.

## S18. Say how far an existing option meets the request (accepted, issue #8)

- **Problem.** Nothing told the researcher to look for an existing command, setting, helper or platform feature before new code, and an `alternative` did not say whether it meets the request.
- **Change.** The rule is in `research-policy.md`, the one file that Kurama reads too. An `alternative` may hold `coverage`: `full`, `partial` or `none`. The helper refuses the field without the request it answers and a source beyond the user's words, and prints `none` as "no confirmed match". Astra preferred prose only, because the helper cannot judge whether the value is right. The field stays for three things: the helper checks the value and its references, the brief always uses the same words, and a script can compare the value without reading the claim.
- **Check.** `test_existing_options`, `test_coverage_needs_a_request_and_a_source`, `test_full_pipeline`.
- **Open.** The helper cannot see that a search was restricted; only the policy asks for that gap. Kurama takes the field since 36c029f (its R28).

## S19. Follow a changed symbol or setting to its consumers through a local graph (accepted, issue #9; gain not shown)

- **Problem.** Issue #9. The researcher finds consumers by text search. That needs a guess for every new name on the way, and a common name brings hits that have nothing to do with the change.
- **Evidence.** The replay kit, with the skill at fb2a695 and no graph: eight of eight runs found every consumer, the second name and both planted gaps. So ordinary search is enough on small projects (10 to 17 files). A graph has to show its worth on a real project, in missed consumers or in cost, and it must not make these cases worse.
- **Design.** Agreed with Astra before any code. The helper reads the tracked Python and Terraform files anew for each query and keeps nothing, so no index can be stale or corrupt, and no file can reach a worktree. Every link names its source lines and is direct or inferred. A link that the source does not settle is an open end, never a path. A path through a Terraform module stays with the call that it came through: a setting of staging never reaches production. The graph gives no evidence ID, so a claim still needs `read`.
- **Why not an existing indexer.** Shinobi needs Python and Git and nothing else. The local indexers that cover both languages bring packages or a binary, a database of their own and, in one case, a daemon, and Shinobi would still have to apply its private-path rules and report what they left out. Look again when a third language is needed.
- **Check.** Offline fixtures for each rule above; the kit with the graph off and on; one public project of real size with the graph off and on.
- **Done.** `graph RUN consumers | dependencies | path`, `SHINOBI_GRAPH=off`. Compared with jedi 0.20.2 at the calls that jedi resolves to a function or class of the project, no link has a target that differs in file or name, in click, black and a sample of Django. Two kit runs and two Django runs with the graph on and off found the same consumers. With the graph, the Django sessions made 3 to 15 fewer tool calls, with no clear improvement in time or token use. A third run of each with the final wording of step 2 met every expectation.
- **Open.** A gain in what the researcher finds is not shown yet: the cases are too easy for search. Step 2 now asks the graph only for the names that make search hard, after these runs. A case where search misses a consumer, such as a common name or a value passed through two Terraform modules, would show it or close the idea. Kurama's researcher asks the graph through a tool of Kurama's own since 04b1693 (its R30). Its live runs showed no gain either: the release without the tool cited the same consumers.

## S20. Deny the edit tools while the skill's turn runs (accepted, issue #20)

- **Problem.** Issue #20. Shinobi promises to change no project file, and its skill denied only `Agent` and `WebSearch`. Kagami, Kurama, Tengu and `/add-skill` back the same kind of promise with a ban of the edit tools, and Kurama already starts this researcher without them. No brief is known in which the researcher edited a file.
- **Change.** The header of `SKILL.md` denies `Edit`, `Write` and `NotebookEdit` too. No step needs them: the helper writes the run, the evidence, the handoff and the feedback, and takes its input on stdin.
- **Limit.** Claude Code applies the header from the invocation of the skill to the end of that turn. A later turn of the same session, such as an answer to a blocking question or a rating, runs without the ban. `Bash` stays, because the helper needs it. The ban lowers the exposure and does not isolate the file system.

## S21. Run the kit's shell commands in the sandbox (accepted, issue #22)

- **Problem.** Issue #22. The runner approved thirteen command names. In two jobs and one probe, Claude Code 2.1.357 denied a helper command whose JSON stood in a here-document, so those jobs sealed no brief, and the runner reported a fault of the skill: `seals no brief`. In the probe, the approved `python3` wrote outside the job and reached the network, so the names did not stop either.
- **Change.** Every shell command is approved, and the runner asks Claude Code for its Bash sandbox: on, no retry outside it, an exit at the start when it fails its start check, and without the user and local settings files. A session takes its input as messages and gets its request only after it has reported, while it waited, that the sandbox is on, that no managed source delivers a policy and that no policy helper applies. The runner answers every question that a session asks with no. A session whose own first `init` event does not say that the sandbox is on, or of which the runner receives a further report of managed settings, gives no result. A denied helper command without a sealed brief fails the job by name and keeps no result file. A new result holds the Claude Code version.
- **Design.** Agreed with Astra before the first proof, corrected after her two reviews of the branch, and the reports before the request agreed with her before the third proof. A hook or a permission tool of the kit could approve single commands, but the kit runs in safe mode, which keeps the operator's own hooks and MCP servers out. Approval by name did not pass the reproduced command on Claude Code 2.1.357, which denied it because it could not check it before it ran. The sandbox's own automatic approval, with no approved command, gave the same denial.
- **Limit.** The sandbox was measured to stop one write outside the job and one fetch, on macOS. By the documentation a sandboxed command still writes to a temporary folder and a few others, and reads much outside the job: some credential locations are hidden, most files are not. Claude's file tools are outside the sandbox. Managed settings outrank the runner's. The two reports before the request are Claude Code's account of itself, and that the runner's settings are the ones in force is an inference from them: a managed source was never produced here. The guarantees hold for the reports that the runner's listener receives: without the report of the start there is no request, and a further report afterwards costs the session its result. A policy that arrives while a session works is seen only afterwards, and not at all when its event does not reach the listener. The kit runs only where Claude Code reports no managed policy source and no policy helper. On Linux the sandbox needs `bubblewrap` and `socat`; untried. The runner reads a helper command in the text of a call, where a simple command starts, by its path or by a variable that an earlier command of the same call set. It reads none in quoted text, in a here-document or in a comment, and none behind a shell function, an alias, `eval`, `xargs`, `sh -c`, `export` or a variable from an earlier call. So a denied helper behind one of these is judged as `seals no brief`, and the helper figure is no count of what ran.
- **Check.** The tests named in the ledger, and two full runs of the kit on the skill of `main`.
- **Later (watch).** Hide more from the sessions when a case needs it. Claude Code has settings that deny reads of named paths; they are untried here, and they have exceptions of their own. A waiting session also answered a control request that this change does not use, `get_settings`, with its effective settings and the source of each: read once in Claude Code 2.1.357 and in no documentation that was read. It would show the settings in force directly, if Claude Code comes to document it.
