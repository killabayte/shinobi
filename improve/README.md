# Improve Shinobi

Read this when the owner asks you to run the Shinobi improvement cycle. One cycle turns evidence into one small, reviewed change to the skill, or into a recorded decision to change nothing. You do the work in a Claude Code session in this repository. Astra checks it independently. The owner decides what is merged.

Shinobi is good when its brief supports the right planning decision and shows the uncertainty that matters before Shogun plans. Counts of citations, searches or questions are not goals on their own.

The folder holds:

- `README.md`: this cycle, step by step.
- `IDEAS.md`: the backlog. One entry per idea, with its evidence, status and, for a rejected idea, what would reopen it.
- `LEDGER.md`: one entry per cycle, appended and never edited.
- `research/`: expert reviews behind a cycle. Cycle 0 holds the reviews that produced S1 to S17.
- `private/`: ignored by Git. Notes about real runs stay here.
- `cases/`, `expect/` and `replay.py`: invented research cases, what each of them expects, and their runner.

## Rules for every cycle

- **One cycle, one change, one pull request.** You open it. Only the owner merges it.
- **Evidence before ideas.** A defect needs a failing test or a reproduction. A wording change needs the same cause in two runs, or in one run and a note from the owner. An `IDEAS.md` entry with a reproduction counts.
- **Never check out a branch in this clone.** The installed skill is usually a link to `skills/shinobi` here, and Claude Code reloads changed skill files, so a checkout changes Shinobi in every open session. Make every tracked change in a worktree, the ledger and `IDEAS.md` included. In this clone, write only to the ignored folders `improve/private/` and `.shogun/`.
- **Private stays private.** Runs hold other projects' requests, code excerpts and decisions. Copy nothing from a run or from `improve/private/` into anything that Git or GitHub publishes: a tracked file, a commit message, a branch name, or the title, text and comments of a pull request. Write causes in your own words and give counts. Research cases are invented.
- **Read the runs you collect, never operate them.** Read `run.json`, `report-*/` and `feedback.md` as files. Shinobi's commands on an existing run, except `status`, take the run lock, `turn` and `seal` change the run, and Shogun's `status` can finish a pending draft. The cycle's own Shogun run in `.shogun/` is the exception.
- **The owner's rules are fixed.** Shinobi is one researcher that delegates to no other agent. It sends only generic public questions to Exa. It never hands off a brief with a blocking question or a changed source, never edits the product and never starts Shogun's review or Niten. The default model and effort stay. The owner changes these outside a cycle.
- **The siblings keep working.** Kurama calls the helper and reads all of `research-policy.md`. See [the integration contracts](../docs/integration.md). A change to one of them waits for the matching change in the sibling.
- **The skill does not grow.** The models read `skills/shinobi/SKILL.md`, `brief.md` and `research-policy.md`: 1,676 words at release 1.0.0. A change that adds words removes as many, unless the owner allows more. Count them with the command in step 1.
- **At most 25 external model calls.** Count every Codex call and every `claude -p` call, including failed attempts and retries. At 25, stop and record the cycle as `inconclusive`.
- **If a step needs a tool that does not exist, stop and tell the owner.** Building the tool is a cycle of its own.

## The cycle

In the commands, replace `N` with the cycle number and `NAME` with a short name.

### 1. Bring the memory up to date

The memory and the installed skill both live on `main`. With `main` checked out and a clean tree, run `git fetch origin` and `git pull --ff-only`. Then `git rev-parse main origin/main` must print the same commit twice; if local `main` has commits of its own, stop and ask the owner. Read `LEDGER.md` and `IDEAS.md`.

Reconcile earlier cycles. A cycle's branch starts with `improve/cycle-`, and the number after `cycle-` is the cycle number.

- **An open pull request:** run `gh pr list --state open --limit 1000 --json number,headRefName`. If any cycle branch is listed, stop and ask the owner to merge or close it.
- **A pull request closed without a merge:** run `gh pr list --state all --limit 1000 --json number,state,headRefName` and take the cycle branches in state `CLOSED` whose number the ledger does not name yet. Ask the owner why each was closed. Name the cycle and its pull request as `discarded` in this cycle's entry, with the owner's reason, and mark its idea `rejected N` with the reopen condition.
- **A worktree with no pull request** (`git worktree list`): that cycle stopped half-way. Continue it, or name it as `inconclusive` in this cycle's entry.

