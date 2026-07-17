import requests
import xml.etree.ElementTree as ET

url = "http://localhost:9000"
headers = {"Content-Type": "text/xml; charset=utf-8"}

# Query Tally for Sales vouchers
xml = """<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export Data</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>CustomSalesVouchers</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                <SVCOMPANY>D'SIGN CONCEPT</SVCOMPANY>
                <SVFROMDATE TYPE="Date">20220401</SVFROMDATE>
                <SVTODATE TYPE="Date">20260714</SVTODATE>
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION NAME="CustomSalesVouchers">
                        <TYPE>Voucher</TYPE>
                        <FILTER>IsSales</FILTER>
                    </COLLECTION>
                    <SYSTEM TYPE="Formula" NAME="IsSales">$$IsSales:$VoucherTypeName</SYSTEM>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""

try:
    res = requests.post(url, data=xml.encode('utf-8'), headers=headers, timeout=10)
    root = ET.fromstring(res.text)
    vouchers = root.findall(".//VOUCHER")
    print(f"Number of Sales vouchers returned by Tally Prime: {len(vouchers)}")
    for v in vouchers:
        date = v.find("DATE").text if v.find("DATE") is not None else "No Date"
        vnum = v.find("VOUCHERNUMBER").text if v.find("VOUCHERNUMBER") is not None else "No Num"
        ref = v.find("REFERENCE").text if v.find("REFERENCE") is not None else "No Ref"
        guid = v.attrib.get("GUID") or (v.find("GUID").text if v.find("GUID") is not None else "No GUID")
        print(f"  Date: {date} | Num: {vnum} | Ref: {ref} | GUID: {guid}")
except Exception as e:
    print(f"Error: {e}")
