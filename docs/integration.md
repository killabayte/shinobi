# Integration

What the sibling projects rely on. Change any of it only together with the sibling, and keep the tests in `tests/test_shinobi.py` that name it.

## Helper commands

Run `python3 skills/shinobi/scripts/shinobi.py COMMAND` from the project. Every command prints one JSON object. An error exits with code 2 and a one-line `shinobi: ...` message on stderr.

| Command | Input | Output |
| --- | --- | --- |
| `init [--repo ROOT ...] [--offline] [--json]` | stdin: the request, or with `--json` an array of `{"original", "english"}` turns | `run`, `repos`, `turns`, `offline`, `effort` |
| `turn RUN [--json]` | stdin as for `init` | `turns`, and `shogun_run` when the turn went into the exported Shogun run. Retires the current brief. Refuses, and records nothing, when that run is missing, busy or cannot take the turn. |
| `read RUN REPO PATH START END` | none | `{"L<n>": {repo, path, start, end, sha256, excerpt}}`, numbered in call order |
| `graph RUN consumers NODE`, `graph RUN dependencies NODE`, `graph RUN path FROM TO`, each with `[--depth 1-30] [--limit 1-500]` | none, and takes no lock | `status` `off` comes with a `note` alone. Otherwise `question`, `note`, `repos` with each `head`, `coverage` and `status`: `unknown` (with `hint`) or `ambiguous` (with `candidates`) adds `name`; `ok` or `no path` adds `node`, `defined`, the rows under `consumers` or `dependencies` (at most `--limit`) or the path under `links`, `open_ends`, and `sha256_starts` of the files that `defined` and the links cite. Records nothing and gives no evidence ID. |
| `seal RUN` | stdin: the brief JSON in [brief.md](../skills/shinobi/brief.md) | `status` (`ready` or `needs_input`), `blockers`, `unquoted`, `report`, `evidence` |
| `handoff RUN [--shogun PATH]` | none | `shogun_run`, `reused`, `updated`, `next`; `reviewer` on a new run; `shogun_status` on an update |
| `status RUN` | none, and takes no lock | `turns`, `repos`, `offline`, `local`, `revision`, `stale`, `shogun_run`, `shogun_copies`, `created`, `effort`, `feedback` |
| `feedback RUN` | stdin: `{"rating": 1-5, "change": "..."}` | `feedback`, `rating`, `revision` |
| `detach RUN` | none | `detached`: the Shogun run the next handoff will no longer update |

`SHINOBI_HOME` selects the run directory (default `$XDG_STATE_HOME/shinobi` or `~/.local/state/shinobi`). `SHINOBI_OFFLINE=1` makes `init` local-only and refuses to continue an online run. `SHINOBI_SHOGUN` selects `shogun.py`. `SHINOBI_GRAPH=off` makes `graph` answer `"status": "off"` to every question.

## Dependency graph

A NODE is `REPO:path` for a file, `REPO:folder` for a Terraform module, either one with `::name` for what it defines, or a name alone. `REPO:` may be left out for the first repository. A file, a class and a module call stand for everything in them. A path runs from the user to what it uses.

- A link has `kind`, `at` (the use first, then each import or second name that leads to the definition), `also` for further uses and, when it rests on an assumption, `inferred`. A row of `consumers` or `dependencies` adds `n`, `node` and `via`, the row that it continues (0 is the question), and `call` for the Terraform module call that it is inside of. A link of a path has `source` and `target` instead.
- An entry of `open_ends` is a use that the source does not settle, with `why`. `for` holds the row that it could change. It is never part of a path.
- `cut`, `beyond_limit`, `open_ends_not_shown` and `coverage` say what the answer leaves out. `coverage.read` counts the files passed to each reader, `not_parsed` lists those that it could not parse, and `unsupported` lists eligible files that no reader parses. `refused` counts by rule the files that the graph screened and refused, and `other_file_types` the 20 most common other suffixes with their files, which the graph does not open. `not_shown` counts what each list leaves out beyond 20. No open end and no run-time name repeats the name of a tracked file that the graph did not open: such a text says `not shown`, with its place. The question and a node that the graph does not know are repeated as given.
- The questions do not depend on how the links are found. `graph.py` answers them and knows no language. A reader, such as `graph_python.py`, gets the text of the files and returns nodes, links, open ends and the files that it could not parse. Another reader or an outside indexer can take its place.

