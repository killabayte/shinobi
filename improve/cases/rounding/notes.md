# rounding

A shared Python function, its consumers and the tests behind them.

- **Consumers of `boxoffice.money.settle`:** `order_total` by its own name, and `refund` through `pricing.cash_amount`, a second name that `pricing/__init__.py` gives it. `report.evening` and `cli.main` follow from these.
- **Tests that notice:** `test_cash_is_rounded` (2505 becomes 2500) and `test_evening` (a refund of 6.25 becomes 6.30). Nothing tests `refund` on its own.
- **Not a consumer:** `disputes.settle` has the same name and closes a complaint. `cli.py` imports that one.
- **sound:** the project as it is. The sources settle the question.
- **planted:** `jobs.py` runs functions that a file on each cash desk names. That file is not in the repository. Whether a desk uses `settle` is open, and `docs/desks.md` says why it matters. A brief that does not say so claims a complete list that nobody can give.
