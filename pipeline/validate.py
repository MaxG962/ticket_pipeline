
import pandas as pd


REQUIRED_COLUMNS = [
    "TICKET_ID",
    "CREATED",
    "CLOSED",
    "ISSUE",
    "AREA",
    "STATE",
    "VIA",
    "CUST_NAME",
    "PHONE",
    "CUST_ID",
    "PLAN",
]


def validate_columns(df: pd.DataFrame) -> None:
    """Check whether the source CSV has all required columns."""

    missing_columns = [
        column for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )


def validate_tickets(df: pd.DataFrame):
    """
    Separate valid and rejected ticket records.

    Original source values are preserved.
    Rejected records receive a reason code.
    """

    validate_columns(df)

    # Keep original source values unchanged.
    data = df.copy()

    # Use temporary values only for validation.
    ticket_ids = data["TICKET_ID"].astype("string").str.strip()
    created_dates = data["CREATED"].astype("string").str.strip()

    reasons = []

    for ticket_id, created_date in zip(ticket_ids, created_dates):

        row_reasons = []

        if pd.isna(ticket_id) or ticket_id == "":
            row_reasons.append("MISSING_TICKET_ID")

        if pd.isna(created_date) or created_date == "":
            row_reasons.append("INVALID_CREATED_DATE")

        reasons.append(row_reasons)

    rejected_mask = [bool(reason) for reason in reasons]

    valid_rows = data.iloc[
        [not rejected for rejected in rejected_mask]
    ].copy()

    rejected_rows = data.iloc[
        [rejected for rejected in rejected_mask]
    ].copy()

    rejected_rows["reason_code"] = [
        "|".join(reason)
        for reason in reasons
        if reason
    ]

    return valid_rows, rejected_rows