What the graph does not know, so that a search has to cover it:

- **Python.** The type of a variable: a method of an object whose class the source does not name is an open end. Names in plain strings, such as `mock.patch("a.b")`, `__all__`, URL configurations and settings that list modules. A call to a decorated function leads to the function as written, whatever the decorator returns. `getattr` with a literal name is an open end that a question about that name finds, shown as `getattr(...)`; `getattr` with a computed name, `import_module`, `eval` and `exec` are listed under `run_time_names`. A function that calls itself has no link to itself.
- **Values that move.** A function that sets a global name gives the name an inferred link to the whole function. A method that sets `self.rate`, where the class sets `rate` too, has no such link: it is listed among the consumers of `rate` with kind `assigns`.
- **Rare Python.** A base class that the graph cannot read can turn a name that the first base defines into an open end. After `a.f = print`, a later `from a import f` in the same file still leads to the old `f`. When `p/__init__.py` brings `send` with `import *` and `p/send.py` exists too, `from . import send` may lead to the file. When `p/__init__.py` only annotates `sender` and `p/sender.py` exists, `from p import sender` leads to the annotation and not to the module. An assignment expression inside an annotation target, such as `t[(rate := other)]: int`, is not seen as a binding. The memory for a chain of re-exports grows with the square of its length.
- **Terraform.** Native `.tf` files only: `.tf.json`, override files, `.tftest.hcl` and `.tofu` are counted under `unsupported`. A provider that a module gets without naming it is an open end at the provider's declaration, so a question about the resource that uses it may not show it. A module from a registry or a Git address is outside.
- **Time.** Every question reads all tracked Python and Terraform files again and pays the whole time, the first one and each repeat alike. On a laptop: 0.4 s for terraform-aws-eks (87 tracked `.tf` files), 0.7 s for click (91 tracked `.py` files), 2.4 s for black (478) and 12 s for Django (2,943). A cold file cache was not measured.

`skills/shinobi/scripts/explore.py` and its page (`view.html`, `view.js`, `view.css`) are for people: see [explore.md](explore.md). No command of the helper, no instruction for the model and no sibling uses them. They import `graph` and `sources`.

## Files

- Nothing from `graph`: it writes no file and keeps nothing between questions. `explore.py` writes no file either; `serve` keeps one reading in memory until Refresh or Ctrl-C.
- Read `skills/shinobi/research-policy.md` whole: how to look for an existing way to meet the request, and the public research rules.

- `RUN/report-*/report.md` and `evidence.json` (`"schema": "shinobi/v1"`; fields are only added): the sealed brief. `evidence.json` also records the `run` ID, `sealed_at`, `skill` (a SHA-256 of the instructions and helper code that sealed it), each repository's `head` at the seal, `committed` for each local source and an optional `quote` for each public one. A finding of kind `alternative` may hold `coverage` (`full`, `partial` or `none`): how far an existing option meets the request. `seal` then wants a T source and one other source in `refs`, and `report.md` shows it as `**Alternative, full coverage**`, `partial coverage` or `no confirmed match`. A finding without the field reads as before.
- In the Shogun run: `sources/shinobi/report.md` and `sources/shinobi/evidence.json`, byte for byte the sealed files; one `sources/` link per cited local file, made by Shogun's own `init --source` and, for a later brief, `source RUN FILE...`; the first turn as `task.md`; later turns as Markdown quotes at the end of `## Clarifications (exact, in English)` in `context.md`, so that no user text can open a new `## ` section. A turn added after the handoff is written there at once.
- Nothing in `.shogun/plans/.gitignore`: Shogun's `init` writes its last rule `*`, from Shogun 1.0.0. Before `init`, Shinobi refuses a symlink at `.shogun`, `.shogun/plans` or that file. `git check-ignore` must confirm every file of the run before Shinobi writes into it, so with an older Shogun, which writes no rule into an existing file, the handoff stops and removes the run that `init` returned, unless the project's own rules hide it. Shinobi writes only while it holds Shogun's run lock (`RUN/.lock`), refuses symlinks inside the run, swaps the two brief files in as one folder, and on a later brief removes the source links it made for files the brief no longer cites, after Shogun has registered the new ones.

