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
    <ID>StockItemCollection</ID>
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
          <COLLECTION NAME="StockItemCollection">
            <TYPE>StockItem</TYPE>
            <FETCH>Name, OpeningValue, InwardValue, OutwardValue, ClosingValue</FETCH>
          </COLLECTION>
        </TDLMESSAGE>
      </TDL>
    </DESC>
  </BODY>
</ENVELOPE>"""

try:
    print("Querying Tally for stock item closing values as of 2026-05-01...")
    response = requests.post("http://localhost:9000", data=xml_payload, headers={"Content-Type": "text/xml"}, timeout=15)
    cleaned = clean_xml(response.content.decode("utf-8", errors="replace"))
    root = etree.fromstring(cleaned.encode("utf-8"))
    items = root.xpath("//STOCKITEM")
    total_val = 0.0
    for item in items:
        name = item.get("NAME") or item.findtext("NAME")
        cv = item.findtext("CLOSINGVALUE")
        if cv:
            val = float(cv)
            total_val += val
            print(f"  {name}: {val}")
    print("Total Tally Stock Item Value:", total_val)
except Exception as e:
    print("ERROR:", e)
