from website.views import _chart_data


def test_chart_data_converts_counts_to_rounded_percentages():
    assert _chart_data({"A": 1, "B": 2}, 3) == {"A": 33.3, "B": 66.7}


def test_chart_data_drops_slices_at_or_below_one_percent():
    assert _chart_data({"A": 99, "D": 1}, 100) == {"A": 99.0}


def test_chart_data_handles_zero_total():
    assert _chart_data({"A": 0}, 0) == {}
