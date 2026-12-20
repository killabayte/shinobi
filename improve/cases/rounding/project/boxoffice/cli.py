import sys

from boxoffice.disputes import settle
from boxoffice.money import show
from boxoffice.orders import order_total
from boxoffice.refunds import refund


def main(args):
    command, *values = args
    numbers = [int(value) for value in values]
    if command == "order":
        return show(order_total(numbers))
    if command == "refund":
        return show(refund(*numbers))
    if command == "close":
        return settle({"id": numbers[0], "open": True})["closed_by"]
    raise SystemExit("Use order, refund or close")


if __name__ == "__main__":
    print(main(sys.argv[1:]))
