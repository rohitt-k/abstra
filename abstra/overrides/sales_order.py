import frappe
from erpnext.manufacturing.doctype.bom.bom import get_bom_items_as_dict
from frappe.utils import nowdate, flt

def on_submit(doc, method=None):
    frappe.enqueue(
        create_purchase_orders,
        doc=doc,
        queue="long",
        timeout=300,  
        job_name=f"Create PO for Sales Order {doc.name}"
    )
    frappe.msgprint(f"Background job started for creating Purchase Orders for {doc.name}")

def create_purchase_orders(doc):
    warehouse = (
        doc.set_warehouse
        or frappe.db.get_single_value("Stock Settings", "default_warehouse")
        or frappe.get_value(
            "Warehouse",
            {"is_group": 0, "disabled": 0, "company": doc.company},
            "name",
            order_by="creation",
        )
        or f"Stores - {doc.company}"
    )

    required_items = {}
    for so_item in doc.items:
        item_code = so_item.item_code
        qty = so_item.qty
        bom_no = so_item.bom_no or frappe.db.get_value("Item", item_code, "default_bom", cache=True)
        if not bom_no:
            required_items[item_code] = required_items.get(item_code, 0) + qty
        else:
            bom_items = get_bom_items_as_dict(bom_no, doc.company, qty=qty, fetch_exploded=True)
            for code, detail in bom_items.items():
                required_items[code] = required_items.get(code, 0) + detail["qty"]

    to_order = {}
    for item_code, required_qty in required_items.items():
        item = frappe.get_doc("Item", item_code)
        if not item.is_purchase_item:
            continue 

        reorder_level = 0
        reorder_qty = 0
        min_order_qty = flt(item.min_order_qty) or 0
        for rl in item.get("reorder_levels", []):
            if rl.warehouse == warehouse:
                reorder_level = flt(rl.warehouse_reorder_level) or 0
                reorder_qty = rl.warehouse_reorder_qty or 0
                break

        stock = flt(
            frappe.db.get_value(
                "Bin", {"item_code": item_code, "warehouse": warehouse}, "actual_qty"
            )
            or 0
        )

        order_qty = required_qty
        if stock < reorder_level:
            # order_qty += (reorder_level - stock) + reorder_qty
            order_qty +=  reorder_qty
        order_qty = max(order_qty, min_order_qty)

        if order_qty > 0:
            to_order[item_code] = {"qty": order_qty, "item": item, "required_qty": required_qty}

    supplier_items = {}  
    no_supplier_items = []  

    for item_code, data in to_order.items():
        item = data["item"]
        if not item.get("supplier_items"): 
            no_supplier_items.append(f"{item_code} (no supplier)")
            continue

        po_data = frappe.db.sql(
            """
            WITH last_10_records AS (
                SELECT poi.rate, po.supplier, COALESCE(po.transaction_date, po.creation) AS tx_date
                FROM `tabPurchase Order Item` poi
                JOIN `tabPurchase Order` po ON poi.parent = po.name
                WHERE poi.item_code = %s AND po.docstatus = 1
                ORDER BY tx_date DESC
                LIMIT 10
            )
            SELECT 
                supplier, 
                MIN(rate) AS lowest_rate,
                MAX(tx_date) AS latest_date  
            FROM last_10_records
            GROUP BY supplier
            ORDER BY lowest_rate ASC
            LIMIT 1; 
            """,
            (item_code,),
            as_dict=True,
        )

        if po_data:
            best_supplier = po_data[0].supplier
            best_rate = flt(po_data[0].lowest_rate)
            best_date = po_data[0].latest_date
        else:
            # Fallback: No last 10? Check any historical min rate across suppliers
            fallback_data = frappe.db.sql(
                """
                SELECT po.supplier, MIN(poi.rate) AS min_rate
                FROM `tabPurchase Order Item` poi
                JOIN `tabPurchase Order` po ON poi.parent = po.name
                WHERE poi.item_code = %s AND po.docstatus = 1
                GROUP BY po.supplier
                ORDER BY min_rate ASC
                LIMIT 1;
                """,
                (item_code,),
                as_dict=True,
            )
            if fallback_data:
                best_supplier = fallback_data[0].supplier
                best_rate = flt(fallback_data[0].min_rate)
                best_date = nowdate()  
            else:
                no_supplier_items.append(f"{item_code} (no purchase history)")
                continue

        # Group items by this best supplier
        if best_supplier not in supplier_items:
            supplier_items[best_supplier] = []
        supplier_items[best_supplier].append(
            {
                "item_code": item_code,
                "qty": data["qty"],
                "rate": best_rate,
            }
        )

    for supplier, items in supplier_items.items():
        po = frappe.get_doc(
            {
                "doctype": "Purchase Order",
                "supplier": supplier,
                "transaction_date": nowdate(),
                "company": doc.company,
                "schedule_date": doc.delivery_date or nowdate(),
                "set_warehouse": warehouse,
                "items": [],
                "sales_order": doc.name,  
            }
        )
        for it in items:
            po.append(
                "items",
                {
                    "item_code": it["item_code"],
                    "qty": it["qty"],
                    "rate": it["rate"],
                    "schedule_date": doc.delivery_date or nowdate(),
                    "warehouse": warehouse,
                    "sales_order": doc.name,
                },
            )
        po.insert(ignore_permissions=True)
        # po.submit()  # Uncommented: Submit to make active
    frappe.db.commit()  

    field_value = ", ".join(sorted(set(no_supplier_items))) if no_supplier_items else ""
    doc.db_set("custom_purchase_order_record", field_value, update_modified=False)
