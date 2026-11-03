from harness.guard import projected_hours, within_limit, worst_case_hours


def test_lean_budget_fits():
    assert worst_case_hours(5.0) == 11.25
    assert within_limit(worst_case_hours(5.0))


def test_eight_minute_worst_case_does_not_fit():
    assert worst_case_hours(8.0) == 17.25
    assert not within_limit(worst_case_hours(8.0))


def test_measured_projection_is_the_binding_check():
    assert round(projected_hours(277.0), 2) == 10.23
    assert within_limit(projected_hours(277.0))
    assert not within_limit(projected_hours(400.0))
