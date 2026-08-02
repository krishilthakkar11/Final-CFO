import re
from lxml import etree
import datetime
from sqlalchemy.orm import Session
from app.models.company import Company
from app.models.tally_log import TallyXmlLog
from app.models.group import Group
from app.models.ledger import Ledger
from app.models.stock_group import StockGroup
from app.models.stock_item import StockItem
from app.models.unit import Unit
from app.models.currency import Currency
from app.models.voucher_type import VoucherType
from app.models.voucher import Voucher
from app.models.ledger_entry import LedgerEntry
from app.models.stock_entry import StockEntry

def clean_xml(xml_str: str) -> str:
    """
    Cleans raw XML string by removing invalid control characters and their entity references.
    """
    # Remove decimal entity references like &#4; or &#04;
    xml_str = re.sub(r'&#(0?[0-8]|1[1-2]|1[4-9]|2[0-9]|3[0-1]);', '', xml_str)
    # Remove hexadecimal entity references like &#x04;
    xml_str = re.sub(r'&#x0?([0-8a-fA-F]|1[1-2]|1[4-9]|2[0-9]|3[0-1]);', '', xml_str)
    # Remove raw control characters
    xml_str = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', xml_str)
    # Strip Tally's custom field UDF prefix from opening and closing tags to prevent namespace prefix errors
    xml_str = re.sub(r'<UDF:', '<', xml_str)
    xml_str = re.sub(r'</UDF:', '</', xml_str)
    return xml_str

def xml_to_dict(element) -> dict | list | str:
    """
    Recursively converts an lxml XML element into a JSON-serializable Python dictionary/list.
    """
    if not len(element):
        return element.text.strip() if element.text else ""
        
    result = {}
    for child in element:
        child_val = xml_to_dict(child)
        if child.tag in result:
            if isinstance(result[child.tag], list):
                result[child.tag].append(child_val)
            else:
                result[child.tag] = [result[child.tag], child_val]
        else:
            result[child.tag] = child_val
            
    if element.attrib:
        result["_attributes"] = dict(element.attrib)
        
    return result

