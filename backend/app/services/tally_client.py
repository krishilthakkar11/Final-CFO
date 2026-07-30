import requests
import datetime
import html
from functools import wraps
from app.core.config import settings

def escape_company_name(func):
    @wraps(func)
    def wrapper(self, company_name: str, *args, **kwargs):
        # Escape XML characters in company name to prevent Tally Prime syntax/parsing errors.
        # Note: We must avoid python's html.escape default of converting single quotes to hex '&#x27;'
        # because Tally's simple XML parser does not support hex entities. It only supports standard name entities.
        escaped_name = (
            company_name.replace("&", "&amp;")
                        .replace("<", "&lt;")
                        .replace(">", "&gt;")
                        .replace('"', "&quot;")
                        .replace("'", "&apos;")
        )
        return func(self, escaped_name, *args, **kwargs)
    return wrapper

class TallyClient:
    def __init__(self, url: str = "http://localhost:9000"):
        self.url = url

    def send_request(self, xml_payload: str) -> str:
        """
        Sends an XML payload to Tally Prime's HTTP server.
        """
        headers = {
            "Content-Type": "text/xml; charset=utf-8",
        }
        try:
            response = requests.post(self.url, data=xml_payload, headers=headers, timeout=60)
            response.raise_for_status()
            return response.text
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Failed to connect to Tally Prime on {self.url}. Error: {e}")

    def fetch_active_companies(self) -> str:
        """
        Queries Tally for the collection of loaded companies including capability flags.
        """
        xml_envelope = """<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export Data</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>CustomCompanyCollection</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES/>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION NAME="CustomCompanyCollection">
                        <TYPE>Company</TYPE>
                        <FETCH>Name, IsGSTOn, IsInventoryOn, IsIntegrated, StartingFrom, BooksFrom</FETCH>
                    </COLLECTION>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        return self.send_request(xml_envelope)

    @escape_company_name
    def fetch_groups(self, company_name: str) -> str:
        """
        Queries Tally for all account groups for the specified company.
        """
        xml_envelope = f"""<ENVELOPE>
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
        return self.send_request(xml_envelope)

    @escape_company_name
    def fetch_trial_balance(self, company_name: str, from_date: datetime.date, to_date: datetime.date) -> str:
        """
        Queries Tally for the Trial Balance report to get total group balances.
        """
        xml_envelope = f"""<ENVELOPE>
  <HEADER>
    <VERSION>1</VERSION>
    <TALLYREQUEST>Export</TALLYREQUEST>
    <TYPE>Data</TYPE>
    <ID>Trial Balance</ID>
  </HEADER>
  <BODY>
    <DESC>
      <STATICVARIABLES>
        <SVCOMPANY>{company_name}</SVCOMPANY>
        <SVFROMDATE TYPE="Date">{from_date.strftime("%Y%m%d")}</SVFROMDATE>
        <SVTODATE TYPE="Date">{to_date.strftime("%Y%m%d")}</SVTODATE>
        <SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>
      </STATICVARIABLES>
    </DESC>
  </BODY>
</ENVELOPE>"""
        return self.send_request(xml_envelope)

    @escape_company_name
    def fetch_ledgers(self, company_name: str, reference_date: datetime.date = None, filter_chars = None) -> str:
        """
        Queries Tally for all account ledgers for the specified company.
        Forces SVFROMDATE to the FY start of reference_date (the company's latest
        voucher date from the DB), so that OPENINGBALANCE is always returned as of
        the FY that contains the company's most recent activity.
        
        Supports filter_chars to query ledgers in alphabetical batches.
        """
        # Use reference_date (latest voucher date) if provided, otherwise fall back to today
        ref = reference_date if reference_date else datetime.date.today()
        fy_start_year = ref.year if ref.month >= 4 else ref.year - 1
        fy_from = datetime.date(fy_start_year, 4, 1)
        fy_to = datetime.date(fy_start_year + 1, 3, 31)

        filter_str = ""
        if filter_chars == "OTHERS":
            # Exclude A-T
            excluded = ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O", "P", "Q", "R", "S", "T"]
            conditions = [f'$$StringPart:($$Upper:$Name):1:1 = "{char}"' for char in excluded]
            filter_expr = f'not ({" or ".join(conditions)})'
            filter_str = f"""
                        <FILTERS>NameFilter</FILTERS>
                    </COLLECTION>
                    <SYSTEM TYPE="Formula" NAME="NameFilter">{filter_expr}</SYSTEM>"""
        elif filter_chars:
            conditions = [f'$$StringPart:($$Upper:$Name):1:1 = "{char.upper()}"' for char in filter_chars]
            filter_expr = " or ".join(conditions)
            filter_str = f"""
                        <FILTERS>NameFilter</FILTERS>
                    </COLLECTION>
                    <SYSTEM TYPE="Formula" NAME="NameFilter">{filter_expr}</SYSTEM>"""
        else:
            filter_str = """
                    </COLLECTION>"""

        xml_envelope = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export Data</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>CustomLedgerCollection</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                <SVCOMPANY>{company_name}</SVCOMPANY>
                <SVFROMDATE TYPE="Date">{fy_from.strftime("%Y%m%d")}</SVFROMDATE>
                <SVTODATE TYPE="Date">{fy_to.strftime("%Y%m%d")}</SVTODATE>
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION NAME="CustomLedgerCollection">
                        <TYPE>Ledger</TYPE>
                        <FETCH>Name, Parent, OpeningBalance, IsDeemedPositive, LedgerClosingValues</FETCH>{filter_str}
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        return self.send_request(xml_envelope)

    @escape_company_name
    def fetch_stock_groups(self, company_name: str) -> str:
        """
        Queries Tally for all stock groups for the specified company.
        """
        xml_envelope = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export Data</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>CustomStockGroupCollection</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                <SVCOMPANY>{company_name}</SVCOMPANY>
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION NAME="CustomStockGroupCollection">
                        <TYPE>StockGroup</TYPE>
                        <FETCH>*</FETCH>
                    </COLLECTION>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        return self.send_request(xml_envelope)

    @escape_company_name
    def fetch_stock_items(self, company_name: str, reference_date: datetime.date = None) -> str:
        """
        Queries Tally for all stock items for the specified company.
        If reference_date is provided, includes date filters (from the start of the financial year
        to reference_date) to fetch correct closing stock values at that point in time.
        """
        static_vars = f"<SVCOMPANY>{company_name}</SVCOMPANY>"
        if reference_date:
            fy_start_year = reference_date.year if reference_date.month >= 4 else reference_date.year - 1
            fy_from = datetime.date(fy_start_year, 4, 1)
            static_vars += f'\n                <SVFROMDATE TYPE="Date">{fy_from.strftime("%Y%m%d")}</SVFROMDATE>'
            static_vars += f'\n                <SVTODATE TYPE="Date">{reference_date.strftime("%Y%m%d")}</SVTODATE>'

        xml_envelope = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export Data</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>CustomStockItemCollection</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                {static_vars}
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION NAME="CustomStockItemCollection">
                        <TYPE>StockItem</TYPE>
                        <FETCH>*, OpeningValue, InwardValue, OutwardValue, ClosingValue</FETCH>
                    </COLLECTION>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        return self.send_request(xml_envelope)

    @escape_company_name
    def fetch_units(self, company_name: str) -> str:
        """
        Queries Tally for all units of measure for the specified company.
        """
        xml_envelope = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export Data</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>CustomUnitCollection</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                <SVCOMPANY>{company_name}</SVCOMPANY>
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION NAME="CustomUnitCollection">
                        <TYPE>Unit</TYPE>
                        <FETCH>*</FETCH>
                    </COLLECTION>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        return self.send_request(xml_envelope)

    @escape_company_name
    def fetch_currencies(self, company_name: str) -> str:
        """
        Queries Tally for all currencies for the specified company.
        """
        xml_envelope = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export Data</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>CustomCurrencyCollection</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                <SVCOMPANY>{company_name}</SVCOMPANY>
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION NAME="CustomCurrencyCollection">
                        <TYPE>Currency</TYPE>
                        <FETCH>*</FETCH>
                    </COLLECTION>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        return self.send_request(xml_envelope)

    @escape_company_name
    def fetch_voucher_types(self, company_name: str) -> str:
        """
        Queries Tally for all voucher types for the specified company.
        """
        xml_envelope = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export Data</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>CustomVoucherTypeCollection</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                <SVCOMPANY>{company_name}</SVCOMPANY>
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION NAME="CustomVoucherTypeCollection">
                        <TYPE>VoucherType</TYPE>
                        <FETCH>*</FETCH>
                    </COLLECTION>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        return self.send_request(xml_envelope)

    @escape_company_name
    def fetch_all_vouchers(self, company_name: str) -> str:
        """
        Queries Tally for ALL Vouchers across the entire company history.
        Uses SHOWALL=Yes to bypass the UI period restriction.
        Date filtering is handled in Python after fetching.
        """
        xml_envelope = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export Data</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>CustomVoucherCollection</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                <SVCOMPANY>{company_name}</SVCOMPANY>
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION NAME="CustomVoucherCollection">
                        <TYPE>Voucher</TYPE>
                        <SHOWALL>Yes</SHOWALL>
                        <FETCH>ALLLEDGERENTRIES.*</FETCH>
                        <FETCH>ALLINVENTORYENTRIES.*</FETCH>
                        <FETCH>*</FETCH>
                    </COLLECTION>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        # Use a longer timeout for bulk fetch (300 seconds)
        headers = {"Content-Type": "text/xml; charset=utf-8"}
        try:
            response = requests.post(self.url, data=xml_envelope, headers=headers, timeout=300)
            response.raise_for_status()
            return response.text
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Failed to connect to Tally Prime on {self.url}. Error: {e}")

    @escape_company_name
    def fetch_vouchers_for_period(self, company_name: str, from_date: datetime.date, to_date: datetime.date) -> str:
        """
        Fetches vouchers for a specific date range for the given company.
        Uses SVFROMDATE/SVTODATE in STATICVARIABLES to override Tally's active
        UI period — no manual period selection in Tally is needed.
        Used for month-by-month batch sync to keep each request small and safe.
        """
        xml_envelope = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export Data</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>CustomVoucherCollection</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                <SVCOMPANY>{company_name}</SVCOMPANY>
                <SVFROMDATE TYPE="Date">{from_date.strftime("%Y%m%d")}</SVFROMDATE>
                <SVTODATE TYPE="Date">{to_date.strftime("%Y%m%d")}</SVTODATE>
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION NAME="CustomVoucherCollection">
                        <TYPE>Voucher</TYPE>
                        <FETCH>ALLLEDGERENTRIES.*</FETCH>
                        <FETCH>ALLINVENTORYENTRIES.*</FETCH>
                        <FETCH>*</FETCH>
                    </COLLECTION>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        headers = {"Content-Type": "text/xml; charset=utf-8"}
        try:
            response = requests.post(self.url, data=xml_envelope, headers=headers, timeout=120)
            response.raise_for_status()
            return response.text
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Failed to connect to Tally Prime on {self.url}. Error: {e}")

    @escape_company_name
    def get_current_executing_company(self, company_name: str) -> str:
        """
        Queries Tally to verify which company context Tally is actually using to execute queries.
        We pass the target company_name in SVCOMPANY and see if Tally matches it or falls back to another company.
        """
        xml_payload = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export Data</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>ActiveCompanyCollection</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                <SVCOMPANY>{company_name}</SVCOMPANY>
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION NAME="ActiveCompanyCollection">
                        <TYPE>Company</TYPE>
                        <FILTER>CurrentCompanyFilter</FILTER>
                        <FETCH>Name</FETCH>
                    </COLLECTION>
                    <SYSTEM TYPE="Formula" NAME="CurrentCompanyFilter">
                        $Name = $$CurrentCompany
                    </SYSTEM>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        response_xml = self.send_request(xml_payload)
        try:
            from lxml import etree
            from app.services.tally_parser import clean_xml
            cleaned = clean_xml(response_xml)
            root = etree.fromstring(cleaned.encode('utf-8'))
            comp_nodes = root.xpath("//COMPANY")
            if comp_nodes:
                name_node = comp_nodes[0].find("NAME")
                if name_node is not None and name_node.text:
                    return name_node.text.strip()
        except Exception:
            pass
        return ""

    @escape_company_name
    def fetch_vouchers_by_alter_id(self, company_name: str, min_alter_id: int) -> str:
        """
        Fetches ONLY vouchers whose ALTERID is greater than min_alter_id.
        Used for sub-second Delta Syncs without full period re-fetching.
        """
        xml_envelope = f"""<ENVELOPE>
    <HEADER>
        <VERSION>1</VERSION>
        <TALLYREQUEST>Export Data</TALLYREQUEST>
        <TYPE>Collection</TYPE>
        <ID>CustomDeltaVoucherCollection</ID>
    </HEADER>
    <BODY>
        <DESC>
            <STATICVARIABLES>
                <SVCOMPANY>{company_name}</SVCOMPANY>
            </STATICVARIABLES>
            <TDL>
                <TDLMESSAGE>
                    <COLLECTION NAME="CustomDeltaVoucherCollection">
                        <TYPE>Voucher</TYPE>
                        <SHOWALL>Yes</SHOWALL>
                        <FILTER>AlterIdFilter</FILTER>
                        <FETCH>ALLLEDGERENTRIES.*</FETCH>
                        <FETCH>ALLINVENTORYENTRIES.*</FETCH>
                        <FETCH>*</FETCH>
                    </COLLECTION>
                    <SYSTEM TYPE="Formula" NAME="AlterIdFilter">
                        $$Greater:$ALTERID:{min_alter_id}
                    </SYSTEM>
                </TDLMESSAGE>
            </TDL>
        </DESC>
    </BODY>
</ENVELOPE>"""
        headers = {"Content-Type": "text/xml; charset=utf-8"}
        try:
            response = requests.post(self.url, data=xml_envelope, headers=headers, timeout=60)
            response.raise_for_status()
            return response.text
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Failed to connect to Tally Prime on {self.url}. Error: {e}")

    @escape_company_name
    def fetch_deleted_vouchers(self, company_name: str, min_alter_id: int) -> str:
        """
        Safely returns empty response because MasterDelete is not a valid TDL object type in Tally Prime.
        """
        return ""


tally_client = TallyClient()


