# Box office

Tickets, refunds and the evening report of a small theatre. Amounts are whole cents.

- `python3 -m boxoffice.cli order 1250 1275` prints the cash total of an order.
- `python3 -m boxoffice.cli refund 1250 3` prints what a customer gets back three days before the show.
- `python3 -m boxoffice.cli close 17` closes a dispute.
- `python3 -m unittest` runs the tests.

`docs/cash.md` has the rules for cash.
