from pricing import calculate_price

def test_calculate_price_rounds_up_to_next_20_euros():
    assert calculate_price(685) == 1640
    assert calculate_price(0) == 1480