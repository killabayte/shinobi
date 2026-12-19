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
