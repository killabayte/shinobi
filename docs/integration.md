# Integration

What the sibling projects rely on. Change any of it only together with the sibling, and keep the tests in `tests/test_shinobi.py` that name it.

## Helper commands

Run `python3 skills/shinobi/scripts/shinobi.py COMMAND` from the project. Every command prints one JSON object. An error exits with code 2 and a one-line `shinobi: ...` message on stderr.

| Command | Input | Output |
| --- | --- | --- |
| `init [--repo ROOT ...] [--offline] [--json]` | stdin: the request, or with `--json` an array of `{"original", "english"}` turns | `run`, `repos`, `turns`, `offline`, `effort` |
| `turn RUN [--json]` | stdin as for `init` | `turns`, and `shogun_run` when the turn went into the exported Shogun run. Retires the current brief. Refuses, and records nothing, when that run is missing, busy or cannot take the turn. |
| `read RUN REPO PATH START END` | none | `{"L<n>": {repo, path, start, end, sha256, excerpt}}`, numbered in call order |
| `seal RUN` | stdin: the brief JSON in [brief.md](../skills/shinobi/brief.md) | `status` (`ready` or `needs_input`), `blockers`, `unquoted`, `report`, `evidence` |
| `handoff RUN [--shogun PATH]` | none | `shogun_run`, `reused`, `updated`, `next`; `reviewer` on a new run; `shogun_status` on an update |
| `status RUN` | none, and takes no lock | `turns`, `repos`, `offline`, `local`, `revision`, `stale`, `shogun_run`, `shogun_copies`, `created`, `effort`, `feedback` |
| `feedback RUN` | stdin: `{"rating": 1-5, "change": "..."}` | `feedback`, `rating`, `revision` |
| `detach RUN` | none | `detached`: the Shogun run the next handoff will no longer update |

`SHINOBI_HOME` selects the run directory (default `$XDG_STATE_HOME/shinobi` or `~/.local/state/shinobi`). `SHINOBI_OFFLINE=1` makes `init` local-only and refuses to continue an online run. `SHINOBI_SHOGUN` selects `shogun.py`.

## Files

- Read `skills/shinobi/research-policy.md` whole: how to look for an existing way to meet the request, and the public research rules.

- `RUN/report-*/report.md` and `evidence.json` (`"schema": "shinobi/v1"`; fields are only added): the sealed brief. `evidence.json` also records the `run` ID, `sealed_at`, `skill` (a SHA-256 of the instructions and helper code that sealed it), each repository's `head` at the seal, `committed` for each local source and an optional `quote` for each public one. A finding of kind `alternative` may hold `coverage` (`full`, `partial` or `none`): how far an existing option meets the request. `seal` then wants a T source and one other source in `refs`, and `report.md` shows it as `**Alternative, full coverage**`, `partial coverage` or `no confirmed match`. A finding without the field reads as before.
- In the Shogun run: `sources/shinobi/report.md` and `sources/shinobi/evidence.json`, byte for byte the sealed files; one `sources/` link per cited local file, made by Shogun's own `init --source` and, for a later brief, `source RUN FILE...`; the first turn as `task.md`; later turns as Markdown quotes at the end of `## Clarifications (exact, in English)` in `context.md`, so that no user text can open a new `## ` section. A turn added after the handoff is written there at once.
- Nothing in `.shogun/plans/.gitignore`: Shogun's `init` writes its last rule `*`, from Shogun 1.0.0. Before `init`, Shinobi refuses a symlink at `.shogun`, `.shogun/plans` or that file. `git check-ignore` must confirm every file of the run before Shinobi writes into it, so with an older Shogun, which writes no rule into an existing file, the handoff stops and removes the run that `init` returned, unless the project's own rules hide it. Shinobi writes only while it holds Shogun's run lock (`RUN/.lock`), refuses symlinks inside the run, swaps the two brief files in as one folder, and on a later brief removes the source links it made for files the brief no longer cites, after Shogun has registered the new ones.

## What each sibling uses

| Sibling | Uses |
| --- | --- |
| Shogun | Shinobi calls its `init --source FILE` and `source RUN FILE...`, and edits the three seeded headings `## Binding sources`, `## Background` and `## Clarifications (exact, in English)`. Shinobi finds them as Shogun does, by lines that start with `## `. If they change, `handoff` stops and removes the run it just made, and `turn` refuses until the run is repaired or deleted. Shogun's review fingerprint covers `context.md` and `sources/`, which is what sends a corrected run back to draft. |
| Niten, Kagami | Nothing directly. They read the Shogun run. Kagami's `RESEARCH_GAP` verdict means: run Shinobi again. |
| Kurama | Calls `init --json`, `read`, `seal` and `handoff`, and `feedback` for a rating of the whole run. Sets `CLAUDE_EFFORT` to its researcher's effort for `init`, which runs outside that session. Compares each excerpt before sealing and reads the whole policy. From 36c029f its researcher may give an `alternative` a `coverage`, and its prompt repeats the references that `seal` wants for it: a change to that rule needs a change there. The public preflights are `tools/exa.py` → `require()` for online runs and `skills/shinobi/scripts/sources.py` → `clean(text, label)` before saving user input. |
| Tengu | Reviews this repository. `examples/shinobi_reads.py` imports `report.check_local`, `sources.read`, `sources.selection` and `sources.repository`. |

Shinobi sets only its own model and effort, in the skill's frontmatter. Shogun, Niten and Kagami keep their own model settings; Kurama sets them for the whole chain.

## Tested revisions

[CI](../.github/workflows/ci.yml) is the pin list. To move a pin, run `make test-family` and `make test-callers` against the new sibling commit, then update the workflow in the same pull request.
