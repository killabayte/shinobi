# Cycle 0: alignment with the family

Cycle 0 brought Shinobi in line with Shogun and Niten and reviewed its system design before the first improvement cycle. Two models reviewed the same pristine clones independently, without seeing each other's report (rounds 1 and 2 at maximum effort, round 3 at `xhigh`): Fable 5.2 in Claude Code and Astra 6.3 in Codex. Each reproduced its findings with the real helpers, disposable Git repositories and simulated providers. No model call was made inside a reproduction.

| File | Content |
| --- | --- |
| [BRIEF-R1.md](BRIEF-R1.md) | The round-1 brief: the family's state, the three parts (presentation, system design, improvement cycle) and seven questions |
| [r1-astra.md](r1-astra.md) | Astra 6.3, round 1 |
| [r1-fable.md](r1-fable.md) | Fable 5.2, round 1 |
| [BRIEF-R2.md](BRIEF-R2.md) | The round-2 brief: blocking defects only, in the merged result |
| `r2-astra.md`, `r2-fable.md` | Round 2 |
| [BRIEF-R3.md](BRIEF-R3.md) | The round-3 brief: final readiness of pull request #1 |
| `r3-astra.md`, `r3-fable.md` | Round 3, at `xhigh` effort |

## Where the reviews agreed

- Shinobi's core is sound: a local pin is the whole file's hash, checked at seal and at handoff, and a blocking question, a changed file or an edited report stops the handoff.
- Downstream model settings do not belong in Shinobi; Murakumo sets the whole chain.
- Each run must leave a rating, a time and the skill version that sealed it.
- Murakumo's text slice of `SKILL.md` is a fragile contract that Shinobi must test and publish.

## Where they differed, and the decision

| Question | Astra | Fable | Decision |
| --- | --- | --- | --- |
| Launcher | Keep a small one for a hard local-only session | Remove it; one documented start line gives the same | Removed (S10) |
| `scan` | Keep it, bounded and filtered | Remove it; reproduced a false "no match" | Removed (S9) |
| A correction after the handoff | Not raised | Reproduced: the old plan stays reviewed and Niten runs it | One Shogun run per research run (S7) |
| Credential pattern | Screen the whole file | Reproduced misses and false refusals in both directions | Both (S6) |

The ideas S1 to S17 in [`../../IDEAS.md`](../../IDEAS.md) name their source. The [ledger](../../LEDGER.md) records the cycle.

## Round 3

Astra found five blocking defects in the round-2 fixes: a quoted value with punctuation and CRLF line ends passed the credential check, a moved repository detached the Shogun run, a failed registration still replaced the brief, one ignore exception could expose `evidence.json`, and the two copies were not replaced as one. All five are fixed, each with a test. Fable reported no blocking defect (GO) and five small fixes, all applied.
