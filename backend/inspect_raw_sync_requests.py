import requests

url = "http://localhost:9000"
headers = {"Content-Type": "text/xml; charset=utf-8"}

# Let's request Account Groups for "D'SIGN CONCEPT"
# Note that in Tally the name is "D'SIGN CONCEPT" or XML escaped as "D&apos;SIGN CONCEPT"
# Let's see what the script sends: 
# SVCOMPANY uses company_name. 
# Let's send a request using "D'SIGN CONCEPT" as company name:
company_name = "D'SIGN CONCEPT"

groups_xml = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export Data</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>CustomGroupCollection</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                <SVCOMPANY>{company_name}</SVCOMPANY>
            </STATICVARIABLES>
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
    res = requests.post(url, data=groups_xml, headers=headers, timeout=10)
    print("Response for standard Group Collection:")
    print(res.text[:1000]) # Print first 1000 characters
except Exception as e:
    print(f"Failed: {e}")

# Let's also send a request where the single quote is escaped as &apos;
escaped_company_name = "D&apos;SIGN CONCEPT"
groups_xml_escaped = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export Data</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>CustomGroupCollection</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                <SVCOMPANY>{escaped_company_name}</SVCOMPANY>
            </STATICVARIABLES>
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
    res = requests.post(url, data=groups_xml_escaped, headers=headers, timeout=10)
    print("\nResponse for Escaped Group Collection (&apos;):")
    print(res.text[:1000])
except Exception as e:
    print(f"Failed: {e}")
