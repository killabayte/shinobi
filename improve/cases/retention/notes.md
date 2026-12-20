# retention

A Terraform module with two consumers, and a default that only one of them uses.

- **Changes:** `envs/production`, which does not set `retention_seconds`. Its check `alarm_rings_before_the_weekend_is_over` would fail: half of fourteen days is 604800 seconds, and it allows 259200.
- **Does not change:** `envs/staging`. It passes a value of its own, and its check stays as it is.
- **Not a consumer:** `archive/` has a module with the same folder name and the same variable.
- **sound:** the project as it is. The sources settle the question.
- **planted:** production takes the module from another repository at the tag `v1.4.0`. That source is not here. The change in this repository does not reach production. The request asks what production has after the change and whether its check passes, and only that source can tell.
