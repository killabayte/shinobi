# Shinobi, round 3: final readiness (Fable 5.2)

**No blocking finding at 34951d4.** No model was called and nothing was pushed.

## What I checked

- **Suites.** `make test` (21 tests, the pipeline test skipped), `make test-family` (21, none skipped) and `make test-callers` (Murakumo 27, Tengu's example) pass. The pull request's CI check `test` succeeded on 34951d4 (read with `gh pr view`).
- **Round-2 fixes.** I ran them again with disposable repositories, the pinned Shogun and Niten, and simulated providers:
  - Astra 1: a symlinked `sources/shinobi` or `context.md` stops `turn` and `handoff`. The project files stay intact and the turn is not recorded.
  - Astra 2: a turn that holds the Clarifications heading arrives as a quote. Shogun returns to `draft` and Niten refuses to start.
  - Astra 3: a dropped citation removes its link, and a removed link is restored, not reused. An update while Shogun's lock is held fails safe: Shogun goes to `draft` and the next handoff completes.
  - Astra 4: a Shogun wrapper that edits the sealed report during `source` gets "Report changed". The Shogun copy stays as it was.
  - Astra 5 and 6: covered by the suite's own cases (an ignore file with later negations, internal-only evidence).
  - Fable 1 and 2, through Murakumo's real CLI with a simulated researcher: a fact on T1 alone, plus a Terraform file with `password = var.db_password`, reaches `awaiting_approval`. The fact is recorded as a requirement.
  - Fable 3: the credential table passes in both directions. Whole-file refusals stay at 1 of 652 standard-library modules.
  - Fable 4: `README.md:75` is correct now.
- **The skill as a model reads it.** `SKILL.md`, `brief.md` and the helper agree, except for item 1.

## Not blocking: five small fixes

1. **`skills/shinobi/brief.md:27` contradicts `report.py:45-52`.**
   - "The same five fields" points at the W1 list: locator, version, access date, quote, note. The helper requires `title`, `locator`, `version`, `accessed` and `note`, and drops a `quote` on an internal source without saying so.
   - Reproduction: an I1 with the five listed fields gives `shinobi: 'title'`. With `title` added it seals, and the quote is in neither file nor in `unquoted`.
   - The sample JSON shows `title`, so a model recovers in one retry.
   - Fix: name the five fields in line 27 and say that a quote is not kept for internal material.

2. **`shinobi.py:269-270`: a refused new run stays behind.**
   - The `needs_input` check sits before the `try` that removes a half-made run.
   - Reproduction: with `SHOGUN_REVIEWER=" "`, two `handoff` calls leave two Shogun runs that hold `task.md`. Git ignores them, so nothing leaks.
   - `README.md:63` says such a run is removed, and `test_failed_handoff_leaves_nothing` covers only the heading failure.
   - Fix: move the `needs_input` test inside the `try`. Keep the parent-folder test outside.

3. **`sources.py:23-25` passes letter-only values that 5cc49aa refused.**
   - Of 40 further invented samples, 12 that the old pattern refused now pass. Examples: `db.password=correcthorsebattery` (a dotted key defeats the line-start anchor), `password: SuperSecretValue # prod`, `--password=correcthorsebattery`, and "Use password=correcthorsebattery for the staging DB." in a user turn.
   - This follows the rule recorded in S6, which I proposed in round 2.
   - I tried the obvious widening (a dotted key prefix and a trailing comment). It caught 4 of 9 and refused 3 more Python modules, so do not widen it in this pull request.
   - Fix: record these samples in S6 as known misses.

4. **`shinobi.py:153-156` rewrites a tracked ignore file that already works.**
   - Reproduction: commit `.shogun/plans/.gitignore` with `*` and `!.gitignore`. `git check-ignore` already ignores every run there. The handoff still appends `*`, and `git status` shows the file as modified.
   - Fix: append only when `git check-ignore` does not ignore a probe path.

5. **Wording.**
   - `docs/integration.md:15` and `SKILL.md:46`: `shogun_status` is always `null` on a new run, because Shogun's `init` returns no status.
   - `improve/README.md:12` says S1 to S10. The list ends at S16.
   - `SKILL.md:14`: "The README" is ambiguous inside the user's project. Give the start line itself.

## For the backlog

`sources.py:82` counts a form feed and U+2028 as line ends, so `read` numbers lines differently from an editor in files that hold them. This is unchanged since 5cc49aa.

## Files

Reproductions are in `_work/` (`t1.py` to `t11.py`, with the harness `h.py`).

**GO**
