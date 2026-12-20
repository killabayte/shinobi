# Research policy

## Existing options

- First check whether the project can already meet the request. Look at commands and settings, then helpers, then features the pinned platform version supports. Follow only options that could meet it.
- Read what defines an option, not just its name. Record it as an `alternative` that cites the request and that definition, with its limits and a concrete check. Say whether it meets every constraint (full), a useful part (partial: name what is missing) or neither (no confirmed match: name what rules it out).
- "No confirmed match" speaks only for what you inspected. Whatever you found, a restricted search or unavailable repository is a gap: name the decision it could change. The planner chooses.

## Public research

- In an online run, look up the public questions that the local trace exposes. Use generic product names, public versions and public behaviour only. Never send code, user prompts, file paths, private hostnames, or company or ticket identifiers to a search engine.
- Use the official Exa plugin's tools directly for discovery and content retrieval. Do not use built-in WebSearch or the plugin's own search skill. If Exa fails or asks for authentication, stop public research, report the blocker and continue only after it is fixed. In a local-only run, make no external lookup.
- Open the primary sources yourself with read-only web tools. Match release, platform and date against the project. Look for counterexamples in issue histories and postmortems. Where design or performance is disputed, check the original papers and their conditions, including negative results. A benchmark is not a guarantee. Stop when more evidence is unlikely to change the decision, or when only an experiment can settle it. Follow any budget the user sets.
- Record a stable link, the section or version, the UTC access date, the exact words that decide the point and what they support. A search snippet or a generated lead alone never establishes a fact. If a missing source could change scope, acceptance, compatibility or rollback, mark a blocking gap. If a decision rests on an untested assumption, propose the smallest check that would settle it.
