import frappe


@frappe.whitelist()
def get_item_history(item_code):
    if not item_code:
        frappe.throw("No item code provided")

    if not isinstance(item_code, str):
        frappe.throw("Item code must be a string")

    query = """
        SELECT
            poi.item_code as item,
            po.supplier_name as supplier,
            po.name as purchase_order,
            po.transaction_date as purchase_date,
            poi.qty,
            poi.rate
        FROM
            `tabPurchase Order Item` poi
        JOIN
            `tabPurchase Order` po ON poi.parent = po.name
        WHERE
            poi.item_code = %(item_code)s
            AND po.docstatus = 1
        ORDER BY
            po.transaction_date DESC
        LIMIT 10
    """

    data = frappe.db.sql(query, {'item_code': item_code}, as_dict=True)

    return data
