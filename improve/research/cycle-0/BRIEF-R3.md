# Round 3: final readiness check

The branch `docs/family-alignment` at commit 34951d4 is proposed for merge into `main` of Shinobi (pull request #1). It aligns Shinobi with Shogun and Niten and applies two earlier review rounds by Fable 5.2 and Astra 6.3. Your question: is Shinobi ready to merge?

## What to review

`shinobi/` in your folder is a clone of that commit; `git diff 5cc49aa..HEAD` is the whole change. The sibling clones next to it are at the commits pinned in `.github/workflows/ci.yml`. Read `improve/research/cycle-0/README.md`, `r2-astra.md` and `r2-fable.md` first: the round-2 findings were fixed. Check that those fixes hold and that they did not introduce a regression. Then read the skill as a model would on a real task: `skills/shinobi/SKILL.md`, `brief.md` and the helper in `scripts/`.

```sh
cd shinobi
make test
make test-family FAMILY=..
make test-callers FAMILY=..
```

## What counts as blocking

The same as in round 2: a defect that loses, corrupts or leaks user text, an excerpt or a credential; a path by which a brief with a blocking question, a changed source or an edited report reaches Shogun, or by which a plan that misses a later user correction stays reviewed and executable; a broken contract with Shogun, Niten, Kagami, Murakumo or Tengu at the pinned commits; an instruction that contradicts the helper or that a model cannot follow; a statement in the README, the docs or the guide that leads a user or a model to do the wrong thing; a test that passes while the behaviour it names is broken.

Not blocking: style, new ideas, the decisions recorded in the cycle-0 README and `improve/IDEAS.md`, items already listed there as open, and Murakumo's planned rename.

## Answer

At most five findings, most severe first, each with the file and line, a reproduction or the exact reasoning, and the smallest fix. Reproduce with disposable Git repositories and simulated providers; never call a model, never push, and change nothing outside your folder. End with one line: **GO** or **NO-GO**. Keep the answer under 800 words.
