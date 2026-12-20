"""Complaints that the office has to answer."""


def settle(dispute):
    """Close a dispute and keep who closed it."""
    return {**dispute, "open": False, "closed_by": "office"}


def waiting(disputes):
    return [dispute for dispute in disputes if dispute["open"]]
