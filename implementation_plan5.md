# Implementation Plan: Ingestion of Financial Transactions (Vouchers)

This plan outlines the design, database models, and synchronization logic to ingest all historical transactions (Vouchers, Ledger Entries, and Stock Entries) from Tally Prime into our PostgreSQL database.

## Proposed Database Schema

To support financial reports (Balance Sheet, Profit & Loss, Cash Flow) and inventory metrics, we will design three new tables:

```mermaid
erDiagram
    COMPANIES ||--o{ VOUCHERS : owns
    VOUCHERS ||--o{ LEDGER_ENTRIES : contains
    VOUCHERS ||--o{ STOCK_ENTRIES : contains

    VOUCHERS {
        uuid voucher_id PK
        uuid company_id FK
        date date
        string voucher_type
        string voucher_number
        string reference_number
        string party_ledger_name
        string narration
        string tally_guid UK "To prevent duplicates"
        jsonb tally_fields
        datetime created_at
    }

    LEDGER_ENTRIES {
        uuid ledger_entry_id PK
        uuid voucher_id FK
        uuid company_id FK
        string ledger_name
        numeric amount
        boolean is_debit
        jsonb tally_fields
        datetime created_at
    }

    STOCK_ENTRIES {
        uuid stock_entry_id PK
        uuid voucher_id FK
        uuid company_id FK
        string stock_item_name
        numeric quantity
        numeric rate
        numeric amount
        string uom
        jsonb tally_fields
        datetime created_at
    }
```

---

## Proposed Changes

### Database Layer

#### [NEW] [voucher.py](file:///c:/Users/krish/OneDrive/Desktop/Final-CFO/backend/app/models/voucher.py)
* Defines the master `Voucher` ORM class.
* Includes index on `tally_guid` for high-performance upsert operations.

#### [NEW] [ledger_entry.py](file:///c:/Users/krish/OneDrive/Desktop/Final-CFO/backend/app/models/ledger_entry.py)
* Defines double-entry transaction splits.
* Indexes on `ledger_name` and `is_debit` for ledger-wise balance aggregations.

#### [NEW] [stock_entry.py](file:///c:/Users/krish/OneDrive/Desktop/Final-CFO/backend/app/models/stock_entry.py)
* Tracks inventory movements inside sales, purchases, and delivery vouchers.

---

### Tally Client & Sync Service

#### [MODIFY] [tally_client.py](file:///c:/Users/krish/OneDrive/Desktop/Final-CFO/backend/app/services/tally_client.py)
* Adds `fetch_vouchers(company_name, from_date, to_date)` using a custom TDL collection query to fetch transactions between specific dates.
* In Tally Prime, we can filter vouchers by date range using:
  ```xml
  <SVFROMDATE>YYYYMMDD</SVFROMDATE>
  <SVTODATE>YYYYMMDD</SVTODATE>
  ```

#### [MODIFY] [tally_parser.py](file:///c:/Users/krish/OneDrive/Desktop/Final-CFO/backend/app/services/tally_parser.py)
* Implements `parse_and_store_vouchers(db, company_id, raw_xml)`:
  * Reads `<VOUCHER>` elements.
  * Extract double-entry splits from `<ALLLEDGERENTRIES.LIST>` (ledger name, amount, credit/debit direction).
  * Extract inventory details from `<ALLINVENTORYENTRIES.LIST>` (stock item, quantity, rate, amount).
  * Persist the entire XML node inside `tally_fields` JSONB column for audit trails.

#### [MODIFY] [run_tally_sync.py](file:///c:/Users/krish/OneDrive/Desktop/Final-CFO/backend/run_tally_sync.py)
* Adds transaction synchronization step.
* Since a company can have thousands of historical transactions, we will split the sync range (e.g. from 2019-04-01 to today) into **monthly chunks** to avoid Tally connection timeouts and RAM exhaustions.

---

## Verification Plan

### Automated Tests
* Run `run_tally_sync.py` and verify all historical vouchers sync completely.
* Check metrics outputs showing total vouchers, ledger splits, and stock lines synced.

### Manual Database Verification
We will verify balance sheet equations:
* `SUM(amount) WHERE is_debit = true` must equal `SUM(amount) WHERE is_debit = false` for every synced voucher (double-entry integrity).
