# Decision Log — CivicPulse Release 1.0 (Tarang Broadband)

| Date | Decision / Rule | Status | Owner | Rationale / Reference |
| --- | --- | --- | --- | --- |
| 2026-11-23 | Repeat window set to 7 days inclusive on creation dates (same customer, same issue group) | Agreed | AM | BRD v1.0, Sec. 7.5 (R15) & Sec. 11 |
| 2026-11-23 | Installation and billing tickets excluded from every measure | Agreed | AM | BRD v1.0, Sec. 5.2 & Sec. 11 |
| 2026-11-23 | Blank AREA values mapped to `"Unallocated"`, not dropped | Agreed | BRD | BRD v1.0, Sec. 11 |
| 2026-11-23 | `TEST` rows excluded and logged with reason code | Agreed | BRD | BRD v1.0, Sec. 11 |
| 2026-11-23 | Duplicate fault logged via two channels within 1 hour counts as one ticket | Agreed | BRD | BRD v1.0, Sec. 11 |
| 2026-11-23 | PII (`CUST_NAME`, `PHONE`) excluded outside `data/raw/` | Agreed | LV | BRD v1.0, Annexure A.3 |
| TBD | Clock stop state: `RESOLVED` vs `CLOSED` | Open | AM, JK | BRD v1.0, Sec. 15 (Open Point 1) |
| TBD | Issue type grouping for repeat complaints | Open | DN | BRD v1.0, Sec. 15 (Open Point 2) |
| TBD | Measuring `AWAITING CUSTOMER` time from current-state snapshots | Open | RP, JK | BRD v1.0, Sec. 15 (Open Point 3) |
