"""
Supabase Storage Diagnostic — READ-ONLY analysis of what's consuming database space.
No changes are made to the database.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from sqlalchemy import create_engine, text
from app.core.config import settings

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)

def run_query(label, sql):
    print(f"\n{'='*80}")
    print(f"  {label}")
    print(f"{'='*80}")
    try:
        with engine.connect() as conn:
            result = conn.execute(text(sql))
            rows = result.fetchall()
            columns = result.keys()
            
            if not rows:
                print("  (no rows returned)")
                return rows
            
            # Calculate column widths
            col_widths = []
            col_names = list(columns)
            for i, col in enumerate(col_names):
                max_width = len(str(col))
                for row in rows:
                    max_width = max(max_width, len(str(row[i]) if row[i] is not None else 'NULL'))
                col_widths.append(min(max_width, 50))
            
            # Print header
            header = " | ".join(str(col).ljust(col_widths[i]) for i, col in enumerate(col_names))
            print(f"  {header}")
            print(f"  {'-+-'.join('-' * w for w in col_widths)}")
            
            # Print rows
            for row in rows:
                line = " | ".join(
                    str(row[i] if row[i] is not None else 'NULL').ljust(col_widths[i])
                    for i in range(len(col_names))
                )
                print(f"  {line}")
            
            print(f"\n  ({len(rows)} rows)")
            return rows
    except Exception as e:
        print(f"  ERROR: {e}")
        return []

print("\n" + "#"*80)
print("  SUPABASE STORAGE DIAGNOSTIC REPORT")
print("  Database:", settings.DATABASE_URL.split("@")[1].split("/")[0] if "@" in settings.DATABASE_URL else "unknown")
print("#"*80)

# --- Query 1: Table-level size breakdown ---
q1_rows = run_query(
    "1. TABLE-LEVEL SIZE BREAKDOWN (largest first)",
    """
    SELECT
        relname AS table_name,
        pg_size_pretty(pg_total_relation_size(relid)) AS total_size,
        pg_size_pretty(pg_relation_size(relid)) AS table_size,
        pg_size_pretty(pg_total_relation_size(relid) - pg_relation_size(relid)) AS indexes_toast_size,
        n_live_tup AS row_count
    FROM pg_catalog.pg_statio_user_tables
    JOIN pg_stat_user_tables USING (relid)
    ORDER BY pg_total_relation_size(relid) DESC
    LIMIT 20;
    """
)

# --- Query 2: JSONB tally_fields size per table ---
run_query(
    "2. JSONB tally_fields SIZE CHECK",
    """
    SELECT
        'vouchers' AS table_name,
        pg_size_pretty(SUM(pg_column_size(tally_fields))) AS tally_fields_total_size,
        COUNT(*) FILTER (WHERE tally_fields IS NOT NULL) AS rows_with_data
    FROM vouchers
    UNION ALL
    SELECT 'ledger_entries',
        pg_size_pretty(SUM(pg_column_size(tally_fields))),
        COUNT(*) FILTER (WHERE tally_fields IS NOT NULL)
    FROM ledger_entries
    UNION ALL
    SELECT 'stock_entries',
        pg_size_pretty(SUM(pg_column_size(tally_fields))),
        COUNT(*) FILTER (WHERE tally_fields IS NOT NULL)
    FROM stock_entries
    UNION ALL
    SELECT 'groups',
        pg_size_pretty(SUM(pg_column_size(tally_fields))),
        COUNT(*) FILTER (WHERE tally_fields IS NOT NULL)
    FROM groups
    UNION ALL
    SELECT 'ledgers',
        pg_size_pretty(SUM(pg_column_size(tally_fields))),
        COUNT(*) FILTER (WHERE tally_fields IS NOT NULL)
    FROM ledgers
    UNION ALL
    SELECT 'stock_items',
        pg_size_pretty(SUM(pg_column_size(tally_fields))),
        COUNT(*) FILTER (WHERE tally_fields IS NOT NULL)
    FROM stock_items;
    """
)

# --- Query 3: Dead tuple bloat ---
run_query(
    "3. DEAD TUPLE BLOAT CHECK",
    """
    SELECT relname, n_live_tup, n_dead_tup,
           round(n_dead_tup::numeric / NULLIF(n_live_tup + n_dead_tup, 0) * 100, 1) AS dead_pct
    FROM pg_stat_user_tables
    WHERE n_dead_tup > 0
    ORDER BY n_dead_tup DESC;
    """
)

# --- Query 4: Log/audit table sizes ---
run_query(
    "4. LOG & AUDIT TABLE SIZES",
    """
    SELECT
        relname AS table_name,
        pg_size_pretty(pg_total_relation_size(relid)) AS total_size,
        n_live_tup AS row_count
    FROM pg_catalog.pg_statio_user_tables
    JOIN pg_stat_user_tables USING (relid)
    WHERE relname IN ('tally_xml_logs', 'tally_sync_logs', 'audit_logs', 'audit_log')
    ORDER BY pg_total_relation_size(relid) DESC;
    """
)

# Also check for ANY table with 'log' or 'audit' in the name
run_query(
    "4b. ALL TABLES WITH 'log' OR 'audit' IN NAME",
    """
    SELECT
        relname AS table_name,
        pg_size_pretty(pg_total_relation_size(relid)) AS total_size,
        n_live_tup AS row_count
    FROM pg_catalog.pg_statio_user_tables
    JOIN pg_stat_user_tables USING (relid)
    WHERE relname ILIKE '%log%' OR relname ILIKE '%audit%'
    ORDER BY pg_total_relation_size(relid) DESC;
    """
)

# --- Query 5: Per-company breakdown ---
run_query(
    "5. PER-COMPANY VOUCHER DATA SIZE (largest first)",
    """
    SELECT
        c.name,
        pg_size_pretty(SUM(pg_column_size(v.*))::bigint) AS voucher_data_size,
        COUNT(v.voucher_id) AS voucher_count
    FROM vouchers v
    JOIN companies c ON v.company_id = c.company_id
    GROUP BY c.name
    ORDER BY SUM(pg_column_size(v.*)) DESC;
    """
)

# --- Bonus: Per-company ledger_entries size ---
run_query(
    "5b. PER-COMPANY LEDGER ENTRIES SIZE (largest first)",
    """
    SELECT
        c.name,
        pg_size_pretty(SUM(pg_column_size(le.*))::bigint) AS ledger_entry_data_size,
        COUNT(le.ledger_entry_id) AS entry_count
    FROM ledger_entries le
    JOIN companies c ON le.company_id = c.company_id
    GROUP BY c.name
    ORDER BY SUM(pg_column_size(le.*)) DESC;
    """
)

# --- Bonus: Overall database size ---
run_query(
    "6. OVERALL DATABASE SIZE",
    """
    SELECT pg_size_pretty(pg_database_size(current_database())) AS total_db_size;
    """
)

print("\n" + "#"*80)
print("  DIAGNOSTIC COMPLETE - No changes were made.")
print("#"*80 + "\n")
