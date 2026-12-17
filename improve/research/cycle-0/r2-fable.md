# Shinobi, round 2: blocking defects (Fable 5.2)

**NO-GO**: three defects still block on `shinobi-latest`, and each has a small fix that I tested on a copy. All three come from two files, `report.py` and `sources.py`, which are byte-identical in `shinobi-latest` and in the tree I started on. I re-ran every reproduction below against `shinobi-latest`. Line numbers are for `shinobi-latest`. No model was called.

## 1. `seal` refuses what Murakumo's pinned prompt asks for, after the paid research call

- **Where.** `skills/shinobi/scripts/report.py:93-95`.
- **Cause.** Murakumo 219bc21 tells its researcher that T1, T2 are user turns and that a finding's kind is "fact, risk, assumption, alternative or conflict" (`musubi/clients.py:159-162`). A `fact` that restates the user's constraint and cites T1 is therefore a normal answer. Commit 5cc49aa sealed it; the new rule refuses it.
- **Reproduction.** Murakumo's real CLI, `research --local`, with a simulated `claude` that returns one fact citing L1 and one fact citing T1:
  - Shinobi 5cc49aa: phase `researched`.
  - `shinobi-latest`: `needs_input`, "Evidence rejected. … A fact needs local, public or internal evidence."
  - `resume --retry` spends a second research call and ends the same way. Murakumo does not pass the reason to the researcher (`musubi/engine.py:183`).
- **Why the suites pass.** Murakumo's fixture cites T1 together with L1, and `test_murakumo_contract` (`tests/test_shinobi.py:239`) checks only the text slice and two imports.
- **Rule it breaks.** `improve/README.md:24` and `docs/integration.md:3` say a contract change waits for the sibling.
- **Smallest fix.** In `render`, record a user-only `fact` as `requirement` instead of refusing it:
  `if kind == "fact" and cited == {"user"}: kind = item["kind"] = "requirement"`.
  The brief then never shows a fact that rests on the user's words alone, which is what S3 wanted. Refuse only after Murakumo's prompt lists the kind. Tested on a copy: Murakumo reaches `researched`; `test_no_match_explained` must then assert the relabel.

## 2. The credential rule refuses whole files of ordinary code, and Murakumo loses a paid call

- **Where.** `skills/shinobi/scripts/sources.py:20-21` (the value part `[\w/+=.-]{10,}`) and `:75-77` (the whole-file check).
- **Cause.** Any word or identifier path of ten or more characters counts as a credential value. `read` now applies this to the whole file.
- **Reproduction.** A Terraform file whose line 6 reads `password = var.db_password`; the researcher cites lines 1 to 2.
  - Shinobi 5cc49aa: pinned, Murakumo reaches `researched`.
  - `shinobi-latest`: "Evidence rejected. … main.tf holds a possible credential." The retry repeats it.
  - A Python file with `token = os.environ['API_TOKEN']` behaves the same.
- **Base rate on real code.** 16 of 652 non-test modules of the Python 3.9 standard library are refused whole, and none holds a credential. Examples: `urllib/request.py`, `ftplib.py`, `shlex.py`, `functools.py`, `logging/handlers.py`.
- **Effect in the interactive skill.** The refusal tells the model to cite the file as an I source. That source is not pinned and not linked into the Shogun run, so a later edit of the file no longer invalidates the brief or the review.
- **Smallest fix.** Narrow the value; the candidate is under finding 3.

## 3. The same rule refuses the user's own sentences, and the test that names this passes

- **Where.** `sources.py:27` (`clean`, reached from `init`, `turn` and Murakumo's `screen`); `tests/test_shinobi.py:23-26` and `:125`.
- **Reproduction.** Eight ordinary request sentences through `init`: `shinobi-latest` refuses 8 of 8, 5cc49aa refused 2 of 8. Three of the newly refused ones:
  - "Move the API token: ServiceAccount tokens are projected now."
  - "There is a problem with the token: authentication fails after rotation."
  - "Use secret: sealed-secrets-controller for decryption."
- **Effect.** The message is "Redact it first", so the model must rewrite words that the record promises to keep exactly. The same applies to a correction sent through `turn`.
- **Why the test passes.** `ORDINARY` holds no sentence with a colon after a key word and no reference such as `var.db_password`. `test_credential_patterns` therefore passes while ordinary lines are refused, the defect S6 set out to remove.
- **Smallest fix for 2 and 3.** Add those sentences and reference lines to `ORDINARY`. Flag a value only when it is quoted, or holds a digit, or fills the rest of its line without being a dotted reference. With `KEY` as today's key part up to the separator:

```python
r"(?i:" + KEY + r"(?:['\"][\w/+=.-]{10,}['\"]|(?=[\w/+=.-]*\d)[\w/+=.-]{10,}))|"
r"(?im:^[ \t]*(?:export[ \t]+|-[ \t]+)?['\"]?" + KEY +
r"(?![A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+[ \t]*$)[\w/+=-][\w/+=.-]{9,}[ \t]*$)"
```

Tested on a copy of `shinobi-latest` with both fixes applied:

| Check | Now | Candidate |
| --- | --- | --- |
| Credential samples missed (your 13 plus 7 more) | 1 of 20 | 1 of 20, the same one (a value with `&`) |
| Ordinary samples refused (your 11 plus 20 more) | 18 of 31 | 0 of 31 |
| Standard-library modules refused whole | 16 of 652 | 1 of 652 |
| Murakumo, both reproductions | `needs_input` | `researched` |

The unit suite on that copy: 19 pass, the pipeline test is skipped, and `test_no_match_explained` fails because it asserts the refusal from finding 1. I did not run `make test-family` or `make test-callers` on the copy.

## 4. README promises a session that "cannot reach the web at all" (lowest; by reasoning, not run)

- **Where.** `README.md:75`.
- **Reasoning.** The start line removes WebSearch, WebFetch and the plugin's Exa tools. Bash stays, because the skill needs it for the helper, and so do any other connected servers. A user who needs a hard guarantee would rely on a flag that does not give one.
- **Smallest fix.** Say "a session without web tools", and add that Bash can still reach the network.

## Not blocking, for the backlog

A file marked `skip-worktree` or `assume-unchanged` whose working copy differs from the last commit is sealed as `committed: true`, with no "(uncommitted change)" mark (`sources.py:81-86`). I reproduced this on the earlier tree; the file is unchanged in `shinobi-latest`.

## Files

Everything is in `_work/`:

- `x6_latest.py`: Murakumo against 5cc49aa and `shinobi-latest` (findings 1 and 2).
- `x8_latest.py`: the eight sentences and the two files (findings 2 and 3).
- `x5b_stdlib.py`: the standard-library count.
- `x10_candidate.py`: the candidate against the tables.
- `shinobi-cand/`: the patched copy of `shinobi-latest`.

**NO-GO** until findings 1 to 3 are fixed. Finding 4 is one sentence.