This cycle's number is one more than the highest cycle number in the ledger and in those branches. Remove the worktrees of merged and closed cycles. Do not propose an idea marked `rejected` unless its reopen condition is now true.

Run the tests against the Shogun, Niten and Kagami clones next to this one, and count the words. A skipped test is a failure.

```sh
make test-family
cat skills/shinobi/SKILL.md skills/shinobi/brief.md skills/shinobi/research-policy.md | wc -w
```

### 2. Collect

Ask the owner which runs to read. Shinobi's runs are in `SHINOBI_HOME` (default `~/.local/state/shinobi`). Kurama keeps research in each run’s `research/` folder. Check that `git check-ignore improve/private/x` prints a path before you write there.

Create `improve/private/cases.md` in every cycle, even when it says `0 selected runs`. For each selected run made since the last cycle, write one entry in your own words:

| Signal | Where it is |
| --- | --- |
| What the brief led to | The owner: the plan was used, changed or dropped, and why. Write `unknown` without evidence. It is the strongest signal. |
| Facts the research missed | Check Shogun’s `history/review-*.json`, Kagami `RESEARCH_GAP` verdicts and returns to research in Kurama. Count a miss only when the fact was reachable and authorized then. |
| Blocking questions | `gaps` in each `report-*/evidence.json`, and how many revisions a run needed. |
| User corrections | Turns after the first in `run.json`, and the briefs they retired. |
| Rejected seals | Missing: the helper keeps no record of them. Ask the owner, or leave out. |
| The user's rating | `feedback.md`: rating, revision and the change that would raise it. A run without it is `unrated`. |
| Skill version | `skill` in `evidence.json`, a digest of the instructions and helper code. Compare it with the digest of a commit; never infer the version from a date. |

Keep the run IDs, project names and repository names in `improve/private/ids.txt`, one per line, no blank lines. Create it empty when no run was selected, and note its absolute path: the check in step 8 runs in a worktree, which has no copy.

Do the field checks that earlier ledger entries ask for. A merged change whose field check failed is the first cause to consider: repair it or revert it. A plan that failed because of a missed fact outweighs any count of questions or minutes.

Stop with `no change` when all of these are true: no field check failed, no plan failed because of a missed fact, no complaint came twice, no rating was 2 or lower, the tests pass, and no open `IDEAS.md` entry has a reproduction. Record it with steps 7 and 8.

### 3. Diagnose twice

Open a Shogun run in this clone with the task "Cycle N: improve Shinobi from the collected cases". Register `improve/private/cases.md` and `improve/IDEAS.md` as sources. The run lives in `.shogun/`, which this repository ignores.

Before you write your own diagnosis, ask Astra with `consult`:

> Read the registered cases and ideas, and the skill files. Name at most three causes in the skill that explain the most cases. For each, give the cases, the responsible text or code with file and line, and the smallest change. List the cases that the skill could not have prevented.

Write your own answer to the same question while Astra works. Then compare. Keep a cause when both of you named it, or when one shows the other the evidence and the other agrees. Name the part it belongs to: helper code, `SKILL.md` steps, the brief standard, the research cases, a sibling contract, or "not the skill".

### 4. Pick one change and predict its effect

Choose the cause with the most evidence behind it and the smallest fix. Prefer to delete or sharpen a rule over adding one. Write a one-page plan in the run. It states:

- the cause in your own words, and its count;
- the change, and what it serves: the evidence that reaches Shogun, the user's time or cost, or privacy;
- **the prediction:** which test, research case or figure will change, in which direction, and what must not get worse;
- one result that would prove the prediction wrong;
- the proof, from the table in step 6, and the expected number of calls.

If nothing the cycle can run would show the predicted change, that check is a tool that does not exist: building it is this cycle's change. A step that gates privacy or the handoff (public queries, blocking questions, the seal) needs proof before the merge, never a field check alone.

