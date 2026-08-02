import requests
import xml.etree.ElementTree as ET

url = "http://localhost:9000"
headers = {"Content-Type": "text/xml; charset=utf-8"}

# 1. Fetch active companies
companies_xml = """<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export Data</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>ActiveCompanies</ID>
    </HEADER>
    <BODY>
        <DESC>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION NAME="ActiveCompanies">
                        <TYPE>Company</TYPE>
                        <FETCH>Name, BooksFrom, StartingFrom</FETCH>
                    </COLLECTION>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""

try:
    res = requests.post(url, data=companies_xml, headers=headers, timeout=10)
    print("Tally Active Companies Response:")
    print(res.text)
except Exception as e:
    print(f"Failed to fetch active companies: {e}")
