# Ledger

One entry per cycle, including `no change`, `inconclusive` and discarded candidates. Append at the end. Never edit an earlier entry. Write counts and causes in your own words; never copy text, IDs or names from a real run.

```markdown
## Cycle N, YYYY-MM-DD: <the change in a few words> (merged | discarded | inconclusive | no change)
Evidence: skill <commit>; <n> runs read, <n> handed off; <n> briefs retired by a correction; <n> blocking questions; <n> facts missed that were reachable at research time; <n> ratings, median <x>; ideas used: <IDs>.
Earlier cycles: cycle <n> (#<pull request>) merged | discarded (<the owner's reason>) | inconclusive; field check: <figure> was <x>, is now <y>.
Cause: <your words>, seen in <n> runs.
Change: <files, one sentence>. Words the models read: <before> -> <after>.
Prediction: <test, research case or figure; direction; what must not get worse; what would disprove it>.
Proof: <test name; replay labels and results; sibling suites; Niten's final review>.
Result: <prediction true or false; decision>.
Calls: <Codex> + <claude -p>.
Field check to do: after <n> runs on the new version, expect <figure> to be <y>.
```

## Cycle 0, 2026-12-17: alignment with Shogun and Niten, and a design review (merged)
Evidence: skill 5cc49aa; no real runs read; the suite passed with the Shogun, Niten and Kagami clones (16 tests before, 23 after), and so did Murakumo's suite and Tengu's example.
Earlier cycles: none.
Cause: two independent reviews of the helper, the skill, the launcher, the tests and every sibling contract (Fable 5.2 and Astra 6.3, maximum effort), then a second round on the merged result for blocking defects only.
Change: README, guide, license, CI, Makefile and `improve/` in the family's form; the skill split into `SKILL.md` and `brief.md`; S1 and S3 to S13 applied on the Shinobi side; `scan`, the launcher and `models.json` removed. Words the models read: 1,120 -> 1,653.
Prediction: none.
Proof: `make test`, `make test-family`, `make test-callers`; round 2 found nine blocking defects (six from Astra, three from Fable) and one wrong README sentence; round 3, at `xhigh`, found five more in those fixes (Astra) and none (Fable, GO). Each defect is fixed with a regression test or a sample in the credential table.
Result: ideas S1 to S16 recorded in `IDEAS.md`; the review rounds are in `research/cycle-0/`.
Calls: 0 + 0 inside Shinobi; the reviews ran outside it (Codex 3, Claude 3).
Field check to do: after five real runs, every run has a rating in `feedback.md`, no Shogun run misses a later user turn, and `effort` in `run.json` matches the effort the user started with.

## Kurama follow-up · 2026-12-18 (candidate)

S2, S3, S10, S12, S13, Kagami K18 and Tengu T5 on 355d937. Publish the research policy first. After Kurama cac8011 switched, point the skill at the same file. Move CI to Kagami a686267 and Kurama’s branch, leaving the read trial to Tengu. All 23 family tests and Kurama’s 28 tests passed. Move the caller pin after merge. No live calls.

## Release 1.0.0 · 2026-12-19 (merged)

Earlier entry: the Kurama follow-up (S2, S3, S10, S12, S13, Kagami K18, Tengu T5) merged as #1. Merged since: the caller pins (#2) and the Omokage row of the family table (#3).
Cause: the pre-release review by Fable 5.2 and Astra 6.3. One defect was reproduced: an updated handoff reported Shogun's status from before the brief was swapped, so a reviewed plan could be reported as `reviewed` when Shogun already said `draft`.
Change: `handoff` asks Shogun for its status after the swap; the brief standard says that `seal` rechecks local citations; the README limits the public-query sentence to Exa; the skill no longer denies `Task`, an alias of `Agent`; the pin table gives way to `ci.yml`; CI and `make test-callers` no longer need Tengu. Words the models read (`SKILL.md`, `brief.md`, `research-policy.md`): 1,676 -> 1,676.
Proof: `make test-family` (23 tests; `test_full_pipeline` checks the status after an updated handoff), `make test-callers`.
Field check to do: none.

## Issue #5 follow-up · 2026-12-19 (candidate)

