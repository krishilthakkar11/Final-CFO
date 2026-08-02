import requests

url = "http://localhost:9000"
headers = {"Content-Type": "text/xml; charset=utf-8"}

# Query groups WITHOUT specifying SVCOMPANY. This should query the active company in the UI automatically.
groups_xml_no_company = """<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export Data</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>CustomGroupCollection</ID>
    </HEADER>
    <BODY>
        <DESC>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION NAME="CustomGroupCollection">
                        <TYPE>Group</TYPE>
                        <FETCH>*</FETCH>
                    </COLLECTION>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""

try:
    res = requests.post(url, data=groups_xml_no_company, headers=headers, timeout=10)
    print("Response for Group Collection WITHOUT SVCOMPANY:")
    print(res.text[:2000]) # Print first 2000 characters
except Exception as e:
    print(f"Failed: {e}")
