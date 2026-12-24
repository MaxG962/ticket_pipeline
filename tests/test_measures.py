
import pandas as pd

from pipeline.measures import (
    ticket_volume,
    median_time_to_close,
    percentile_90_time_to_close,
    open_backlog,
    share_closed_within_allowed_time,
)


def sample_tickets():
    return pd.DataFrame([
        {
            "TICKET_ID": "T1",
            "CREATED": "01-11-2025 10:00",
            "CLOSED": "01-11-2025 12:00",
            "ISSUE": "NO INTERNET",
            "STATE": "CLOSED",
            "PLAN": "HOME"
        },
        {
            "TICKET_ID": "T2",
            "CREATED": "01-11-2025 10:00",
            "CLOSED": "01-11-2025 16:00",
            "ISSUE": "LINK DOWN",
            "STATE": "RESOLVED",
            "PLAN": "BIZ"
        },
        {
            "TICKET_ID": "T3",
            "CREATED": "01-11-2025 10:00",
            "CLOSED": "03-11-2025 12:00",
            "ISSUE": "WIFI ISSUE",
            "STATE": "CLOSED",
            "PLAN": "HOME 300"
        },
        {
            "TICKET_ID": "T4",
            "CREATED": "01-11-2025 10:00",
            "CLOSED": "01-11-2025 17:00",
            "ISSUE": "SLOW SPEED",
            "STATE": "CLOSED",
            "PLAN": "Business"
        },
        {
            "TICKET_ID": "T5",
            "CREATED": "01-11-2025 10:00",
            "CLOSED": "01-11-2025 20:00",
            "ISSUE": "NO INTERNET",
            "STATE": "CLOSED",
            "PLAN": None
        },
        {
            "TICKET_ID": "T6",
            "CREATED": "01-11-2025 10:00",
            "CLOSED": None,
            "ISSUE": "NO INTERNET",
            "STATE": "OPEN",
            "PLAN": "HOME"
        }
    ])


def sample_targets():
    return pd.DataFrame([
        {"ISSUE": "NO INTERNET", "HOME_HRS": 24, "BUSINESS_HRS": 4},
        {"ISSUE": "LINK DOWN", "HOME_HRS": 24, "BUSINESS_HRS": 4},
        {"ISSUE": "SLOW SPEED", "HOME_HRS": 48, "BUSINESS_HRS": 8},
        {"ISSUE": "WIFI ISSUE", "HOME_HRS": 72, "BUSINESS_HRS": 24},
    ])


def test_ticket_volume():
    assert ticket_volume(sample_tickets()) == 6


def test_median_time_to_close():
    assert median_time_to_close(sample_tickets()) == 7


def test_percentile_90_time_to_close():
    assert percentile_90_time_to_close(sample_tickets()) == 34


def test_open_backlog():
    assert open_backlog(sample_tickets()) == 1


def test_share_closed_within_allowed_time():
    result = share_closed_within_allowed_time(
        sample_tickets(), sample_targets()
    )

    assert result == 75.0
