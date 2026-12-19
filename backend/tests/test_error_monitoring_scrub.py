"""Sentry events must not carry a portfolio_id, in the query string or the URL."""
from __future__ import annotations

from error_monitoring import _scrub_event

PID = "7d3f2b1e-9c4a-4e55-8a0f-0b1c2d3e4f5a"


def _event(**request):
    return {"request": request}


def test_query_string_portfolio_id_is_filtered_and_other_params_kept():
    event = _scrub_event(_event(query_string=f"portfolio_id={PID}&x=1"), {})
    assert event["request"]["query_string"] == "portfolio_id=[Filtered]&x=1"


def test_url_portfolio_id_is_filtered_and_other_params_kept():
    url = f"https://portfyl.com/api/portfolio/summary?x=1&portfolio_id={PID}&y=2#frag"
    event = _scrub_event(_event(url=url), {})
    assert event["request"]["url"] == (
        "https://portfyl.com/api/portfolio/summary?x=1&portfolio_id=[Filtered]&y=2#frag"
    )


def test_portfolio_id_in_the_middle_and_at_the_end_of_the_query_string():
    event = _scrub_event(_event(query_string=f"a=1&portfolio_id={PID}&b=2"), {})
    assert event["request"]["query_string"] == "a=1&portfolio_id=[Filtered]&b=2"
    event = _scrub_event(_event(query_string=f"a=1&portfolio_id={PID}"), {})
    assert event["request"]["query_string"] == "a=1&portfolio_id=[Filtered]"


def test_requests_without_the_parameter_are_unchanged():
    event = _scrub_event(
        _event(url="https://portfyl.com/api/x?a=1", query_string="a=1&other_portfolio_id=5"), {}
    )
    assert event["request"]["url"] == "https://portfyl.com/api/x?a=1"
    assert event["request"]["query_string"] == "a=1&other_portfolio_id=5"


def test_a_query_string_given_as_a_list_of_pairs_is_filtered():
    event = _scrub_event(_event(query_string=[["portfolio_id", PID], ["x", "1"]]), {})
    assert event["request"]["query_string"] == [["portfolio_id", "[Filtered]"], ["x", "1"]]


def test_a_query_string_given_as_a_dict_is_filtered():
    event = _scrub_event(_event(query_string={"portfolio_id": PID, "x": "1"}), {})
    assert event["request"]["query_string"] == {"portfolio_id": "[Filtered]", "x": "1"}


def test_event_without_request_or_url_does_not_fail():
    assert _scrub_event({}, {}) == {}
    assert _scrub_event({"request": {}}, {}) == {"request": {}}
