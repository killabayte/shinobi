from boxoffice import disputes
from boxoffice.money import show
from boxoffice.refunds import refund


def evening(sales, returns, complaints):
    """The lines that the office gets after the last show."""
    back = sum(refund(paid, days) for paid, days in returns)
    return [f"Sales {show(sum(sales))}", f"Refunds {show(back)}",
            f"Open disputes {len(disputes.waiting(complaints))}"]
