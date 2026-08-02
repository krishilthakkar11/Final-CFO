import requests

url = "http://localhost:9000"
headers = {"Content-Type": "text/xml; charset=utf-8"}

def test_company_xml(comp_name_val):
    xml = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export Data</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>CustomGroupCollection</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                <SVCOMPANY>{comp_name_val}</SVCOMPANY>
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION NAME="CustomGroupCollection">
                        <TYPE>Group</TYPE>
                        <FETCH>Name</FETCH>
                    </COLLECTION>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
    try:
        res = requests.post(url, data=xml.encode('utf-8'), headers=headers, timeout=10)
        has_data = "<GROUP" in res.text
        print(f"Name: {comp_name_val:35s} | Status: {'SUCCESS' if has_data else 'FAILED'} | Length: {len(res.text)}")
    except Exception as e:
        print(f"Failed for {comp_name_val}: {e}")

# Test different ways to send the company name
test_company_xml("D'SIGN CONCEPT")
test_company_xml("D&apos;SIGN CONCEPT")
test_company_xml("D&#x27;SIGN CONCEPT")
test_company_xml("D&#39;SIGN CONCEPT")
test_company_xml("D\'SIGN CONCEPT")
test_company_xml('"D\'SIGN CONCEPT"')

# Let's check the active company list again
active_xml = """<ENVELOPE>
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
                        <FETCH>Name, Guid</FETCH>
                    </COLLECTION>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
res = requests.post(url, data=active_xml, headers=headers, timeout=10)
print("\nActive companies detailed:")
print(res.text)
