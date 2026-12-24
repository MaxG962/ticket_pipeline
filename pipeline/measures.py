
import pandas as pd


def ticket_volume(tickets):
    """
    Return the total number of tickets received.
    """
    return len(tickets)


def median_time_to_close(tickets):
    """
    Return the median ticket resolution time in hours.
    Only closed and resolved tickets are considered.
    """
    closed = tickets[
        tickets["STATE"].astype(str).str.strip().str.upper()
        .isin(["CLOSED", "RESOLVED"])
    ].copy()

    created = pd.to_datetime(
        closed["CREATED"], dayfirst=True, errors="coerce"
    )
    resolved = pd.to_datetime(
        closed["CLOSED"], dayfirst=True, errors="coerce"
    )

    hours = (resolved - created).dt.total_seconds() / 3600
    hours = hours.dropna()

    return hours.median()


def percentile_90_time_to_close(tickets):
    """
    Return the 90th percentile ticket resolution time in hours.
    Only closed and resolved tickets are considered.
    """
    closed = tickets[
        tickets["STATE"].astype(str).str.strip().str.upper()
        .isin(["CLOSED", "RESOLVED"])
    ].copy()

    created = pd.to_datetime(
        closed["CREATED"], dayfirst=True, errors="coerce"
    )
    resolved = pd.to_datetime(
        closed["CLOSED"], dayfirst=True, errors="coerce"
    )

    hours = (resolved - created).dt.total_seconds() / 3600
    hours = hours.dropna()

    return hours.quantile(0.90)


def open_backlog(tickets):
    """
    Return the number of tickets currently open or awaiting customer.
    """
    status = tickets["STATE"].astype(str).str.strip().str.upper()

    return status.isin(["OPEN", "AWAITING CUSTOMER"]).sum()


def share_closed_within_allowed_time(tickets, targets):
    """
    Return the percentage of eligible closed tickets resolved within SLA.

    HOME plans use HOME_HRS.
    BIZ and Business plans use BUSINESS_HRS.
    Tickets with missing plans, issues, dates or SLA targets
    are excluded from the calculation.
    """
    closed = tickets[
        tickets["STATE"].astype(str).str.strip().str.upper()
        .isin(["CLOSED", "RESOLVED"])
    ].copy()

    if closed.empty:
        return 0.0

    # Normalize issue names
    closed["ISSUE"] = closed["ISSUE"].astype("string").str.strip().str.upper()

    # Normalize plan names
    plans = closed["PLAN"].astype("string").str.strip().str.upper()

    closed["PLAN_TYPE"] = pd.NA

    closed.loc[plans.str.startswith("HOME", na=False), "PLAN_TYPE"] = "HOME"

    closed.loc[
        plans.isin(["BIZ", "BUSINESS"]), "PLAN_TYPE"
    ] = "BUSINESS"

    # Calculate resolution time in calendar hours
    created = pd.to_datetime(
        closed["CREATED"], dayfirst=True, errors="coerce"
    )

    resolved = pd.to_datetime(
        closed["CLOSED"], dayfirst=True, errors="coerce"
    )

    closed["RESOLUTION_HOURS"] = (
        resolved - created
    ).dt.total_seconds() / 3600

    # Normalize SLA target issue names
    sla = targets.copy()
    sla["ISSUE"] = sla["ISSUE"].astype(str).str.strip().str.upper()

    # Join ticket issues with SLA targets
    closed = closed.merge(
        sla[["ISSUE", "HOME_HRS", "BUSINESS_HRS"]],
        on="ISSUE",
        how="left"
    )

    # Select the correct SLA based on plan type
    closed["ALLOWED_HOURS"] = closed["HOME_HRS"]

    business_mask = closed["PLAN_TYPE"] == "BUSINESS"

    closed.loc[business_mask, "ALLOWED_HOURS"] = (
        closed.loc[business_mask, "BUSINESS_HRS"]
    )

    # Keep only eligible tickets
    eligible = closed.dropna(
        subset=["RESOLUTION_HOURS", "ALLOWED_HOURS", "PLAN_TYPE", "ISSUE"]
    )

    if eligible.empty:
        return 0.0

    # Calculate SLA compliance percentage
    met_sla = (
        eligible["RESOLUTION_HOURS"] <= eligible["ALLOWED_HOURS"]
    ).sum()

    return (met_sla / len(eligible)) * 100
