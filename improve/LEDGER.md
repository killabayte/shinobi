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
