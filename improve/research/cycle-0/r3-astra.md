All three requested suites passed at `34951d4` with the five pinned siblings. Additional reproductions using disposable repositories and simulated providers exposed five blockers.

### 1. The revised credential filter leaks passwords

`skills/shinobi/scripts/sources.py:23–25,79`

The invented assignment `password = "correcthorse1!"` was refused by `5cc49aa`. This branch accepted it, stored it in the excerpt and exported it to Shogun. Murakumo's `research --local` also passed the same assignment through preflight to its simulated provider.

Separately, `password: fictional-test-fixture` from the existing credential tests escaped whole-file screening when terminated by CRLF and outside the selected excerpt.

**Smallest fix:** Recognize punctuation inside quoted credential values and normalize line endings for screening while hashing the original bytes. Add both reproductions to the tests.

### 2. A temporarily unavailable repository loses correction delivery

`skills/shinobi/scripts/shinobi.py:254–256,347–360`

I obtained a reviewed plan, temporarily renamed the planning repository and submitted “Staging only.” through `turn --json`.

Shinobi accepted the correction and cleared `handoff`. After restoring the repository to its original location, resealing and handing off created another plan. The original plan lacked the correction, Shogun returned `reviewed`, and Niten returned `implement`.

**Smallest fix:** Preserve the association and refuse `turn` and replacement handoff when a previously recorded destination is missing. Require explicit confirmation of deletion before detaching it.

### 3. Failed source registration still produces a successful handoff

`skills/shinobi/scripts/shinobi.py:313–322`

I handed off one file, revised the brief to cite a second file and made Shogun's `sources/` directory read-only while leaving `sources/shinobi/` writable.

Shogun returned `needs_input`. Shinobi returned `updated: true` and published evidence citing L2 without registering its file. After review, editing L2 produced Shinobi `stale: ["L2"]`, Shogun `reviewed` and Niten `implement`.

The reverse also fails. With Shogun's lock held, a narrowing update removed the old link before `source` failed, leaving the previous brief without its registration.

**Smallest fix:** Reject unsuccessful registration, verify all required links after registration and restore the previous link set on failure. Defer removals until the replacement can succeed.

### 4. Restoring existing ignore rules exposes private evidence to Git

`skills/shinobi/scripts/shinobi.py:166–178`

I committed an existing `.shogun/plans/.gitignore` containing `*`, `!*/` and `!*.json`, then handed off successfully. After restoring that tracked ignore file, `turn`, `seal` and `handoff` all succeeded.

`git add --dry-run -A` listed `sources/shinobi/evidence.json`, including the new private correction. Checking only `task.md` misses exceptions affecting other files.

**Smallest fix:** Verify effective exclusion of every private output before subsequent writes, or restore a run-local catch-all ignore rule and verify it.

### 5. A failed publication leaves mixed evidence revisions

`skills/shinobi/scripts/shinobi.py:236–246,319–320`

I simulated `ENOSPC` on the second `os.replace` during an update. Shinobi exited with an error, but Shogun retained the new report alongside the previous evidence index and a temporary file containing the new evidence.

Shogun subsequently returned `reviewed` and Niten returned `implement`. Staging both files does not make their replacement atomic.

**Smallest fix:** Protect publication with the Shogun run lock, retain the previous pair for rollback and remove staged entries from the cleanup list only after successful replacement.

**NO-GO**