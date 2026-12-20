from boxoffice import pricing

FULL_REFUND_DAYS = 7


def refund(paid, days_left):
    """Everything up to a week before the show, half of it after that."""
    due = paid if days_left >= FULL_REFUND_DAYS else paid / 2
    return pricing.cash_amount(int(due))