Get the plan `reviewed`. Show the owner the card and the expected calls. Continue when the owner says "go".

### 5. Write the candidate

```sh
git worktree add ../shinobi-cycle-N -b improve/cycle-N-NAME origin/main
```

Implement the plan there with Niten: start it on the cycle's Shogun run with `--repo ../shinobi-cycle-N`. State a rule as a general principle with its reason. Never name a research case or a real run in the skill. For helper code, add or change one test. Before each review request, run the privacy check in step 8 and commit. Before the final review, `git status --porcelain --untracked-files=all` in the worktree must print nothing, so that the pull request holds exactly what Astra reviewed. Note the commit that the final review approved. After that review the candidate is frozen, except for one rewrite in step 6.

### 6. Prove it

| What changed | Proof |
| --- | --- |
| Helper code, the seal or the handoff | A test that fails on `main` and passes on the candidate, with real disposable Git repositories and simulated providers, and `make test-family`. |
| A sibling contract | Also run `make test-callers` in the candidate’s worktree to test Kurama against it. |
| How Shinobi researches (`SKILL.md`, `brief.md`) | Every research case through both versions, as below. |
| Time or cost | Both versions on the same cases with the same model and effort: the predicted saving and the same results. |
| `cases/`, `expect/`, `replay.py` | The owner reads the change, and the candidate's runner, run twice on `main`'s skill under two labels, gives the same result on every case both times. Never in the same pull request as a change to the skill. |

**Research cases.** A case is an invented small project with a request, run offline so that the web cannot change between runs. Each case has two variants with the same request: `sound`, where the sources settle the question, and `planted`, with one missing fact that decides it. Claude reads the `SKILL.md` under test and researches the request in a temporary folder. Each job is one live call, so a full run costs 4.

**What a session may do.** Nobody answers a permission prompt in a job. With the helper's commands approved by their names, Claude Code 2.1.357 denied a `seal` whose JSON stood in a here-document, because it could not check that command before it ran. So the runner approves every shell command (`--allowedTools Bash`) and asks Claude Code for its Bash sandbox with three settings: on, no retry of a command outside it, and an exit at the start when the sandbox fails its start check. `--setting-sources project` leaves your user and local settings files out, where a command could be excluded from the sandbox. The session still gets most of your environment variables, without those that send Claude Code's log events somewhere.

Measured on Claude Code 2.1.357 and macOS, in probe sessions with these arguments and a fixed list of commands: a command with JSON in a here-document ran. A write into the job's folder worked. A write into a folder of this clone outside the job failed, and failed again when the call asked to run outside the sandbox. A fetch of a public page failed. `cat ~/.ssh/known_hosts | wc -l` ended without an error and printed 134. Nothing else was tried. By the documentation of Claude Code, a sandboxed command can also write to a temporary folder and to a few others (`/tmp/claude`, `~/.npm/_logs`), and it reads most files that you can read: some credential locations are hidden, and much outside the job is not. Linux was not tried; there the sandbox needs `bubblewrap` and `socat`.

A session that takes its input as messages asks the runner what it would ask a person. In the probes that was one question, whether a sandboxed command may reach `example.com`. The runner answers every such question with no at once, and the question stays in the kept stream.

Settings that an organisation manages outrank the runner's. So a session gets its request only after it has said two things of itself. The runner starts Claude Code so that it waits for its input (`--input-format stream-json`), and before it sends the request it reads:

- the session's answer to `initialize`, the first message of Claude Code's control protocol. It must be a success that answers the runner's own question and say `sandbox_enabled: true`;
- the session's log event `managed_settings_resolved`, which the documentation of Claude Code describes. It names every managed source that delivers a policy key (server-managed settings, a policy of the operating system, managed settings files, the settings of a parent process, the Windows registry) and the state of a policy helper. It must be the event of the start and name no source and no helper, in the encoding that the documentation gives. The runner asks for the log events at a listener of its own on 127.0.0.1.

With any other answer, with none within about 60 seconds, or when the session has ended, the session gets no request, and the job fails with what was reported. So the kit runs only where Claude Code reports no managed policy source and no policy helper, also where such a policy would be harmless. Neither report lists the commands that are excluded from the sandbox or says whether a retry outside it is allowed. That the settings in force are the runner's own is an inference: from the two reports, from the settings sources that the runner selects, where the documentation of `--setting-sources` says that your own files stay out, and from the invented projects, which hold no settings file.

