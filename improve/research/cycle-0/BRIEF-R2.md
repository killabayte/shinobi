# Round 2: blocking defects only

You reviewed Shinobi in round 1, independently of the other expert. Both reports are in this folder (`r1-astra.md`, `r1-fable.md`). The lead merged them and changed the code, the skill and the documents. Your task now is narrow: find what would block merging this result. Do not repeat round 1 and do not propose new features.

## What to review

The working tree of `shinobi/` in your folder, against its own `HEAD` (commit 5cc49aa, the state you reviewed in round 1): `git diff HEAD` and the untracked files (`git status --short`). The sibling clones next to it are at the commits pinned in `.github/workflows/ci.yml`.

Read first: `improve/research/cycle-0/README.md` (what was decided and why) and `improve/IDEAS.md` (S1 to S16, what changed and what stays open). Then `skills/shinobi/SKILL.md`, `skills/shinobi/brief.md`, `skills/shinobi/scripts/*.py`, `install.py`, `tools/exa.py`, `tests/test_shinobi.py`, `README.md`, `docs/integration.md`, `improve/README.md`, `.github/workflows/ci.yml`, `Makefile` and `site/index.html`.

The suites, with no model calls:

```sh
cd shinobi
make test
make test-family FAMILY=..
make test-callers FAMILY=..
```

## What counts as blocking

- A defect in the helper that loses, corrupts or leaks a user's text, an excerpt or a credential.
- A path by which a brief with a blocking question, a changed source or an edited report reaches Shogun, or by which a plan that misses a later user correction stays reviewed and executable.
- A broken contract with Shogun, Niten, Kagami, Murakumo or Tengu at the pinned commits.
- An instruction in `SKILL.md` or `brief.md` that contradicts the helper, or that a model cannot follow.
- A statement in `README.md`, `docs/integration.md`, `improve/README.md` or the guide that would lead a user or a model to do the wrong thing.
- A test that passes while the behaviour it names is broken.

Not blocking: style, wording you would phrase differently, new ideas, the decisions in the cycle-0 README (removing the launcher and `scan`) unless they cause one of the defects above, and Murakumo's planned rename.

## Answer

At most six findings, most severe first. For each: the file and line, a reproduction or the exact reasoning, and the smallest fix. Reproduce with disposable Git repositories and simulated providers; never call a model, never push, and change nothing outside your own folder. Then one line: **GO** (no blocking defect) or **NO-GO**. Keep the whole answer under 1,200 words.
