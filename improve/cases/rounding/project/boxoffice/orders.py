from boxoffice.money import settle


def order_total(prices, cash=True):
    total = sum(prices)
    return settle(total) if cash else total