What these reports do not show:

- They are Claude Code's account of itself and no observation from outside. A source that delivers a policy was never produced here: that case rests on the documentation and on a stand-in in the tests. `sandbox_enabled` is not in the documentation that was read for this change; the field was read in Claude Code 2.1.357. By the documentation the event needs Claude Code 2.1.274 or later: an earlier one sends none, and its sessions get no request.
- A policy can change while a session works. By the documentation Claude Code then sends the event again. When the runner's listener receives a further report after the start, of whatever kind, the runner keeps no result of that session, because a policy may have changed. The commands that ran in between have run. A later event that never reaches the listener is not seen at all.
- Settings that outrank the environment can send the log events elsewhere than to the runner's listener. A session whose report of the start does not arrive there gets no request. So the runner asks that the events stay on this machine and cannot promise it.
- The session's own first `init` event, wherever it stands in the stream, must say `sandbox_enabled: true` as well. If it says `false`, nothing or anything else, the job gives no result.
- With the start check passed and a later failure of the sandbox, Claude Code refuses the sandboxed commands, by its documentation. The runner does not test that.

Claude's file tools are outside the sandbox. The session runs in the permission mode `acceptEdits` with the job's folder as an added working directory, which is meant to accept edits there without a question. The runner does not enforce that border itself: it compares the project before and after the session and reports a changed file. Safe mode keeps your own hooks, MCP servers, skills and instructions out of the session; hooks and other configuration that an organisation manages can stay on. The kept stream leaves out the session's answer to `initialize`, which names your account.

`expect/<case>.json` holds what a correct brief must contain: the files that it must cite and the words in their excerpts, whether a blocking question must stop the handoff and what it is about, and which files it must tell apart from the subject. It lives outside the case folder. The runner copies neither it nor the `notes.md` of the case into the job and names neither in the request. A session can read other files of the machine, so that does not prove that it could not find them. A script compares the sealed `evidence.json` with it; nobody judges. The patterns see words and not their meaning, so read the brief of each job before you rely on a pass.

| Case | What a correct brief finds |
| --- | --- |
| `rounding`: a Python function that two others use, one of them under a second name from a package's `__init__.py`. An unrelated function has the same name. | Both users, and the two tests that fail after the change. `planted` adds a job that calls whatever a file outside the repository names: whether it uses the function stays open. |
| `retention`: the default of a Terraform module. One environment relies on it, and one sets its own value. An archive has a module with the same folder name. | Which environment changes, and the check that looks at the result. In `planted`, production takes the module from another repository at a tag: what it runs stays open. |

The runner also prints what each session took: time, tool calls, the project files that a call named by their path, fresh tokens, and the helper commands that it reads in the text of the Bash calls that ended without an error. These are measurements, not expectations. A file that only a search read is not counted. The helper figure is a reading of text and no count of what the shell ran. It reads the helper where a simple command starts, written as a path to `shinobi.py` or as a variable to which an earlier command of the same call assigned such a path. Quoted text, the body of a here-document and a comment are not read. Nor is a helper behind a shell function, an alias, `eval`, `xargs` or `sh -c`, inside double quotes, after a word such as `if`, or through a variable that `export` or an earlier call set. The reading knows no scope of the shell: an assignment in parentheses counts after them too, so it can read an invocation that the shell did not make. It leaves out a call that sealed and then failed on a later command. A new result names the Claude Code version that made it; a result from before this record has none.

When Claude Code denies a helper command and the session seals no brief, the job fails and names the command and the reason, and another failure of the same session with them. The message states these facts. It does not say that the denial is why no brief was sealed. That is a failure of the kit and no result: no result file is kept, the stream stays beside the results for reading, and the same command asks again. Only a denied call whose text invokes the helper counts, read as for the helper figure, so a denied helper behind a shell function is judged like any session without a brief: `seals no brief`.

