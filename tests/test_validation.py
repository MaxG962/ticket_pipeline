
import pandas as pd

from pipeline.validate import validate_tickets


def test_missing_ticket_id_is_rejected():

    data = pd.DataFrame({
        "TICKET_ID": ["TB1001", None],
        "CREATED": ["21-11-2025 10:10", "22-11-2025 10:10"],
        "CLOSED": [None, None],
        "ISSUE": ["NO INTERNET", "NO INTERNET"],
        "AREA": ["KALOOR", "KAKKANAD"],
        "STATE": ["OPEN", "OPEN"],
        "VIA": ["APP", "PHONE"],
        "CUST_NAME": ["Customer A", "Customer B"],
        "PHONE": ["9999999999", "8888888888"],
        "CUST_ID": ["C1001", "C1002"],
        "PLAN": ["HOME", "HOME"]
    })

    valid, rejected = validate_tickets(data)

    assert len(valid) == 1
    assert len(rejected) == 1
    assert rejected.iloc[0]["reason_code"] == "MISSING_TICKET_ID"


import pandas as pd
from pipeline.validate import validate_tickets


def test_valid_ticket_is_accepted():
    df = pd.DataFrame([{
        "TICKET_ID": "TB100001",
        "CREATED": "21-11-2025 10:10",
        "CLOSED": "21-11-2025 14:37",
        "ISSUE": "NO INTERNET",
        "AREA": "KALOOR",
        "STATE": "CLOSED",
        "VIA": "APP",
        "CUST_NAME": "Test User",
        "PHONE": "9999999999",
        "CUST_ID": "C10001",
        "PLAN": "HOME"
    }])

    valid_rows, rejected_rows = validate_tickets(df)

    assert len(valid_rows) == 1
    assert len(rejected_rows) == 0



def test_rejected_ticket_has_reason_code():
    import pandas as pd
    from pipeline.validate import validate_tickets

    data = pd.DataFrame([{
        "TICKET_ID": "",
        "CREATED": "21-11-2025 10:10",
        "CLOSED": "",
        "ISSUE": "NO INTERNET",
        "AREA": "KALOOR",
        "STATE": "OPEN",
        "VIA": "APP",
        "CUST_NAME": "Test Customer",
        "PHONE": "0000000000",
        "CUST_ID": "C12345",
        "PLAN": "HOME"
    }])

    valid_rows, rejected_rows = validate_tickets(data)

    assert len(valid_rows) == 0
    assert len(rejected_rows) == 1
    assert rejected_rows.iloc[0]["reason_code"] == "MISSING_TICKET_ID"
