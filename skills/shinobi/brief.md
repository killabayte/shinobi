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
    {"kind": "alternative", "coverage": "partial", "claim": "The v2 option covers new objects only.", "refs": ["T1", "L1", "W1"], "impact": "Existing objects need a migration. Check one in staging first."}
  ],
  "gaps": [{"question": "Which cluster is in scope?", "impact": "This changes the compatibility check.", "blocking": true}]
}
```

## Evidence IDs

Declare only W, P and I sources, and cite each one.

- **T1, T2 …** the user's turns, in order.
- **L1, L2 …** local line ranges captured with `read`. The brief marks uncommitted ones.
- **W1** a web page, **P1** a paper: a canonical HTTPS locator, the version or section, the access date, a `quote` of at most 400 characters and a note. `seal` lists sources without a quote as `unquoted`: the reader cannot check them.
- **I1** authorized internal material, such as a ticket: `title`, `locator` (retrievable), `version` (its revision), `accessed` and `note`. It takes no quote. Paraphrase it; never copy a secret.

## Finding kinds

- `fact`: something the sources show. Cite an L, W, P or I source, or it is recorded as a requirement.
- `requirement`: something the user asked for or ruled out. Cite that T source.
- `risk`: something that could make the change fail.
- `alternative`: another way. For an existing option add `coverage`: `full`, `partial` or `none` (no confirmed match).
- `conflict`: two sources that disagree. Cite both.
- `assumption`: something you could not verify. Cite what makes it plausible.

Every finding cites its sources. Put the trade-off and the concrete check in `impact`.

## Gaps and coverage

- Leave `gaps` empty when nothing is open. A gap with `"blocking": true` stops the handoff until the user answers it.
- With no W or P source, give the reason in `web_skip`. `sources` may be empty.
- For a repository with no cited file, give the reason in `no_match`, by number: `{"2": "No ingress configuration in this repository."}`.
- Keep the brief under 16,000 characters. Put details in the source notes.
