Reviewed against `5cc49aa` with all five pinned siblings. All three suites passed, including 20 family tests and 27 Murakumo tests. Additional reproductions with disposable repositories and simulated providers exposed six blockers.

### 1. Updating a handoff can overwrite project files with private research

`skills/shinobi/scripts/shinobi.py:185–207`

After a successful handoff, I replaced `sources/shinobi` with a symlink to the project's tracked `docs/` directory, containing existing `report.md` and `evidence.json`. I added a turn, resealed and handed off again.

The helper returned `updated: true`, overwrote both tracked files and put the original user request into the project's `docs/evidence.json`. Shogun reported `needs_input`, which Shinobi ignored.

**Smallest fix:** Validate the existing destination against the planning repository and reject symlinks in every output directory before writing. Apply the same destination checks to `turn`.

### 2. A quoted heading defeats correction delivery and leaves the old plan executable

`skills/shinobi/scripts/shinobi.py:161–172,275–288`

I supplied a clarification containing the literal line `## Clarifications (exact, in English)`, handed off and obtained a reviewed plan. The next `turn` said “Staging only. No changes to production.”

`context.count(CLARIFICATIONS)` counted both the real heading and its quoted copy. The helper caught the resulting error, cleared `handoff` and returned `superseded_shogun_run`.

The original plan lacked the correction. Shogun still returned `reviewed`, Niten returned `implement`, and the next handoff created a second plan.

**Smallest fix:** Match complete, unquoted heading lines using the same section convention as Shogun. Preserve the existing handoff association when delivery fails and require repair before creating another plan.

### 3. Revised briefs retain unsafe or missing source registrations

`skills/shinobi/scripts/shinobi.py:199–209`

I handed off two cited files, then excluded the second repository and replaced its formerly cited file with an invented `DB_PASSWORD` value. A fresh `read` refused it. The revised brief cited only the first repository.

Handoff returned `updated: true`, `status.stale` was empty, yet Shogun retained the live link containing the credential and completed review. Deleting that file instead produced another successful update while Shogun reported `needs_input`.

The reverse also fails. Removing a required source link before repeating a handoff returned `reused: true`. After review, editing that source left Shogun `reviewed` and Niten accepted the plan.

**Smallest fix:** Track and reconcile Shinobi-owned source links against the sealed citation set on both update and reuse. Preserve independently registered Shogun sources and reject an unusable `source` response.

### 4. A failed update publishes unverified report content

`skills/shinobi/scripts/shinobi.py:185–192,205–209`

I wrapped the pinned Shogun `source` command to simulate an editor changing the sealed `report.md` immediately after source registration. Shinobi exited with `Evidence changed during transfer`, but the edited text had already replaced Shogun's report. Shogun subsequently returned `reviewed` and Niten returned `implement`.

There is also a deterministic failure without concurrent editing. A summary containing `\r\n` is normalized by `read_text()` during copying. The digest check fails after replacing the report, leaving the new report alongside the previous evidence index.

**Smallest fix:** Stage both files as raw bytes, verify their digests and recheck local sources before publishing. Replace the pair under the run lock and restore the previous pair if publication fails.

### 5. Existing ignore exceptions expose private runs to Git

`skills/shinobi/scripts/shinobi.py:144–154`, `README.md:63`

I created `.shogun/plans/.gitignore` with these existing rules:

```gitignore
*
!*/
!*.md
!*.json
```

After handoff, `git add --dry-run -A` listed `task.md`, `context.md`, `report.md`, `evidence.json` and the other planning files. Checking whether `*` occurs anywhere in the file misses later negations.

**Smallest fix:** Ensure the effective final rule excludes the entire run, or refuse conflicting ignore rules before initialization. Extend the privacy test with this existing-ignore-file fixture.

### 6. The brief instructions prohibit internal-only evidence

`skills/shinobi/brief.md:27,47`, `skills/shinobi/SKILL.md:28`, `skills/shinobi/scripts/report.py:40–54,67–73`

The skill directs the researcher to cite authorized internal material as `I1`. The brief requires an empty `sources` object whenever there is no public evidence.

In an offline run citing only a ticket, following that instruction produced `Unknown evidence ID I1`. Supplying just its locator and revision failed on missing `title`. Supplying all five required fields alongside `web_skip` sealed successfully.

**Smallest fix:** Require `web_skip` when there are no W/P sources. Require an empty `sources` object only when there are no W/P/I sources. Document the five required I-source fields.

**NO-GO**