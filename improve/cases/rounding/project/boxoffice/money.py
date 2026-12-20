"""Amounts in whole cents."""

STEP = 5


def settle(cents):
    """The amount that the till can pay, half a step rounded up."""
    return (cents + STEP // 2) // STEP * STEP


def show(cents):
    return f"{cents // 100}.{cents % 100:02d}"