class TallyParser:
    def parse_and_register_companies(self, db: Session, raw_xml: str, company_id_map: dict = None) -> list[Company]:
        """
        Parses Tally's active companies response and registers them in Postgres.
        If company_id_map is provided, reuses existing company UUIDs for multi-database alignment.
        """
        try:
            cleaned_xml = clean_xml(raw_xml)
            root = etree.fromstring(cleaned_xml.encode("utf-8"))
            
            registered_companies = []
            
            # Find all company nodes in Tally XML response
            company_nodes = root.xpath("//COMPANY")
            
            if not company_nodes:
                company_nodes = root.xpath("//COMPANYNAME")

            for comp_node in company_nodes:
                name = None
                if comp_node.tag == "COMPANYNAME":
                    name = comp_node.text.strip() if comp_node.text else None
                else:
                    name_node = comp_node.find("NAME")
                    if name_node is not None and name_node.text:
                        name = name_node.text.strip()
                    else:
                        name = comp_node.attrib.get("NAME")

                if not name:
                    continue

                gst_node = comp_node.find("HASGST")
                has_gst = gst_node.text.strip().lower() in ("yes", "true") if gst_node is not None and gst_node.text else True

                stock_node = comp_node.find("HASSTOCK")
                has_stock = stock_node.text.strip().lower() in ("yes", "true") if stock_node is not None and stock_node.text else True

                integrated_node = comp_node.find("ISINTEGRATED")
                is_integrated = integrated_node.text.strip().lower() in ("yes", "true") if integrated_node is not None and integrated_node.text else True

                # Extract books starting date from Tally company details
                start_date = datetime.datetime(2019, 4, 1)
                books_from_node = comp_node.find("BOOKSFROM")
                starting_from_node = comp_node.find("STARTINGFROM")
                
                date_str = None
                if books_from_node is not None and books_from_node.text:
                    date_str = books_from_node.text.strip()
                elif starting_from_node is not None and starting_from_node.text:
                    date_str = starting_from_node.text.strip()
                
                if date_str:
                    try:
                        start_date = datetime.datetime.strptime(date_str, "%Y%m%d")
                    except Exception as e:
                        print(f"Warning: Failed to parse company starting date '{date_str}' for {name}: {e}")
                
                # Check if company already exists
                company = db.query(Company).filter(Company.name == name).first()
                
                target_company_id = company_id_map.get(name) if company_id_map else None

                if company:
                    # Update capabilities & sync metadata
                    company.has_gst = has_gst
                    company.has_stock = has_stock
                    company.is_integrated = is_integrated
                    company.start_date = start_date
                    company.last_sync_time = datetime.datetime.now(datetime.timezone.utc)
                    if target_company_id and str(company.company_id) != str(target_company_id):
                        company.company_id = target_company_id
                    print(f"Updating existing company: {name} (ID: {company.company_id})")
                else:
                    # Insert new company
                    company_kwargs = {
                        "name": name,
                        "start_date": start_date,
                        "has_gst": has_gst,
                        "has_stock": has_stock,
                        "is_integrated": is_integrated,
                        "last_sync_time": datetime.datetime.now(datetime.timezone.utc)
                    }
                    if target_company_id:
                        company_kwargs["company_id"] = target_company_id
                    company = Company(**company_kwargs)
                    db.add(company)
                    print(f"Registering new company: {name} (ID: {company.company_id})")
                
                db.commit()
                db.refresh(company)
                
                # Save raw XML log
                log_entry = TallyXmlLog(
                    company_id=company.company_id,
                    payload_type="company_metadata",
                    raw_xml=etree.tostring(comp_node, encoding="utf-8").decode("utf-8"),
                    status="parsed"
                )
                db.add(log_entry)
                db.commit()
                
                registered_companies.append(company)
                
            return registered_companies
            
        except Exception as e:
            db.rollback()
            raise RuntimeError(f"XML Parsing or DB Ingestion failed. Error: {e}")

    def parse_and_store_groups(self, db: Session, company_id: str, raw_xml: str) -> int:
        """
        Parses Tally's Group collection XML and registers/updates them in Postgres.
        """
        try:
            cleaned_xml = clean_xml(raw_xml)
            root = etree.fromstring(cleaned_xml.encode('utf-8'))
            group_nodes = root.xpath("//GROUP")
            
            count = 0
            synced_names = []
            for node in group_nodes:
                name_node = node.find("NAME")
                name = name_node.text.strip() if name_node is not None and name_node.text else node.get("NAME")
                if name:
                    name = name.strip()
                if not name:
                    continue
                
                synced_names.append(name)
                parent_node = node.find("PARENT")
                parent_name = parent_node.text.strip() if parent_node is not None and parent_node.text else None
                if parent_name:
                    parent_name = parent_name.strip()
                
                # Upsert Group
                group = db.query(Group).filter(Group.company_id == company_id, Group.name == name).first()
                if group:
                    group.parent_name = parent_name
                    group.tally_fields = xml_to_dict(node)
                    group.is_deleted = False
                else:
                    group = Group(
                        company_id=company_id,
                        name=name,
                        parent_name=parent_name,
                        tally_fields=xml_to_dict(node),
                        is_deleted=False
                    )
                    db.add(group)
                count += 1
            
            if synced_names:
                db.query(Group).filter(
                    Group.company_id == company_id,
                    Group.name.notin_(synced_names)
                ).update({"is_deleted": True}, synchronize_session=False)

            db.commit()
            return count
        except Exception as e:
            db.rollback()
            raise RuntimeError(f"Parsing Groups failed: {e}")

    def parse_and_store_ledgers(self, db: Session, company_id: str, raw_xml: str, update_deleted: bool = True) -> int:
        """
        Parses Tally's Ledger collection XML and registers/updates them in Postgres.
        """
        try:
            cleaned_xml = clean_xml(raw_xml)
            root = etree.fromstring(cleaned_xml.encode('utf-8'))
            ledger_nodes = root.xpath("//LEDGER")
            
            count = 0
            synced_names = []
            parsed_ledgers_in_batch = {}
            for node in ledger_nodes:
                name_node = node.find("NAME")
                name = name_node.text.strip() if name_node is not None and name_node.text else node.get("NAME")
                if name:
                    name = name.strip()
                if not name:
                    continue
                
                synced_names.append(name)
                group_node = node.find("PARENT")
                group_name = group_node.text.strip() if group_node is not None and group_node.text else "Suspense Account"
                if group_name:
                    group_name = group_name.strip()
                
                op_bal_node = node.find("OPENINGBALANCE")
                op_bal = 0.0
                raw_op_bal = 0.0
                if op_bal_node is not None and op_bal_node.text:
                    try:
                        raw_op_bal = float(op_bal_node.text.strip())
                        op_bal = abs(raw_op_bal)
                    except ValueError:
                        op_bal = 0.0
                
                # In Tally XML, negative value indicates Debit (is_deemed_positive = True), 
                # and positive/no sign indicates Credit (is_deemed_positive = False).
                # We only fall back to the deemed_node if the balance is exactly 0.00,
                # because Tally defaults ISDEEMEDPOSITIVE to Yes for all Debtors regardless of actual balance side.
                if raw_op_bal != 0.0:
                    is_deemed_positive = (raw_op_bal < 0)
                else:
                    deemed_node = node.find("ISDEEMEDPOSITIVE")
                    if deemed_node is not None and deemed_node.text:
                        is_deemed_positive = deemed_node.text.strip().lower() in ("yes", "true")
                    else:
                        is_deemed_positive = True
                
                # Upsert Ledger
                ledger = parsed_ledgers_in_batch.get(name)
                if not ledger:
                    ledger = db.query(Ledger).filter(Ledger.company_id == company_id, Ledger.name == name).first()
                
                if ledger:
                    ledger.group_name = group_name
                    ledger.opening_balance = op_bal
                    ledger.is_deemed_positive = is_deemed_positive
                    
                    new_tf = xml_to_dict(node)
                    if group_name.lower() == "stock-in-hand" and ledger.tally_fields:
                        old_list = ledger.tally_fields.get("LEDGERCLOSINGVALUES.LIST", [])
                        if isinstance(old_list, dict):
                            old_list = [old_list]
                        elif not isinstance(old_list, list):
                            old_list = []
                            
                        new_list = new_tf.get("LEDGERCLOSINGVALUES.LIST", [])
                        if isinstance(new_list, dict):
                            new_list = [new_list]
                        elif not isinstance(new_list, list):
                            new_list = []
                            
                        merged_map = {entry.get("DATE"): entry for entry in old_list if entry.get("DATE")}
                        for entry in new_list:
                            if entry.get("DATE"):
                                merged_map[entry.get("DATE")] = entry
                                
                        new_tf["LEDGERCLOSINGVALUES.LIST"] = sorted(list(merged_map.values()), key=lambda x: x.get("DATE", ""))
                        
                    ledger.tally_fields = new_tf
                    ledger.is_deleted = False
                else:
                    ledger = Ledger(
                        company_id=company_id,
                        name=name,
                        group_name=group_name,
                        opening_balance=op_bal,
                        is_deemed_positive=is_deemed_positive,
                        tally_fields=xml_to_dict(node),
                        is_deleted=False
                    )
                    db.add(ledger)
                
                parsed_ledgers_in_batch[name] = ledger
                count += 1
                
            if update_deleted and synced_names:
                db.query(Ledger).filter(
                    Ledger.company_id == company_id,
                    Ledger.name.notin_(synced_names)
                ).update({"is_deleted": True}, synchronize_session=False)

            db.commit()
            return count
        except Exception as e:
            db.rollback()
            raise RuntimeError(f"Parsing Ledgers failed: {e}")

    def parse_and_store_stock_groups(self, db: Session, company_id: str, raw_xml: str) -> int:
        """
        Parses Tally's StockGroup collection XML and registers/updates them in Postgres.
        """
        try:
            cleaned_xml = clean_xml(raw_xml)
            root = etree.fromstring(cleaned_xml.encode('utf-8'))
            nodes = root.xpath("//STOCKGROUP")
            
            count = 0
            synced_names = []
            for node in nodes:
                name_node = node.find("NAME")
                name = name_node.text.strip() if name_node is not None and name_node.text else node.get("NAME")
                if name:
                    name = name.strip()
                if not name:
                    continue
                
                synced_names.append(name)
                parent_node = node.find("PARENT")
                parent_name = parent_node.text.strip() if parent_node is not None and parent_node.text else None
                if parent_name:
                    parent_name = parent_name.strip()
                
                # Upsert StockGroup
                sg = db.query(StockGroup).filter(StockGroup.company_id == company_id, StockGroup.name == name).first()
                if sg:
                    sg.parent_name = parent_name
                    sg.tally_fields = xml_to_dict(node)
                    sg.is_deleted = False
                else:
                    sg = StockGroup(
                        company_id=company_id,
                        name=name,
                        parent_name=parent_name,
                        tally_fields=xml_to_dict(node),
                        is_deleted=False
                    )
                    db.add(sg)
                count += 1
            
            if synced_names:
                db.query(StockGroup).filter(
                    StockGroup.company_id == company_id,
                    StockGroup.name.notin_(synced_names)
                ).update({"is_deleted": True}, synchronize_session=False)

            db.commit()
            return count
        except Exception as e:
            db.rollback()
            raise RuntimeError(f"Parsing Stock Groups failed: {e}")

    def parse_and_store_stock_items(self, db: Session, company_id: str, raw_xml: str) -> int:
        """
        Parses Tally's StockItem collection XML and registers/updates them in Postgres.
        """
        def parse_tally_qty(val_str: str) -> float:
            if not val_str:
                return 0.0
            cleaned = val_str.replace(',', '').strip()
            match = re.search(r'[-+]?\d*\.\d+|\d+', cleaned)
            return abs(float(match.group())) if match else 0.0

        try:
            cleaned_xml = clean_xml(raw_xml)
            root = etree.fromstring(cleaned_xml.encode('utf-8'))
            nodes = root.xpath("//STOCKITEM")
            
            count = 0
            synced_names = []
            for node in nodes:
                name_node = node.find("NAME")
                name = name_node.text.strip() if name_node is not None and name_node.text else node.get("NAME")
                if name:
                    name = name.strip()
                if not name:
                    continue
                
                synced_names.append(name)
                parent_node = node.find("PARENT")
                stock_group_name = parent_node.text.strip() if parent_node is not None and parent_node.text else None
                if stock_group_name:
                    stock_group_name = stock_group_name.strip()
                
                uom_node = node.find("BASEUNITS")
                uom = uom_node.text.strip() if uom_node is not None and uom_node.text else None
                if uom:
                    uom = uom.strip()
                
                op_bal_node = node.find("OPENINGBALANCE")
                opening_balance = parse_tally_qty(op_bal_node.text) if op_bal_node is not None else 0.0
                
                op_rate_node = node.find("OPENINGRATE")
                opening_rate = parse_tally_qty(op_rate_node.text) if op_rate_node is not None else 0.0
                
                op_val_node = node.find("OPENINGVALUE")
                opening_value = parse_tally_qty(op_val_node.text) if op_val_node is not None else 0.0
                
                # Upsert StockItem
                si = db.query(StockItem).filter(StockItem.company_id == company_id, StockItem.name == name).first()
                if si:
                    si.stock_group_name = stock_group_name
                    si.uom = uom
                    si.opening_balance = opening_balance
                    si.opening_rate = opening_rate
                    si.opening_value = opening_value
                    si.tally_fields = xml_to_dict(node)
                    si.is_deleted = False
                else:
                    si = StockItem(
                        company_id=company_id,
                        name=name,
                        stock_group_name=stock_group_name,
                        uom=uom,
                        opening_balance=opening_balance,
                        opening_rate=opening_rate,
                        opening_value=opening_value,
                        tally_fields=xml_to_dict(node),
                        is_deleted=False
                    )
                    db.add(si)
                count += 1
                
            if synced_names:
                db.query(StockItem).filter(
                    StockItem.company_id == company_id,
                    StockItem.name.notin_(synced_names)
                ).update({"is_deleted": True}, synchronize_session=False)

            db.commit()
            return count
        except Exception as e:
            db.rollback()
            raise RuntimeError(f"Parsing Stock Items failed: {e}")

    def parse_and_append_ledger_opening_as_closing(self, db: Session, company_id: str, raw_xml: str, target_date: datetime.date) -> int:
        """
        Parses ledger XML as of sync_start, finds Stock-in-Hand ledgers,
        and saves/prepends their OPENINGBALANCE as a closing stock record on target_date (day_before).
        """
        try:
            cleaned_xml = clean_xml(raw_xml)
            root = etree.fromstring(cleaned_xml.encode('utf-8'))
            ledger_nodes = root.xpath("//LEDGER")
            
            count = 0
            date_str = target_date.strftime("%Y%m%d")
            for node in ledger_nodes:
                name_node = node.find("NAME")
                name = name_node.text.strip() if name_node is not None and name_node.text else node.get("NAME")
                if name:
                    name = name.strip()
                if not name:
                    continue
                
                group_node = node.find("PARENT")
                group_name = group_node.text.strip() if group_node is not None and group_node.text else ""
                
                if group_name.lower() == "stock-in-hand":
                    op_bal_node = node.find("OPENINGBALANCE")
                    op_bal_val = 0.0
                    if op_bal_node is not None and op_bal_node.text:
                        try:
                            # Keep it negative in list to match Tally's format (-amount)
                            op_bal_val = float(op_bal_node.text.strip())
                        except ValueError:
                            op_bal_val = 0.0
                    
                    if op_bal_val != 0.0:
                        # Find the ledger in database
                        ledger = db.query(Ledger).filter(Ledger.company_id == company_id, Ledger.name == name).first()
                        if ledger:
                            tf = ledger.tally_fields or {}
                            if "LEDGERCLOSINGVALUES.LIST" not in tf:
                                tf["LEDGERCLOSINGVALUES.LIST"] = []
                            elif isinstance(tf["LEDGERCLOSINGVALUES.LIST"], dict):
                                tf["LEDGERCLOSINGVALUES.LIST"] = [tf["LEDGERCLOSINGVALUES.LIST"]]
                            elif not isinstance(tf["LEDGERCLOSINGVALUES.LIST"], list):
                                tf["LEDGERCLOSINGVALUES.LIST"] = []
                            
                            # Check if entry for target_date already exists, if so update it, else append
                            existing_entry = None
                            for entry in tf["LEDGERCLOSINGVALUES.LIST"]:
                                if entry.get("DATE") == date_str:
                                    existing_entry = entry
                                    break
                            
                            if existing_entry:
                                existing_entry["AMOUNT"] = f"{op_bal_val:.2f}"
                            else:
                                tf["LEDGERCLOSINGVALUES.LIST"].append({
                                    "DATE": date_str,
                                    "AMOUNT": f"{op_bal_val:.2f}"
                                })
                            
                            # Sort by date
                            tf["LEDGERCLOSINGVALUES.LIST"].sort(key=lambda x: x.get("DATE", ""))
                            ledger.tally_fields = tf
                            from sqlalchemy.orm.attributes import flag_modified
                            flag_modified(ledger, "tally_fields")
                            db.add(ledger)
                            count += 1
            db.commit()
            return count
        except Exception as e:
            db.rollback()
            raise RuntimeError(f"Appending opening stock ledger failed: {e}")

    def parse_and_append_stock_item_closing_values(self, db: Session, company_id: str, raw_xml: str, as_of_date: datetime.date) -> int:
        """
        Parses the StockItem collection XML containing closing values as of `as_of_date`
        and appends/updates the historical value in the STOCKCLOSINGVALUES.LIST under tally_fields.
        Calculates correct signs (positive for Debit/asset, negative for Credit/negative asset) by verifying movements.
        """
        try:
            cleaned_xml = clean_xml(raw_xml)
            root = etree.fromstring(cleaned_xml.encode('utf-8'))
            nodes = root.xpath("//STOCKITEM")
            
            count = 0
            date_str = as_of_date.strftime("%Y%m%d")
            for node in nodes:
                name_node = node.find("NAME")
                name = name_node.text.strip() if name_node is not None and name_node.text else node.get("NAME")
                if name:
                    name = name.strip()
                if not name:
                    continue
                
                # Fetch closing value from XML
                cv_node = node.find("CLOSINGVALUE")
                cv_val = 0.0
                if cv_node is not None and cv_node.text:
                    try:
                        cv_text = cv_node.text.strip()
                        # In Tally's XML:
                        # - A negative CLOSINGVALUE (e.g. -2944.79) represents a debit balance (positive stock asset)
                        # - A positive CLOSINGVALUE (e.g. 1223.24) represents a credit balance (negative stock asset)
                        raw_val = float(cv_text)
                        if raw_val < 0.0:
                            cv_val = abs(raw_val)
                        elif raw_val > 0.0:
                            cv_val = -abs(raw_val)
                        else:
                            cv_val = 0.0
                    except ValueError:
                        cv_val = 0.0
                
                cv_str = f"{cv_val:.2f}"
                
                # Find the StockItem in DB
                si = db.query(StockItem).filter(StockItem.company_id == company_id, StockItem.name == name).first()
                if si:
                    # Update JSON tally_fields
                    tf = si.tally_fields
                    if tf is None:
                        tf = {}
                    
                    hist = tf.get("STOCKCLOSINGVALUES.LIST", [])
                    if isinstance(hist, dict):
                        hist = [hist]
                    elif not isinstance(hist, list):
                        hist = []
                    
                    # Remove any existing entry for this date to avoid duplicates
                    hist = [entry for entry in hist if entry.get("DATE") != date_str]
                    
                    # Append new entry
                    hist.append({"DATE": date_str, "AMOUNT": cv_str})
                    
                    tf["STOCKCLOSINGVALUES.LIST"] = hist
                    si.tally_fields = tf
                    # Ensure sqlalchemy tracks changes
                    from sqlalchemy.orm.attributes import flag_modified
                    flag_modified(si, "tally_fields")
                    count += 1
            
            db.commit()
            return count
        except Exception as e:
            db.rollback()
            raise RuntimeError(f"Parsing and appending stock item closing values failed: {e}")


    def parse_and_store_units(self, db: Session, company_id: str, raw_xml: str) -> int:
        """
        Parses Tally's Unit collection XML and registers/updates them in Postgres.
        """
        try:
            cleaned_xml = clean_xml(raw_xml)
            root = etree.fromstring(cleaned_xml.encode('utf-8'))
            nodes = root.xpath("//UNIT")
            
            count = 0
            synced_names = []
            for node in nodes:
                name_node = node.find("NAME")
                name = name_node.text.strip() if name_node is not None and name_node.text else node.get("NAME")
                if name:
                    name = name.strip()
                if not name:
                    continue
                
                synced_names.append(name)
                formal_node = node.find("ORIGINALNAME")
                formal_name = formal_node.text.strip() if formal_node is not None and formal_node.text else None
                if formal_name:
                    formal_name = formal_name.strip()
                
                # Upsert Unit
                unit = db.query(Unit).filter(Unit.company_id == company_id, Unit.name == name).first()
                if unit:
                    unit.formal_name = formal_name
                    unit.tally_fields = xml_to_dict(node)
                    unit.is_deleted = False
                else:
                    unit = Unit(
                        company_id=company_id,
                        name=name,
                        formal_name=formal_name,
                        tally_fields=xml_to_dict(node),
                        is_deleted=False
                    )
                    db.add(unit)
                count += 1
                
            if synced_names:
                db.query(Unit).filter(
                    Unit.company_id == company_id,
                    Unit.name.notin_(synced_names)
                ).update({"is_deleted": True}, synchronize_session=False)

            db.commit()
            return count
        except Exception as e:
            db.rollback()
            raise RuntimeError(f"Parsing Units failed: {e}")

    def parse_and_store_currencies(self, db: Session, company_id: str, raw_xml: str) -> int:
        """
        Parses Tally's Currency collection XML and registers/updates them in Postgres.
        """
        try:
            cleaned_xml = clean_xml(raw_xml)
            root = etree.fromstring(cleaned_xml.encode('utf-8'))
            nodes = root.xpath("//CURRENCY")
            
            count = 0
            synced_symbols = []
            for node in nodes:
                name_node = node.find("NAME")
                symbol = name_node.text.strip() if name_node is not None and name_node.text else node.get("NAME")
                if symbol:
                    symbol = symbol.strip()
                if not symbol:
                    continue
                
                synced_symbols.append(symbol)
                formal_node = node.find("MAILINGNAME")
                formal_name = formal_node.text.strip() if formal_node is not None and formal_node.text else None
                if formal_name:
                    formal_name = formal_name.strip()
                
                # Upsert Currency
                curr = db.query(Currency).filter(Currency.company_id == company_id, Currency.symbol == symbol).first()
                if curr:
                    curr.formal_name = formal_name
                    curr.tally_fields = xml_to_dict(node)
                    curr.is_deleted = False
                else:
                    curr = Currency(
                        company_id=company_id,
                        symbol=symbol,
                        formal_name=formal_name,
                        tally_fields=xml_to_dict(node),
                        is_deleted=False
                    )
                    db.add(curr)
                count += 1
                
            if synced_symbols:
                db.query(Currency).filter(
                    Currency.company_id == company_id,
                    Currency.symbol.notin_(synced_symbols)
                ).update({"is_deleted": True}, synchronize_session=False)

            db.commit()
            return count
        except Exception as e:
            db.rollback()
            raise RuntimeError(f"Parsing Currencies failed: {e}")

    def parse_and_store_voucher_types(self, db: Session, company_id: str, raw_xml: str) -> int:
        """
        Parses Tally's VoucherType collection XML and registers/updates them in Postgres.
        """
        try:
            cleaned_xml = clean_xml(raw_xml)
            root = etree.fromstring(cleaned_xml.encode('utf-8'))
            nodes = root.xpath("//VOUCHERTYPE")
            
            count = 0
            synced_names = []
            for node in nodes:
                name_node = node.find("NAME")
                name = name_node.text.strip() if name_node is not None and name_node.text else node.get("NAME")
                if name:
                    name = name.strip()
                if not name:
                    continue
                
                synced_names.append(name)
                parent_node = node.find("PARENT")
                parent_type = parent_node.text.strip() if parent_node is not None and parent_node.text else name
                if parent_type:
                    parent_type = parent_type.strip()
                
                # Upsert VoucherType
                vt = db.query(VoucherType).filter(VoucherType.company_id == company_id, VoucherType.name == name).first()
                if vt:
                    vt.parent_type = parent_type
                    vt.tally_fields = xml_to_dict(node)
                    vt.is_deleted = False
                else:
                    vt = VoucherType(
                        company_id=company_id,
                        name=name,
                        parent_type=parent_type,
                        tally_fields=xml_to_dict(node),
                        is_deleted=False
                    )
                    db.add(vt)
                count += 1
                
            if synced_names:
                db.query(VoucherType).filter(
                    VoucherType.company_id == company_id,
                    VoucherType.name.notin_(synced_names)
                ).update({"is_deleted": True}, synchronize_session=False)

            db.commit()
            return count
        except Exception as e:
            db.rollback()
            raise RuntimeError(f"Parsing Voucher Types failed: {e}")

    def parse_and_store_vouchers(self, db: Session, company_id: str, raw_xml: str) -> int:
        """
        Parses Tally's Voucher collection XML and stores/updates vouchers, ledger entries, and stock entries.
        """
        def parse_tally_qty(val_str: str) -> float:
            if not val_str:
                return 0.0
            cleaned = val_str.replace(',', '').strip()
            match = re.search(r'[-+]?\d*\.\d+|\d+', cleaned)
            return abs(float(match.group())) if match else 0.0

        try:
            cleaned_xml = clean_xml(raw_xml)
            root = etree.fromstring(cleaned_xml.encode('utf-8'))
            voucher_nodes = root.xpath("//VOUCHER")
            
            count = 0
            synced_guids = []
            for node in voucher_nodes:
                guid_node = node.find("GUID")
                tally_guid = guid_node.text.strip() if guid_node is not None and guid_node.text else node.get("GUID")
                if not tally_guid:
                    continue
                synced_guids.append(tally_guid)
                
                # Date
                date_node = node.find("DATE")
                if date_node is not None and date_node.text:
                    try:
                        date_val = datetime.datetime.strptime(date_node.text.strip(), "%Y%m%d").date()
                    except ValueError:
                        continue
                else:
                    continue
                
                # Columns
                vtype_node = node.find("VOUCHERTYPENAME")
                voucher_type = vtype_node.text.strip() if vtype_node is not None and vtype_node.text else "Journal"
                if voucher_type:
                    voucher_type = voucher_type.strip()
                
                vnum_node = node.find("VOUCHERNUMBER")
                voucher_number = vnum_node.text.strip() if vnum_node is not None and vnum_node.text else None
                if voucher_number:
                    voucher_number = voucher_number.strip()
                
                ref_node = node.find("REFERENCE")
                reference_number = ref_node.text.strip() if ref_node is not None and ref_node.text else None
                if reference_number:
                    reference_number = reference_number.strip()
                
                party_node = node.find("PARTYLEDGERNAME")
                party_ledger_name = party_node.text.strip() if party_node is not None and party_node.text else None
                if party_ledger_name:
                    party_ledger_name = party_ledger_name.strip()
                
                narr_node = node.find("NARRATION")
                narration = narr_node.text.strip() if narr_node is not None and narr_node.text else None
                if narration:
                    narration = narration.strip()
                
                # Upsert Voucher
                voucher = db.query(Voucher).filter(Voucher.company_id == company_id, Voucher.tally_guid == tally_guid).first()
                if voucher:
                    voucher.date = date_val
                    voucher.voucher_type = voucher_type
                    voucher.voucher_number = voucher_number
                    voucher.reference_number = reference_number
                    voucher.party_ledger_name = party_ledger_name
                    voucher.narration = narration
                    voucher.tally_fields = xml_to_dict(node)
                    
                    # Cascade delete children
                    db.query(LedgerEntry).filter(LedgerEntry.voucher_id == voucher.voucher_id).delete()
                    db.query(StockEntry).filter(StockEntry.voucher_id == voucher.voucher_id).delete()
                else:
                    voucher = Voucher(
                        company_id=company_id,
                        date=date_val,
                        voucher_type=voucher_type,
                        voucher_number=voucher_number,
                        reference_number=reference_number,
                        party_ledger_name=party_ledger_name,
                        narration=narration,
                        tally_guid=tally_guid,
                        tally_fields=xml_to_dict(node)
                    )
                    db.add(voucher)
                    db.flush()
                
                # Parse Ledger Entries
                ledger_nodes = node.xpath(".//ALLLEDGERENTRIES.LIST")
                if not ledger_nodes:
                    ledger_nodes = node.xpath(".//LEDGERENTRIES.LIST")
                for le_node in ledger_nodes:
                    l_name_node = le_node.find("LEDGERNAME")
                    ledger_name = l_name_node.text.strip() if l_name_node is not None and l_name_node.text else None
                    if ledger_name:
                        ledger_name = ledger_name.strip()
                    if not ledger_name:
                        continue
                    
                    amt_node = le_node.find("AMOUNT")
                    if amt_node is not None and amt_node.text:
                        try:
                            amount_val = float(amt_node.text.strip().replace(',', ''))
                        except ValueError:
                            amount_val = 0.0
                    else:
                        amount_val = 0.0
                    
                    is_debit = amount_val < 0
                    
                    db.add(LedgerEntry(
                        voucher_id=voucher.voucher_id,
                        company_id=company_id,
                        ledger_name=ledger_name,
                        amount=abs(amount_val),
                        is_debit=is_debit,
                        tally_fields=None
                    ))
                
                # Parse Stock Entries
                stock_nodes = node.xpath(".//ALLINVENTORYENTRIES.LIST | .//INVENTORYENTRIES.LIST")
                for s_node in stock_nodes:
                    item_name_node = s_node.find("STOCKITEMNAME")
                    stock_item_name = item_name_node.text.strip() if item_name_node is not None and item_name_node.text else None
                    if stock_item_name:
                        stock_item_name = stock_item_name.strip()
                    if not stock_item_name:
                        continue
                    
                    qty_node = s_node.find("BILLEDQTY")
                    if qty_node is None:
                        qty_node = s_node.find("ACTUALQTY")
                    quantity = parse_tally_qty(qty_node.text) if qty_node is not None else 0.0
                    
                    rate_node = s_node.find("RATE")
                    rate = parse_tally_qty(rate_node.text) if rate_node is not None else 0.0
                    
                    amt_node = s_node.find("AMOUNT")
                    if amt_node is not None and amt_node.text:
                        try:
                            # Keep the sign (negative for Inward/Debit, positive for Outward/Credit in Tally)
                            amount_val = float(amt_node.text.strip().replace(',', ''))
                        except ValueError:
                            amount_val = 0.0
                    else:
                        amount_val = 0.0
                    
                    uom = None
                    if qty_node is not None and qty_node.text:
                        parts = qty_node.text.strip().split()
                        if len(parts) > 1:
                            uom = parts[1].strip()
                    
                    db.add(StockEntry(
                        voucher_id=voucher.voucher_id,
                        company_id=company_id,
                        stock_item_name=stock_item_name,
                        quantity=quantity,
                        rate=rate,
                        amount=amount_val,
                        uom=uom,
                        tally_fields=None
                    ))
                
                count += 1
            
            db.commit()
            return count
        except Exception as e:
            db.rollback()
            raise RuntimeError(f"Parsing Vouchers failed: {e}")

    def parse_trial_balance_group_balance(self, raw_xml: str, group_name: str) -> float:
        """
        Parses Trial Balance XML response and returns the net closing balance of the specified group.
        - For Sales Accounts (normally credit), credit is positive and debit is negative.
        - For Purchase Accounts (normally debit), debit is positive and credit is negative.
        """
        try:
            cleaned = clean_xml(raw_xml)
            root = etree.fromstring(cleaned.encode('utf-8'))
            names = [n.text.strip() for n in root.xpath("//DSPACCNAME/DSPDISPNAME")]
            infos = root.xpath("//DSPACCINFO")
            
            for name, info in zip(names, infos):
                if name.lower() == group_name.lower():
                    dr_node = info.find(".//DSPCLDRAMT/DSPCLDRAMTA")
                    cr_node = info.find(".//DSPCLCRAMT/DSPCLCRAMTA")
                    dr = abs(float(dr_node.text.strip())) if dr_node is not None and dr_node.text else 0.0
                    cr = abs(float(cr_node.text.strip())) if cr_node is not None and cr_node.text else 0.0
                    
                    if "sales" in group_name.lower():
                        return cr - dr
                    else:
                        return dr - cr
        except Exception:
            pass
        return 0.0

tally_parser = TallyParser()