## What each sibling uses

| Sibling | Uses |
| --- | --- |
| Shogun | Shinobi calls its `init --source FILE` and `source RUN FILE...`, and edits the three seeded headings `## Binding sources`, `## Background` and `## Clarifications (exact, in English)`. Shinobi finds them as Shogun does, by lines that start with `## `. If they change, `handoff` stops and removes the run it just made, and `turn` refuses until the run is repaired or deleted. Shogun's review fingerprint covers `context.md` and `sources/`, which is what sends a corrected run back to draft. |
| Niten, Kagami | Nothing directly. They read the Shogun run. Kagami's `RESEARCH_GAP` verdict means: run Shinobi again. |
| Kurama | Calls `init --json`, `read`, `seal` and `handoff`, and `feedback` for a rating of the whole run. Sets `CLAUDE_EFFORT` to its researcher's effort for `init`, which runs outside that session. Compares each excerpt before sealing and reads the whole policy. From 36c029f its researcher may give an `alternative` a `coverage`, and its prompt repeats the references that `seal` wants for it: a change to that rule needs a change there. From 04b1693 it reads the alternatives that hold a `coverage` from `evidence.json` for its checkpoints, and asks `status` whether such an option still stands: `revision.dir` has to name the brief that it shows, and `stale` must hold neither `report` nor a source that the option cites. Its researcher still runs without Bash. Kurama gives its researcher a `graph` tool for a research call when `skills/shinobi/scripts/graph.py` exists, Claude Code is outside safe mode and `SHINOBI_GRAPH` is neither `off`, `0` nor `no` (case-insensitive). On the first question the tool starts a run of its own with `init --offline` for the same repositories. It passes on `consumers`, `dependencies` and `path` questions with `--depth` and `--limit`, returns each answer whole and removes the run at the end. A failed call or an `off` reply gives `unavailable`, and research continues with ordinary search. A change to that file's name or to those replies needs a change there. From 3f3776c it recognizes two refusals of `read` by the wording at the end of the error message, including the advice. They are `shinobi: PATH holds a possible credential. Cite it as internal evidence (I1) by path and line, without the value.` and `shinobi: PATH matches a private path rule. Cite it as internal evidence (I1) by path and line, without the value, or ask the user.` After either refusal it gives its researcher the reason and researches once more by itself, once until a brief is ready and within its call and repair limits. A second refusal, a reached limit or a refusal that no longer matches pauses the run. Change this wording and Kurama's pattern together. The public preflights are `tools/exa.py` → `require()` for online runs and `skills/shinobi/scripts/sources.py` → `clean(text, label)` before saving user input. |
| Tengu | Reviews this repository. `examples/shinobi_reads.py` imports `report.check_local`, `sources.read`, `sources.selection` and `sources.repository`. |

Shinobi sets only its own model and effort, in the skill's frontmatter. Shogun, Niten and Kagami keep their own model settings; Kurama sets them for the whole chain.

## Tested revisions

[CI](../.github/workflows/ci.yml) is the pin list. To move a pin, run `make test-family` and `make test-callers` against the new sibling commit, then update the workflow in the same pull request.
