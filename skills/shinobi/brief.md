# Brief standard

`seal RUN` takes one JSON object on stdin, checks every local citation against its file and writes `report.md` and `evidence.json`. Replace every sample value with what you observed.

```json
{
  "summary": "A short answer and the decision it affects.",
  "sources": {
    "W1": {"title": "Official guide", "locator": "https://example.org/guide", "version": "v2, section 3",
           "accessed": "2026-01-02", "quote": "The exact words that decide the point.",
           "note": "What the passage supports and where it stops applying."}
  },
  "findings": [
    {"kind": "fact", "claim": "The manifest pins v2.", "refs": ["L1"], "impact": "Use the v2 compatibility rules."},
    {"kind": "requirement", "claim": "Production stays on the current version.", "refs": ["T2"], "impact": "Scope the change to staging."},
    {"kind": "risk", "claim": "The guide limits this option to new objects.", "refs": ["L1", "W1"], "impact": "Test an existing object before the migration."}
  ],
  "gaps": [{"question": "Which cluster is in scope?", "impact": "This changes the compatibility check.", "blocking": true}]
}
```

## Evidence IDs

- **T1, T2 …** the user's turns, in order. The helper adds them; do not declare them.
- **L1, L2 …** local line ranges captured with `read`. Do not declare them either. The brief marks lines that differ from the repository's last commit.
- **W1** a web page, **P1** a paper: a canonical HTTPS locator, the version or section, the access date, a `quote` of at most 400 characters and a note. `seal` lists sources without a quote as `unquoted`: the reader cannot check them.
- **I1** authorized internal material, such as a ticket: `title`, `locator` (retrievable), `version` (its revision), `accessed` and `note`. It takes no quote. Paraphrase it; never copy a secret.

Cite every declared source at least once.

## Finding kinds

| Kind | Use it for | Needs |
| --- | --- | --- |
| `fact` | Something the sources show | At least one L, W, P or I source. A fact that cites only user turns is recorded as a requirement. |
| `requirement` | Something the user asked for or ruled out | The T source that states it |
| `risk` | Something that could make the change fail | Its sources |
| `alternative` | Another way, with its trade-off | Its sources |
| `conflict` | Two sources that disagree | Both sides |
| `assumption` | Something you could not verify | The sources that make it plausible |

Put the trade-off and the concrete check in `impact`.

## Gaps and coverage

- Use an empty `gaps` array when nothing is open. A gap with `"blocking": true` stops the handoff until the user answers it.
- With no W or P source, give the reason in `web_skip`. Use an empty `sources` object only when there is no W, P or I source.
- For a repository with no cited file, give the reason in `no_match`, keyed by the repository number as a string: `{"2": "No ingress configuration in this repository."}`.
- Keep the brief under 16,000 characters. Put details in the source notes.
