GROUP = 10


def group_price(cents, people):
    """Ten people or more get one ticket in ten for free."""
    return cents * (people - people // GROUP)
