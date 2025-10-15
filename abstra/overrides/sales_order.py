import frappe
# from frappe.model.mapper import get_mapped_doc
# from frappe.utils import flt

def on_submit(doc, method=None):
    pass
#     """
#     1. Finds the best supplier (least rate, prioritizing Price List then History) for each Sales Order (SO) item.
#     2. Groups the SO items by the best supplier.
#     3. Creates multiple Purchase Orders (POs), one for each unique best supplier.
#     """
#     frappe.msgprint("Sales Order submitted successfully! Starting direct PO creation...")

#     try:
#         # Step 1 & 2: Find best suppliers and group items
#         supplier_item_groups = group_items_by_least_rate_supplier(doc)

#         if not supplier_item_groups:
#             frappe.msgprint("No items qualify for purchase or no best rates/suppliers found.", title="Info")
#             return

#         # Step 3: Create Purchase Orders for each supplier group
#         created_pos = create_multiple_purchase_orders(doc, supplier_item_groups)

#         if created_pos:
#             po_list = ", ".join(created_pos)
#             frappe.msgprint(f"Successfully created multiple Purchase Orders: {po_list}", title="Success")
#         else:
#             frappe.msgprint("No Purchase Orders were created.", title="Info")

#     except Exception as e:
#         frappe.log_error(title="Direct PO Creation Failed", message=str(e))
#         frappe.throw(f"Failed to complete procurement process: {e}")

# # ----------------------------------------------------------------------
# # Rate Determination and Grouping
# # ----------------------------------------------------------------------

# def group_items_by_least_rate_supplier(so_doc):
#     """Iterates through SO items to find and group them by the best supplier and rate."""
#     supplier_item_groups = {} # {supplier_name: [(so_item, rate), ...]}

#     for item in so_doc.items:
#         if not check_item_for_purchase(item.item_code):
#             continue

#         best_info = get_best_rate_and_supplier(item.item_code) # Returns {'supplier': str, 'rate': float}

#         if best_info and best_info.get('supplier'):
#             supplier = best_info['supplier']
#             rate = best_info['rate']

#             # Group the item and its determined rate under its best supplier
#             if supplier not in supplier_item_groups:
#                 supplier_item_groups[supplier] = []
#             supplier_item_groups[supplier].append((item, rate))
#         else:
#             frappe.msgprint(f"Skipping item {item.item_code}: No best rate found from Price List or Purchase History.", title="Warning")

#     return supplier_item_groups

# def get_best_rate_and_supplier(item_code):
#     """
#     Finds the best (lowest) rate and corresponding supplier.
#     Priority 1: Supplier Price List (Buying)
#     Priority 2: Lowest Rate from Purchase History (Prioritizing most recent lowest rate)
#     """

#     # Priority 2: Fallback to Purchase History (MODIFIED SORTING)
#     # Sorts by rate ascending (lowest first), then by transaction_date descending (most recent first)
#     query = """
#         SELECT
#             po.supplier,
#             poi.rate
#         FROM
#             `tabPurchase Order Item` poi
#         JOIN
#             `tabPurchase Order` po ON poi.parent = po.name
#         WHERE
#             poi.item_code = %(item_code)s
#             AND po.docstatus = 1
#         ORDER BY
#             poi.rate ASC, po.transaction_date DESC
#         LIMIT 1
#     """

#     history_rate_info = frappe.db.sql(query, {'item_code': item_code}, as_dict=True)

#     if history_rate_info:
#         return {
#             'supplier': history_rate_info[0]['supplier'],
#             'rate': flt(history_rate_info[0]['rate'])
#         }

#     return None

# # The rest of the on_submit script remains the same, relying on this function.

# def check_item_for_purchase(item_code):
#     """Only consider items that are stock items and not services."""
#     is_stock_item = frappe.db.get_value("Item", item_code, "is_stock_item")
#     if is_stock_item:
#         return True
#     return False

# # ----------------------------------------------------------------------
# # Purchase Order Creation
# # ----------------------------------------------------------------------

# def create_multiple_purchase_orders(so_doc, supplier_item_groups):
#     """Creates a PO for each supplier group."""
#     created_pos = []
    
#     for supplier, item_rate_pairs in supplier_item_groups.items():
#         po_name = create_purchase_order(so_doc, supplier, item_rate_pairs)
#         created_pos.append(po_name)
    
#     return created_pos

# def create_purchase_order(so_doc, supplier, item_rate_pairs):
#     """Creates a single PO for a specific supplier and list of (SO item, rate) tuples."""
    
#     po_doc = frappe.new_doc("Purchase Order")
#     po_doc.supplier = supplier
#     po_doc.company = so_doc.company
#     po_doc.currency = frappe.get_cached_value("Company", po_doc.company, "default_currency")

#     # Add items and link to the Sales Order
#     for so_item, rate in item_rate_pairs:
#         po_item = po_doc.append("items")
#         po_item.item_code = so_item.item_code
#         po_item.qty = so_item.qty
#         po_item.warehouse = so_item.warehouse
#         po_item.rate = rate # Use the determined best rate
        
#         # Link back to the Sales Order
#         po_item.sales_order = so_doc.name
#         po_item.sales_order_item = so_item.name
#         po_item.schedule_date = so_item.delivery_date

#     # Save and Submit
#     po_doc.insert(ignore_permissions=True)
#     po_doc.submit()
    
#     return po_doc.name