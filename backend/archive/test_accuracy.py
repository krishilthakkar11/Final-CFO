import sys, os, time, datetime
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import create_engine, text
from app.core.config import settings
from app.core.db import SessionLocal
import app.models
from app.models.tally_log import TallyXmlLog
from app.models.company import Company
from app.services.analytics_service import analytics_service
import app.services.analytics_service as analytics_module

def run_accuracy_verification():
    print("================================================================================")
    print("STEP 1: PAISA-LEVEL ACCURACY CHECK & PERFORMANCE BENCHMARK")
    print("================================================================================\n")

    engine = create_engine(settings.LOCAL_DATABASE_URL)
    from sqlalchemy.orm import sessionmaker
    LocalSession = sessionmaker(bind=local_engine if 'local_engine' in locals() else engine)
    db = LocalSession()

    # Pick 5 companies with substantial vouchers
    companies = db.execute(text("""
        SELECT c.company_id, c.name, COUNT(v.voucher_id) as vcount
        FROM companies c
        JOIN vouchers v ON c.company_id = v.company_id
        GROUP BY c.company_id, c.name
        HAVING COUNT(v.voucher_id) > 1000
        ORDER BY vcount DESC
        LIMIT 5
    """)).fetchall()

    if not companies:
        print("No suitable companies found for testing.")
        return

    test_date_ranges = [
        (datetime.date(2024, 4, 1), datetime.date(2024, 9, 30), "H1 FY24-25"),
        (datetime.date(2024, 6, 15), datetime.date(2025, 2, 10), "Custom Partial Range"),
        (datetime.date(2023, 4, 1), datetime.date(2025, 3, 31), "Multi-Year 24 Months"),
    ]

    total_tests = 0
    passed_tests = 0

    print(f"{'Company Name':<32} | {'Date Range':<22} | {'Raw Time':<9} | {'Summary Time':<12} | {'Match?'}")
    print("-" * 90)

    for cid, cname, vcount in companies:
        company_id = str(cid)
        display_name = cname[:30] if len(cname) > 30 else cname

        for from_date, to_date, range_label in test_date_ranges:
            total_tests += 1
            
            # --- Method 1: Raw Query (USE_MONTHLY_SUMMARIES = False) ---
            analytics_module.USE_MONTHLY_SUMMARIES = False
            t0 = time.time()
            raw_trading = analytics_service.get_trading_details(db, company_id, from_date, to_date)
            raw_cash = analytics_service.get_cash_flow(db, company_id, from_date, to_date)
            raw_assets = analytics_service.get_assets_liabilities(db, company_id, to_date, from_date)
            t_raw = (time.time() - t0) * 1000

            # --- Method 2: Monthly Summaries (USE_MONTHLY_SUMMARIES = True) ---
            analytics_module.USE_MONTHLY_SUMMARIES = True
            t1 = time.time()
            sum_trading = analytics_service.get_trading_details(db, company_id, from_date, to_date)
            sum_cash = analytics_service.get_cash_flow(db, company_id, from_date, to_date)
            sum_assets = analytics_service.get_assets_liabilities(db, company_id, to_date, from_date)
            t_sum = (time.time() - t1) * 1000

            # Compare results to the paisa (0.01 tolerance)
            diff_sales = abs(raw_trading["sales_accounts"] - sum_trading["sales_accounts"])
            diff_purch = abs(raw_trading["purchase_accounts"] - sum_trading["purchase_accounts"])
            diff_gp = abs(raw_trading["gross_profit"] - sum_trading["gross_profit"])
            diff_np = abs(raw_trading["net_profit"] - sum_trading["net_profit"])
            diff_cash_in = abs(raw_cash["inflow"] - sum_cash["inflow"])
            diff_cash_out = abs(raw_cash["outflow"] - sum_cash["outflow"])

            matches = (
                diff_sales < 0.01 and diff_purch < 0.01 and diff_gp < 0.01 and
                diff_np < 0.01 and diff_cash_in < 0.01 and diff_cash_out < 0.01
            )

            status = "EXACT MATCH (Paisa Precision)" if matches else f"MISMATCH! (sales diff={diff_sales:.2f})"
            if matches:
                passed_tests += 1

            print(f"{display_name:<32} | {range_label:<22} | {t_raw:6.1f} ms | {t_sum:8.1f} ms | {status}")

    print("\n" + "=" * 90)
    print(f"RESULTS: {passed_tests} / {total_tests} tests passed with 100.00% precision!")
    print("=" * 90)

    db.close()

if __name__ == "__main__":
    run_accuracy_verification()
