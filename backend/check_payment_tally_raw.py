import requests
from lxml import etree
import sys
sys.path.append('backend')
from app.services.tally_parser import clean_xml

xml_payload = """<ENVELOPE>
  <HEADER>
    <VERSION>1</VERSION>
    <TALLYREQUEST>Export Data</TALLYREQUEST>
    <TYPE>Collection</TYPE>
    <ID>PaymentVch18</ID>
  </HEADER>
  <BODY>
    <DESC>
      <STATICVARIABLES>
        <SVCOMPANY>Aamrapali Jewellers (2025-26)</SVCOMPANY>
      </STATICVARIABLES>
      <TDL>
        <TDLMESSAGE>
          <COLLECTION NAME="PaymentVch18">
            <TYPE>Voucher</TYPE>
            <FETCH>Date, VoucherTypeName, VoucherNumber, LedgerEntries, AllLedgerEntries</FETCH>
            <FILTERS>VchFilter</FILTERS>
          </COLLECTION>
          <SYSTEM TYPE="Formula" NAME="VchFilter">$VoucherNumber = "18" AND $VoucherTypeName = "Payment"</SYSTEM>
        </TDLMESSAGE>
      </TDL>
    </DESC>
  </BODY>
</ENVELOPE>"""

try:
    print("Querying Tally for Payment voucher 18...")
    response = requests.post("http://localhost:9000", data=xml_payload, headers={"Content-Type": "text/xml"}, timeout=15)
    cleaned = clean_xml(response.content.decode("utf-8", errors="replace"))
    root = etree.fromstring(cleaned.encode("utf-8"))
    vouchers = root.xpath("//VOUCHER")
    for v in vouchers:
        date = v.findtext("DATE")
        vtype = v.findtext("VOUCHERTYPENAME")
        vnum = v.findtext("VOUCHERNUMBER")
        print(f"Voucher: {vnum} | Date: {date} | Type: {vtype}")
        for le in v.xpath(".//ALLLEDGERENTRIES.LIST | .//LEDGERENTRIES.LIST"):
            lname = le.findtext("LEDGERNAME")
            amt = le.findtext("AMOUNT")
            print(f"  Ledger: {lname} | Amount: {amt}")
except Exception as e:
    print("ERROR:", e)
