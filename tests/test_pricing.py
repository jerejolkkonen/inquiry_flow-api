from pricing import calculate_price, estimate_for_city


def test_calculate_price_rounds_up_to_next_20_euros():
    assert calculate_price(685) == 1640
    assert calculate_price(0) == 1480


def test_estimate_for_city_rounds_distance_to_whole_kilometres(monkeypatch):
    monkeypatch.setattr(
        "pricing.get_route",
        lambda origin, destination: (100.4, 1.5),
    )
    distance_km, _price = estimate_for_city("Tampere")
    assert distance_km == 402
    assert isinstance(distance_km, int)
