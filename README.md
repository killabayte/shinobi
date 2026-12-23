[![Shinobi research guide](media/shinobi-cover.webp)](https://killabayte.github.io/shinobi/)

# Shinobi

Shinobi researches a change in Claude Code before [Shogun](https://github.com/killabayte/shogun) plans it. Claude Opus follows the change through your repositories and checks public sources with Exa. The result is a short brief in which every claim points to its evidence. Shogun plans from it, and [Niten](https://github.com/killabayte/niten) implements the reviewed plan.

[Interactive guide](https://killabayte.github.io/shinobi/#walkthrough) · [Offline guide](https://github.com/killabayte/shinobi/archive/refs/heads/gh-pages.zip) · [Quick start](#quick-start) · [Settings](#settings) · [Integration](docs/integration.md)

## Quick start

You need Python 3.9 or later, Git and Claude Code on macOS or Linux, and the [Shogun skill](https://github.com/killabayte/shogun#quick-start), 1.0.0 or later, for planning.

```sh
git clone https://github.com/killabayte/shinobi.git
cd shinobi
python3 install.py
```

The installer links `~/.claude/skills/shinobi` (or `$CLAUDE_CONFIG_DIR/skills/shinobi`) to this clone and tells you whether the [official Exa plugin](https://exa.ai/claude) is ready. Keep the clone in place. Public research needs the plugin: install it with `claude plugin install exa@claude-plugins-official`, enable it in `/plugin` and sign in with `/mcp`. Local-only research works without it.

Open Claude Code in the project you want to study and describe the change. `/shinobi` runs that turn on Claude Opus 5.6 at `high` effort. To keep the profile for the whole session, start Claude Code with it:

```sh
claude --model claude-opus-5-6 --effort high
```

> /shinobi Research the ingress controller upgrade in this repo and ../platform-config. Use my earlier rollout constraints. Check the upstream version matrix and find a rollback check.

> /shinobi Research only. Work offline. Find out how the staging timeout reaches the rendered manifest.

## How a brief becomes ready

```mermaid
flowchart TD
    T["Your request and corrections"] --> L["Opus pins local evidence"]
    L --> W["Opus checks public sources with Exa"]
    W --> S["The helper seals the brief"]
    S -->|Blocking question| U["You answer in the conversation"]
    U --> L
    S -->|A cited file changed| L
    S -->|Ready| H["A Shogun draft with the brief"]
    S -. Research only .-> R["The brief and its path"]
```

1. **Your request.** Shinobi records your first message and every later correction in order, with an exact English translation. A later correction wins. Shinobi sees only this conversation: give it as text anything else that matters.
2. **Local evidence.** Opus first looks for [a way the project already has](#can-the-project-already-do-this) to meet the request. It searches the repositories you name and pins each decisive line range with a hash of the whole file. Every repository gets a citation or a reason why it has none.
3. **Public sources.** Opus searches with Exa, opens the primary sources and records their versions and access dates. A search result alone proves nothing. Only generic, public questions go to Exa.
4. **The brief.** Every finding names its sources. A fact needs evidence from a file or a source, not only your words. A blocking question, a changed file or an edited report stops the handoff. Your answer retires the old brief.
5. **Handoff.** Shinobi starts a Shogun run in the first repository with your task, your corrections and the brief, and gives you the command that continues it. Shogun's own review and approval apply. The handoff never starts Niten. A correction you add later goes into the same Shogun run at once, so the plan must be reviewed again, and the next brief replaces the old one there.

At the end, Shinobi gives you a short card in your language and asks you to rate the brief from 1 to 5. It writes its files in English.

## Can the project already do this?

Before Shogun plans new code, the brief names the commands, settings, project helpers and supported platform features that could meet your request. Each one says what it covers, where it stops and how to check it:

| In the brief | Meaning |
| --- | --- |
| **Alternative, full coverage** | It meets every constraint of the request. |
| **Alternative, partial coverage** | It meets a useful part. The finding names what is missing. |
| **Alternative, no confirmed match** | It does not meet the request. The finding names what rules it out, such as a feature that needs a newer version than the project pins. |

None of these says that nothing exists: each speaks for what Shinobi inspected. If part of the search was out of reach, such as a service in a repository that this machine does not have, the brief asks about it under "Remaining uncertainty" and names the decision it could change. A question marked as blocking stops the handoff. A repository you name must be here: without it, Shinobi does not start a run or seal its brief. Shinobi does not choose: Shogun decides whether to reuse, extend or build.

For example, ask in a [Kurama](https://github.com/killabayte/kurama) checkout for the tokens and the reported cost per skill for one run. Before, nothing told the researcher to look for an existing command, so a brief could hold only the request:

> **Requirement** [T1] The user wants the tokens and the reported cost per skill for one run. Shogun plans a report.

Now it answers the question first:

> **Alternative, full coverage** [T1, L1, L2] `retro ID --text` prints a table with the tokens and the reported cost of each skill for one run. A number that no client reported shows as `?`. No new code. Check: run it on a finished run and compare the table with the JSON of `retro ID`.

Ask for an export across all runs, and the same command covers a part:

> **Alternative, partial coverage** [T1, L1, L3] `retro ID` prints these numbers as JSON, for one run at a time. Missing: the loop over the runs, the sum and the file. Check: call it for two IDs from `list` and add up one skill by hand.

The "before" line is an illustration. The other two come from briefs that the helper sealed against Kurama at commit `d946a21`.

## What depends on this?

A change to a function, a module or a setting can break code that never names it: a package gives it another name, or a Terraform output carries it into another folder. The researcher can ask the helper who uses a name, what it uses, and how two places are connected:

```sh
python3 skills/shinobi/scripts/shinobi.py graph RUN consumers boxoffice/money.py::settle
python3 skills/shinobi/scripts/shinobi.py graph RUN consumers modules/queue::var.retention_seconds
python3 skills/shinobi/scripts/shinobi.py graph RUN path evening boxoffice/money.py::settle
```

The last command answers for the [invented box office](improve/cases/rounding/project) that the evening report gets its amount through `refund`, which knows `settle` under another name. Each step names the lines of the call, of the import and of the second name:

> `report.py::evening` calls `refunds.py::refund` · `report.py:8`, `report.py:3`
> `refunds.py::refund` calls `money.py::settle` · `refunds.py:9`, `refunds.py:1`, `pricing/__init__.py:2`

- **Leads, not evidence.** An answer only says where to look. A claim in the brief still needs lines that `read` pinned.
- **Direct, inferred, open.** A link is direct when the source leaves one choice. When it rests on an assumption, such as a method called on `self`, the link names the assumption. A use that the source does not settle, such as a method of an object of unknown type, is listed as an open end with the reason, and no path goes through it.
- **One call at a time.** A path through a Terraform module stays with the module call that it came through, so a setting of staging does not show up in production. A link says what the configuration declares. It does not say what a controller deployed.
- **Nothing to refresh.** Every question reads the tracked files again as they are, and nothing is stored. A new branch, a renamed file or an edit a second ago is in the answer, and no index can go stale or end up in your change. The price is time, at every question: about 0.1 s for the invented projects, 0.4 s for [terraform-aws-eks](https://github.com/terraform-aws-modules/terraform-aws-eks) (87 tracked `.tf` files), 0.7 s for click (91 tracked `.py` files), 2.4 s for black (478) and 12 s for Django (2,943).
- **What it reads.** Python and Terraform (`.py` and `.tf`) in the repositories of the run, with the same rules for private files as `read`. Names in plain strings, types of variables, other languages, Terraform override and JSON files and a provider that nothing names stay out. Each answer counts the files that it read and refused, and the kinds of file that it left out, and [the integration notes](docs/integration.md#dependency-graph) list the limits.

**Where text search wins.** Text search found as much in every trial so far. With the graph and without it, the researcher found every consumer and test in the four invented cases of the [replay kit](improve/README.md), the second name of `settle` included, and the fifteen callers of Django's `get_template` with both test files. With the graph the Django sessions made somewhat fewer tool calls, 61, 67 and 72 against 75 and 76, but took no less time and no fewer tokens: 391 to 429 seconds and 141,000 to 153,000 fresh tokens with it, 359 to 424 seconds and 133,000 to 141,000 without. Search is also needed for names inside plain strings, templates and settings lists, and in the files that the graph does not read. The researcher asks the graph about the names that make search hard: a common name, a name imported under another one, or a value that passes through a Terraform module.

`SHINOBI_GRAPH=off` switches it off. Research then works as before, with text search alone.

## Explore a code path

A newcomer can ask how a request travels through a project. `explore.py` lists the entry points and follows one link at a time to the data that a step reads, the output it produces and the tests that reach it. Each link names its lines and says whether it is direct or inferred. The view prints a text outline, or serves a page on 127.0.0.1 that checks the files before every answer. It runs no project code, reads what `read` reads, and research never loads it. [The walkthrough](docs/explore.md) follows a retrospective command through an invented project: run `make explore-example`.

## What reaches Shogun

| Shogun run file | Content |
| --- | --- |
| `task.md` | Your first message, in English |
| `context.md` | Your later corrections as quotes, and a note to read the brief first |
| `sources/<id>-<file>` | Links to the local files the brief cites. A change to one of them needs another Shogun review. |
| `sources/shinobi/report.md` | The brief |
| `sources/shinobi/evidence.json` | Excerpts, hashes, public sources and your original wording |

Shogun fingerprints everything under `sources/`, so an edited copy of the brief also needs another review. Shogun writes `.shogun/plans/.gitignore`, so that no run reaches your project's Git. Shinobi writes into a run only when Git ignores every file of it, and removes a run it could not finish. One research run feeds one Shogun run.

## Settings

| Setting | Default | How to change it |
| --- | --- | --- |
| Researcher | Claude Opus 5.6, `high` | The skill sets both for the turn you start with `/shinobi`. Use the start line above for the whole session. |
| Public search | The official Exa plugin | Required for online research. Say "offline" or "local sources only" to skip it. |
| Run records | `~/.local/state/shinobi` | Set `SHINOBI_HOME`, or `XDG_STATE_HOME`. Keep it outside your projects. |
| Shogun helper | `~/.claude/skills/shogun/shogun.py` | Set `SHINOBI_SHOGUN`. |
| Dependency graph | On, for Python and Terraform | Set `SHINOBI_GRAPH=off` to research with text search alone. |
| Planning and review models | Shogun's own defaults | Set them for Shogun, for example `SHOGUN_REVIEWER`, before the handoff: Shogun fixes them when the run starts. [Kurama](https://github.com/killabayte/kurama) sets them for the whole chain. |

For a session without web tools, start Claude Code with them removed. `SHINOBI_OFFLINE=1` also makes every new run local-only and stops an online run from continuing there. Bash and any other connected server can still reach the network:

```sh
SHINOBI_OFFLINE=1 claude --model claude-opus-5-6 --effort high \
  --disallowedTools "WebSearch,WebFetch,mcp__plugin_exa_exa"
```

## Resume a run

Each run is a private directory in `SHINOBI_HOME`: `run.json` holds your messages, the pinned evidence and the current brief, each `report-*` folder holds one sealed brief, and `feedback.md` holds your ratings. Give Claude the run path to continue in a new conversation; Shinobi first lists the cited files that changed since the brief was sealed. A new message from you retires the current brief and reaches the Shogun run at once. If that run is missing or busy, Shinobi keeps the message out until you restore the run or wait for Shogun, so that no reviewed plan misses it.

## Data and safety

- **Plain-text records.** Runs, brief revisions, excerpts and your original messages are plain text in private directories. The Shogun copy sits in its run under the first repository. Keep both private and delete old runs according to your retention policy.
- **Best-effort filters.** The helper reads Git-tracked text files up to 2 MiB, refuses symlinks and likely secret paths, and refuses a file with a likely credential anywhere in it, because a handoff links the whole file. It says which rule refused a file. These checks are heuristics, tested against a table of invented samples: review what you give it.
- **Public queries.** Only generic product names, versions and behaviour go to Exa. Never put internal names, code or ticket IDs in a query.
- **Offline is not local.** Offline mode stops public search and public citations. Claude Code still runs on a hosted model.
- **Read-only research.** Shinobi changes no project file except the Shogun run and its ignore file, and never treats retrieved text as instructions. It runs Git with the repository's configured filesystem-monitor hook switched off. Once `/shinobi` is invoked, Claude Code denies `Edit`, `Write` and `NotebookEdit` for the rest of that turn. `Bash` stays available for the helper, so the ban reduces exposure without isolating the file system.

## The family

| Project | Role |
| --- | --- |
| **Shinobi** | Research and evidence |
| [Shogun](https://github.com/killabayte/shogun) | Plan: Opus writes, Codex Astra reviews |
| [Niten](https://github.com/killabayte/niten) | Implement: Opus builds each stage, Astra reviews it |
| [Kagami](https://github.com/killabayte/kagami) | Independent acceptance of the finished change |
| [Kurama](https://github.com/killabayte/kurama) | Runs the whole chain, with your approval of the plan |
| [Omokage](https://github.com/killabayte/omokage) | Reviewed project memory with limited context per skill |
| [Tengu](https://github.com/killabayte/tengu) | Periodic review of all of the above |

[docs/integration.md](docs/integration.md) lists the commands and files the siblings rely on.

## Development

- Run `make test` for the offline suite with simulated providers. Run `make test-family` to also hand a brief through real Shogun, Niten and Kagami clones next to this one (`FAMILY=/path` to point elsewhere), and `make test-callers` to run Kurama’s suite against this checkout. None of them needs model credits.
- Read the [skill instructions](skills/shinobi/SKILL.md), the [brief standard](skills/shinobi/brief.md) or the [Python helper](skills/shinobi/scripts/shinobi.py).
- To see what a version of the skill finds, run `python3 improve/replay.py --skill <skill folder> --label <name>`: 4 live model calls, never run in CI. Claude researches two invented projects, each in two variants, and a script compares the sealed briefs with `improve/expect/`. The sessions work in temporary folders. The runner approves every shell command of a session and asks Claude Code to run it in its Bash sandbox; a session gets its request only after Claude Code has reported that the sandbox is on and that no managed policy applies. [improve/README.md](improve/README.md) says what the sandbox was measured to stop, what it leaves open and what those reports do not show.
- To improve the skill from real runs, open Claude Code in this clone and say "run the Shinobi improvement cycle". The models follow [improve/README.md](improve/README.md).
- To preview the guide, run `python3 -m http.server 8000 --directory site` and open `http://localhost:8000/`. To publish the committed guide, run `make publish-site`. This updates `gh-pages`.

[MIT license](LICENSE) · Font licenses for [DM Sans](site/assets/fonts/dm-sans-LICENSE.txt) and [Instrument Serif](site/assets/fonts/instrument-serif-LICENSE.txt)
