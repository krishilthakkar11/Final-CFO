import requests

xml_payload = """<ENVELOPE>
  <HEADER>
    <VERSION>1</VERSION>
    <TALLYREQUEST>Export Data</TALLYREQUEST>
    <TYPE>Report</TYPE>
    <ID>Cash Flow</ID>
  </HEADER>
  <BODY>
    <DESC>
      <STATICVARIABLES>
        <SVCOMPANY>Aamrapali Jewellers (2025-26)</SVCOMPANY>
        <SVFROMDATE TYPE="Date">20250401</SVFROMDATE>
        <SVTODATE TYPE="Date">20260501</SVTODATE>
        <SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>
      </STATICVARIABLES>
    </DESC>
  </BODY>
</ENVELOPE>"""

try:
    print("Querying Cash Flow report from Tally...")
    response = requests.post("http://localhost:9000", data=xml_payload, headers={"Content-Type": "text/xml"}, timeout=25)
    # Print the first 2000 characters
    print(response.content.decode("utf-8", errors="replace")[:2000])
    
    # Save the full report for inspection
    with open("backend/cash_flow_report_raw.xml", "wb") as f:
        f.write(response.content)
    print("\nSaved full XML report to backend/cash_flow_report_raw.xml")
except Exception as e:
    print("ERROR:", e)
