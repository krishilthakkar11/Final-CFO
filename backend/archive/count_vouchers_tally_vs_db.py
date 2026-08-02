import requests
from lxml import etree
import sys
sys.path.append('backend')
from app.services.tally_parser import clean_xml
from app.core.db import SessionLocal
from sqlalchemy import text

db = SessionLocal()
cid = '89c803b1-9ec2-408d-9f4e-2c89ab7ed447'

xml_payload = """<ENVELOPE>
  <HEADER>
    <VERSION>1</VERSION>
    <TALLYREQUEST>Export Data</TALLYREQUEST>
    <TYPE>Collection</TYPE>
    <ID>PaymentCountCollection</ID>
  </HEADER>
  <BODY>
    <DESC>
      <STATICVARIABLES>
        <SVCOMPANY>Aamrapali Jewellers (2025-26)</SVCOMPANY>
        <SVFROMDATE TYPE="Date">20250401</SVFROMDATE>
        <SVTODATE TYPE="Date">20260501</SVTODATE>
      </STATICVARIABLES>
      <TDL>
        <TDLMESSAGE>
          <COLLECTION NAME="PaymentCountCollection">
            <TYPE>Voucher</TYPE>
            <FETCH>VoucherTypeName, Date</FETCH>
            <FILTERS>PayFilter</FILTERS>
          </COLLECTION>
          <SYSTEM TYPE="Formula" NAME="PayFilter">$VoucherTypeName = "Payment"</SYSTEM>
        </TDLMESSAGE>
      </TDL>
    </DESC>
  </BODY>
</ENVELOPE>"""

try:
    print("Querying Tally for Payment vouchers count...")
    response = requests.post("http://localhost:9000", data=xml_payload, headers={"Content-Type": "text/xml"}, timeout=15)
    cleaned = clean_xml(response.content.decode("utf-8", errors="replace"))
    root = etree.fromstring(cleaned.encode("utf-8"))
    vouchers = root.xpath("//VOUCHER")
    print(f"Total Payment Vouchers in Tally: {len(vouchers)}")
    
    # Query count in DB
    db_count = db.execute(text("""
        SELECT COUNT(*) FROM vouchers 
        WHERE company_id = :cid AND voucher_type = 'Payment' AND date >= '2025-04-01' AND date <= '2026-05-01'
    """), {"cid": cid}).scalar()
    print(f"Total Payment Vouchers in DB: {db_count}")
    
except Exception as e:
    print("ERROR:", e)
    
db.close()