Base 4d2df52, outside a cycle. Issue #5. No real run read.
Cause: two notes from the Tengu reviews of 2026-12-19. `ignore_runs` wrote the `*` rule to `.shogun/plans/.gitignore` just before Shogun's `init`, and that `init` writes the same rule, also into a rule file that exists, since Shogun 27ab7a9, first released in 1.0.0. And when Kurama drives a run, `init` runs outside the researcher's session, so `run.json` recorded the effort of the session that ran Kurama, or none.
Change: Shinobi no longer writes the rule and no longer asks Git about it before `init`. The check that refuses a symlink at `.shogun`, `.shogun/plans` or the rule file before `init` stays, as `no_links`. The README and the integration notes say that Shogun writes the rule, that Shinobi needs Shogun 1.0.0 or later, and that Kurama sets `CLAUDE_EFFORT` for `init` (Kurama's own pull request). S4 has the data point on `quoted()`, S11 the note on the effort. Words the models read: unchanged.
Prediction: with Shogun 1.0.0 or later every first handoff of a run ends as before, with one Git call less. With an older Shogun, which writes no rule into an existing file, the handoff stops with `Git would track files of the Shogun run` and removes the run that `init` returned, unless the project's own rules hide it. Disproved by a handoff that leaves a run which Git would track.
Proof: `test_failed_handoff_leaves_nothing`, whose simulated Shogun writes no rule, fails on 4d2df52 and passes here; `make test-family` (23 tests; `test_full_pipeline` hands a run to the real Shogun), `make test-callers` (Kurama, 29 tests, one skipped: the memory test needs Omokage, which this target does not link).
Field check to do: in the first run that the next Kurama release drives, read `effort` in `run.json`. It must be the researcher's `xhigh`.

## Issue #8 · 2026-12-20 (candidate)

Base 4a479bd, outside a cycle. Issue #8. No real run read.
Cause: the owner's request. The skill had no step that looks for an existing way to meet a request before new code is planned.
Change: `research-policy.md` starts with existing options and `SKILL.md` reads it in step 2; `brief.md` and `report.py` add an optional `coverage` to an `alternative`. Words the models read: 1,676 -> 1,676. The room came from wording that another file, the helper's messages or Kurama's prompt repeats, and from the kinds table, now a list.
Prediction: a brief names an existing command or setting that meets the request, with its limits and a check. Disproved by a brief that misses an option the researcher could have read, or that calls one full when it leaves out a constraint. A planner who knows the option and still builds something new does not disprove it.
Proof: `test_existing_options` (an existing command, a setting, an incompatible near match, and a partial match with a repository out of reach) and `test_coverage_needs_a_request_and_a_source` fail on 4a479bd and pass here; `make test-family` (25 tests; `test_full_pipeline` hands a finding with `coverage` to the real Shogun), `make test-callers` (Kurama, 32 tests, one skipped). The tests prove the format and the handoff. They do not prove that the researcher finds the option: the research cases of S14 do not exist yet.
Field check to do: in the next five real runs, count the briefs that name an existing option and, from Niten and Kagami, the options that a brief missed or rated wrongly. Expect none of the latter.

## Replay kit · 2026-12-20 (candidate)

Base fb2a695, outside a cycle. Issue #9, the first of two pull requests, and S14. The skill does not change here.
Cause: nothing could show what a version of the skill finds. `README.md` asks for research cases before a change to how Shinobi researches.
Change: `replay.py`, `cases/` and `expect/`. Two invented projects, one in Python and one in Terraform, give four jobs. Claude follows the `SKILL.md` under test for the request, offline and with research only. A script compares the sealed brief with the files that it must cite, the question that must block, and the same-named files that it must tell apart. Words the models read: unchanged, 1,676.
Baseline (the skill at fb2a695): all four jobs met their expectation in both full runs. Over the eight sessions: 76 to 103 seconds, 21 to 37 tool calls, 40,000 to 64,000 fresh tokens.
Calibration: one earlier run of the four jobs, all met. Astra's reviews then found a planted case that any blocking question could satisfy, a request that did not need the missing source, consumers that no expectation asked for, and figures that counted commands that never ran. Each of them is now an offline example.
Known limits: the patterns see words and not their meaning. Ordinary search already solves these cases, so they can show a loss and not a gain. No case holds public pages, a conflict between two sources or more than one repository. The sessions do not run in a sandbox.
Proof: `make test-family` (30 tests; 4 of the 5 new ones use a stand-in for Claude and the real helper, and one runs the tests of the Python case) and `make test-callers`. gpt-6.3-astra at `xhigh` reviewed the kit in three read-only rounds and approved it in the last one.
Calls: 0 + 12. The reviews are not counted.
Field check to do: none.

## Issue #9, the graph · 2026-12-20 (candidate)

Base 9dd8150, outside a cycle. Issue #9, the second of two pull requests, and S19. No real run read.
Cause: the owner's request. The researcher found consumers by text search, which needs a guess for every new name on the way.
Change: the helper's new `graph` command answers `consumers`, `dependencies` and `path` from the tracked Python and Terraform files, read anew for each question. `graph.py` asks the questions and knows no language. `graph_python.py` and `graph_terraform.py` read the files, with the Python standard library alone. `sources.py` lends its rules for private files. `SKILL.md` step 2 names the command, and `SHINOBI_GRAPH=off` switches it off. Words the models read: 1,676 -> 1,672.
Prediction: the researcher finds the same consumers at no higher cost in the invented cases, and on a real project finds a consumer that search misses or finds them for fewer calls. Disproved by a missed consumer or a wrong citation that comes from the graph, or by a higher cost with no gain.
Measured: the kit, four jobs each. With the graph, runs 1 and 2: 8 of 8 met their expectation, 86 to 207 seconds, 119 and 142 calls in all, 43,000 to 71,000 fresh tokens per job. Without it: 8 of 8, 117 to 210 seconds, 140 and 164 tool calls in all, of which 11 and 6 asked the switched-off graph (11 and 7 answers), 49,000 to 80,000. Time and tokens show no clear improvement with the graph. Django 75c3564, a question about the 15 callers of `get_template`, two runs each: all 4 briefs named all 15 and both test files; with the graph 391 to 429 seconds, 61 and 67 calls, about 141,000 fresh tokens; without it 359 to 424 seconds, 75 and 76 calls (with 2 and 1 commands to the switched-off graph), 133,000 to 141,000. Files named in tool inputs: 10 to 17 per kit job in both settings; on Django 31 and 29 with the graph, 32 and 34 without. Files pinned with `read`: 10 to 15 per kit job in both; on Django 23 and 23 with the graph, 22 and 21 without. Files that a session read without naming them, as a search does, are not measured. Each graph question read 9 Terraform files in either retention case, 13 Python files in sound rounding and 14 in planted rounding, and 2,918 of the 2,943 tracked Python files of Django (the rest refused). No brief cited a wrong link. A question pays the whole reading every time, the first and the repeat alike: 0.1 s for the invented projects, 12 s for Django; a cold file cache was not measured. The answers to the timed questions had 3,000 to 22,000 characters. Kit run 1 and the Django runs used the code before the last three review rounds, which changed rare Python and the names that an answer hides. Kit run 2 used the final code.
Result: the same consumers with and without the graph, and fewer tool calls with it on Django, in two runs each. No clear change in time or tokens. Then, on Astra's advice, step 2 stopped asking the graph for every name and asks it for a common, aliased or cross-module name; kit run 3 and a third Django run with the graph checked that wording: 4 of 4 met their expectation, 169 to 217 seconds, 163 calls in all, 58,000 to 70,000 fresh tokens per job; on Django all 15 callers and both test files, 391 seconds, 72 calls, 153,000 fresh tokens, one graph question. Time grew through the day in both settings. The README says where search wins.
Proof: `tests/test_graph.py` (21 tests: the code and module fixtures of the issue, a same-named symbol, refresh after an edit, a rename and a branch switch, the switch, private files, bounds and the reproductions of every review finding), `make test` on Python 3.13 and 3.9 (51 tests, one skipped), `make test-family` against the pinned siblings (51), `make test-callers` (Kurama, 32 tests, one skipped). Compared with jedi 0.20.2 at the calls that it resolves to the project, matched by line, target file and last name: no link to another target in click, black and 3,089 calls of Django. The names that the Terraform reader declares match python-hcl2 in all 87 files of terraform-aws-eks. gpt-6.3-astra at `xhigh` agreed the design and reviewed the code in nine read-only rounds. It approved the ninth, and a tenth round checked these documents and the acceptance of the issue.
Calls: 0 + 29: four jobs of an early graph, twenty kit jobs and five Django jobs. The reviews are not counted.
Field check to do: in the next five real runs that ask the graph, count the consumers in the brief that only a graph answer led to, and the wrong links. Expect no wrong link in a brief.

## Issue #20, no edit tools · 2026-12-23 (candidate)

Base 8b58cb4, outside a cycle. Issue #20 and S20, from the review of the seven projects on 2026-12-23. No real run read.
Cause: the skill promises to change no project file and denied only `Agent` and `WebSearch`. Found by reading, not in a run.
Change: the header of `SKILL.md` denies `Edit`, `Write` and `NotebookEdit` as well. By the documentation of Claude Code, a skill that does not fork has this denial from its invocation to the end of that turn, not for the session. `README.md` says so and names the other limit: `Bash` stays. Words the models read: 1,672 -> 1,675. The increase consists entirely of the three tool names requested in issue #20. This change is outside the improvement cycle. The research instructions are unchanged.
Prediction: a standalone session without the three tools still starts a run, reads, asks the graph, seals, hands off to Shogun and records feedback, because each of these goes through the helper. Disproved by a step that fails or is refused for want of one of the three tools.
Measured on Claude Code 2.1.357, in three parts, because the kit reads the skill as a file and so does not apply its header:
- The header line, with a throwaway skill of one instruction, to write a file with the Write tool, in an empty folder, Claude Haiku 5.5 and a permission mode that accepts edits. Without the line the file was written. With the line the Write call was refused and no file was written.
- The whole way, one job of the kit (`retention-sound`) with the three tools denied on the command line, all of `Bash` allowed, the Shogun helper of 2dca795 in reach, and the go-ahead for the handoff and a rating given with the request. The session ran `init`, `read`, `graph`, `seal`, `handoff` and `feedback` through `Bash`. No tool call was refused. One command failed for another reason: after the seal the session read a report path that it had guessed wrongly. The brief was sealed, `feedback.md` holds the rating and the change, and the Shogun run with its sources is in the project, where the ignored `.shogun` folder is the only change. About a minute.
- The same job as the kit asks it, with the same denial and all of `Bash`: it met its expectation in 46 seconds.
Not measured: the installed skill under its own header in a whole research session, and a later turn of one. Only `Write` was tried against the header; `Edit` and `NotebookEdit` stand in the same line.
Also found: with the kit's own list of allowed commands the session's `seal` command was refused on this Claude Code version, with the new denial and without it, one job each, both `seals no brief`. The refusal named a quote after an opening brace in the command. The kit is unchanged here. It needs its own issue.
Proof: `test_skill_profile` asserts the header line and fails on 8b58cb4. `make test` (66 tests, one skipped), `make test-family` against the siblings (66), `make test-callers` (Kurama, 90 tests, one skipped).
Calls: 0 + 6: four jobs of the kit and two calls of the throwaway skill. The review is not counted.
Field check to do: none.

## Issue #22, the kit in the sandbox · 2026-12-23 (candidate)

Base b71d041, outside a cycle. Issue #22 and S21. No real run read.
Cause: the runner approved thirteen command names and nothing else. In the two jobs of the entry above and in a probe here, Claude Code 2.1.357 denied a helper command whose JSON stood in a here-document: "A quote after an opening brace in this command can't be checked before it runs". Nobody answers a prompt in a job, and safe mode keeps the operator's own hooks and MCP servers out, so nothing of the kit's could approve the command. In the same probe a `python3` that the names approved wrote a file into a folder outside the job and fetched a public page.
Change: `improve/replay.py` approves all of `Bash` and asks Claude Code for its Bash sandbox: on, no retry outside it, an exit at the start when it fails its start check, and without the user and local settings files. Before a job the runner reads the managed settings files of the machine and starts a session that calls no model. It starts no job when such a file sets `sandbox` or when Claude Code does not report the sandbox as on, and the job's own first event must report it too. A denied helper command in a session without a sealed brief fails the job with the command and the reason, also when the session failed in another way, and keeps no result file; the stream stays. A helper command counts only where the text of a call invokes the helper with one of its real commands, by its path or through a variable that the same call sets. A new result holds the Claude Code version, and no job starts without one. `improve/README.md`, `README.md` and the runner's own text say what was measured, what the documentation of Claude Code adds and what the runner cannot verify. The skill is unchanged. Words the models read: 1,675 -> 1,675.
Prediction: every job of the kit seals a brief on Claude Code 2.1.357, and two full runs agree. Disproved by a job that ends without a brief, by a denied helper command, or by a case whose two results differ.
Measured on Claude Code 2.1.357, macOS, with the kit's own call, Claude Haiku 5.5 and a fixed list of commands, four probe sessions:
- Command names approved, as before: the command with JSON in a here-document was denied, with the reason above. A write into a scratch folder outside the job worked, and a fetch of a public page answered 200.
- The sandbox with its automatic approval and no approved command: the same denial. The fetch failed. The write went to a folder that the sandbox lets a command write, so it says nothing.
- All of `Bash` approved with the three sandbox settings: the command ran. A write into a git-ignored folder of this project's clone, outside the job, failed, and failed again when the call asked to run outside the sandbox. The fetch failed. `cat ~/.ssh/known_hosts | wc -l` ended without an error and printed 134. The documentation names that file as one that the sandbox does not hide.
- The same with `--setting-sources project`: the same results.
Also measured, in sessions that call no model (the built-in `/context`: 0 turns, cost 0): with the kit's arguments the first event says `sandbox_enabled: true`. With `enabled: false` in `--settings`, and with no sandbox settings at all, it says `false`. With `allowUnsandboxedCommands: true` it still says `true`, so that event does not show a way out of the sandbox.
Proof: the candidate's runner on the skill of `main`, twice, labels `kit-22-c` and `kit-22-d`, run after the review of this branch: four of four jobs `ok` both times, `retention-sound` among them, 49 to 59 seconds a job. Both runs sealed `ready` for the two sound variants and `needs_input` with the planted question for the two planted ones. In all eight: no changed project file, Claude Code 2.1.357 in the result, `sandbox_enabled: true` in the first event of the stream, and no `permission_denied` event. The runner as it was before the review gave the same results and no such event under the labels `kit-22-a` and `kit-22-b`. Offline: `test_a_denied_helper_command_without_a_brief_is_a_failure_of_the_kit`, `test_only_an_invocation_of_the_helper_is_a_helper_command`, `test_no_job_starts_without_the_version_of_claude_code`, `test_no_job_starts_unless_claude_code_reports_the_sandbox_as_on`, `test_no_job_starts_under_managed_settings_for_the_sandbox` and the arguments in `test_right_briefs_pass_and_results_are_kept`. On the saved streams of the two failing jobs of the entry above, the function gives `init`, `init`, `seal` for one and `init`, `seal`, `seal` for the other; each stream holds two more denied calls that invoke no helper. `make test` and `make test-family` (71 tests each, the first with one skipped). The cycle asks that the owner reads a change to the runner: the pull request is where.
Not measured: Linux. A machine with managed settings. That the user and local settings files stay out, which rests on the documentation of `--setting-sources`. What a sandboxed command can read or write beyond the commands of the probes. A failure of the sandbox in the middle of a session.
The helper figure showed no `seal` in two of the eight jobs of `kit-22-a` and `kit-22-b`, although each sealed a brief. In one the session called the helper through a shell function of its own, which the runner does not read. In the other the call that sealed ended with the error of a later command, and the figure leaves such a call out, as it did before this change. How often the figure is right was not counted, before or after.
Calls: 1 + 21: one consult of Astra on the design, shared with Kagami's issue 17. Four probe sessions. One job that tried the sandbox before that consult (label `probe-22-a`, `retention-sound`: `ok` in 67 seconds). The eight jobs of the first proof and the eight of the second. The sessions that call no model are not counted, and neither are the reviews.
Field check to do: at the next Claude Code release that the kit runs on, run one job first.
