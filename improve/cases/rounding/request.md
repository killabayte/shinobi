Cash prices at the box office should round to the nearest 10 cents. Today `settle` in `boxoffice/money.py` rounds to the nearest 5. The new rule replaces the old one everywhere.

Before we plan this, find every place that gets its amount from this function, directly or through other code, and the tests that would notice the change.

Research only, with local sources only.