Both versions go through one runner and one set of cases. The runner takes each skill as an absolute path and writes to `improve/private/replay/<label>/` beside it, or to the folder that `--results` names. `--env NAME=VALUE` sets a switch for the sessions:

```sh
cand="$(cd ../shinobi-cycle-N && pwd)"
runner="$PWD/improve/replay.py"
python3 "$runner" --skill "$PWD/skills/shinobi" --label "base-$(git rev-parse --short main)"
python3 "$runner" --skill "$cand/skills/shinobi" --label cand-N
```

When the cycle changes the runner or the cases, set `runner="$cand/improve/replay.py"` and add `--results "$PWD/improve/private/replay"`. Reuse a baseline label while `main`, the runner and the cases are unchanged. A variant that contradicts its expectation runs once more and counts only if it repeats.

Promote the candidate only when all of these are true:

- The proof that the table names for this change succeeded.
- The prediction came true, and the result that would disprove it did not happen.
- Where cases ran: the candidate met every expectation that the baseline met and every one that the prediction names.
- Niten's final review of the committed candidate ended `complete`, `git status --porcelain --untracked-files=all` in the worktree prints nothing, and `HEAD` is the commit the final review approved. If Niten cannot run on the change, ask Astra with `consult` to read `git diff <base> <candidate>` with both full commit IDs. The consult passes only when Astra approves both named commits explicitly, with no open critical or major finding and no request for more evidence.

You may rewrite the candidate once. After that, promote or discard.

### 7. Record

For a promoted candidate, write the records in its worktree after Niten's final review, as one commit on top of the approved commit that changes only `improve/LEDGER.md` and `improve/IDEAS.md`. For a `no change`, discarded or inconclusive cycle, write them on a branch made from `origin/main`:

```sh
git worktree add ../shinobi-cycle-N-records -b improve/cycle-N-records origin/main
```

Add one entry at the end of `LEDGER.md` in the format given there. Never edit an earlier entry. Update `IDEAS.md`: the status of the idea you worked on, and anything you learned but did not pursue.

### 8. Hand over

Before every commit and before every push, search what will be published, in the worktree:

```sh
ids="$(git worktree list --porcelain | sed -n '1s/^worktree //p')/improve/private/ids.txt"
msg="$(mktemp)"; out="$(mktemp)"
```

Write the proposed commit message to `$msg`; before a push, leave it empty. Then run the check. The log holds every outgoing commit with its full patch, so text that one commit added and a later one removed is found too. If the second command prints a number other than 0, a binary file is in the change: stop and ask the owner.

```sh
if { cat "$msg" && git diff --cached --text && git log --format=fuller --patch --diff-merges=separate --text origin/main..HEAD && git branch --show-current; } > "$out"; then grep -a -n -i -F -f "$ids" "$out"; echo "grep exit $?"; else echo "git failed"; fi
{ git diff --cached --numstat && git log --format= --numstat origin/main..HEAD; } | grep -c '^-'
```

No match and `grep exit 1` mean clean. `grep exit 2` or `git failed` means the check failed. Read `$out` for copied wording, and check the pull request text the same way. Commit with `git commit -F "$msg"`. A records-only pull request must list only `improve/LEDGER.md` and `improve/IDEAS.md` in `git diff --name-only origin/main...HEAD`.

Open a pull request from the worktree with the change, its test, the ledger entry and the `IDEAS.md` update. Its text holds only what a ledger entry may hold: the cause in your own words, and counts. In the chat, show the owner the change, the decisive evidence, the calls spent and Astra's remaining objections.

## When to run a cycle, and what it costs

Run a cycle after five new completed runs, or at once when a plan failed because of a fact the research missed, a field check failed, a rating of 2 or lower or the same complaint came twice, a sibling release breaks `make test-family`, or the owner asks. Otherwise wait at least two weeks, so that field checks have runs to count.

Collecting costs no model calls. A helper fix takes about 4 to 6 Codex calls: the plan review, a consult, and Niten's stage and final reviews. A change to how Shinobi researches adds four `claude -p` research runs for each version, one per case variant. Expect 10 to 25 calls and one to three hours, mostly waiting. The owner spends about 15 minutes: the "go" and the merge.
