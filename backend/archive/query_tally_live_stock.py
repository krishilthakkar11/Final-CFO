import os
import sys
import datetime
from lxml import etree

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.tally_client import tally_client
from app.services.tally_parser import clean_xml

def query_live():
    company_name = "Aamrapali Jewellers (2025-26)"
    as_of_date = datetime.date(2026, 7, 2)
    
    print(f"Querying Tally Prime live for Closing Stock as of {as_of_date}...")
    si_xml = tally_client.fetch_stock_items(company_name, reference_date=as_of_date)
    
    cleaned = clean_xml(si_xml)
    root = etree.fromstring(cleaned.encode('utf-8'))
    nodes = root.xpath("//STOCKITEM")
    
    total_stock_value = 0.0
    print(f"--- Live Stock Items from Tally ({len(nodes)}) ---")
    for node in nodes:
        name_node = node.find("NAME")
        name = name_node.text.strip() if name_node is not None and name_node.text else node.get("NAME")
        if not name:
            name = "Unknown Stock Item"
        
        cv_node = node.find("CLOSINGVALUE")
        cv_val = 0.0
        if cv_node is not None and cv_node.text:
            try:
                raw_val = float(cv_node.text.strip())
                if raw_val < 0.0:
                    cv_val = abs(raw_val)
                elif raw_val > 0.0:
                    cv_val = -abs(raw_val)
            except ValueError:
                pass
        
        total_stock_value += cv_val
        print(f"  Item: '{name:<35}' | Closing Value: Rs. {cv_val:>15,.2f}")

    print(f"\n==========================================")
    print(f" TOTAL LIVE CLOSING STOCK FROM TALLY : Rs. {total_stock_value:>15,.2f}")
    print(f"==========================================")

if __name__ == "__main__":
    query_live()
