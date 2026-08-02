import requests
from lxml import etree

xml_payload = """<ENVELOPE>
  <HEADER>
    <VERSION>1</VERSION>
    <TALLYREQUEST>Export Data</TALLYREQUEST>
    <TYPE>Collection</TYPE>
    <ID>VchCountCollection</ID>
  </HEADER>
  <BODY>
    <DESC>
      <STATICVARIABLES>
        <SVCOMPANY>Aamrapali Jewellers (2025-26)</SVCOMPANY>
        <SVFROMDATE TYPE="Date">20260401</SVFROMDATE>
        <SVTODATE TYPE="Date">20260430</SVTODATE>
      </STATICVARIABLES>
      <TDL>
        <TDLMESSAGE>
          <COLLECTION NAME="VchCountCollection">
            <TYPE>Voucher</TYPE>
            <FETCH>Date</FETCH>
          </COLLECTION>
        </TDLMESSAGE>
      </TDL>
    </DESC>
  </BODY>
</ENVELOPE>"""

try:
    print("Fetching voucher count for Apr 2026...")
    response = requests.post("http://localhost:9000", data=xml_payload, headers={"Content-Type": "text/xml"}, timeout=15)
    root = etree.fromstring(response.content)
    vouchers = root.xpath("//VOUCHER")
    print("Vouchers in Tally for April 2026:", len(vouchers))
except Exception as e:
    print("ERROR:", e)
