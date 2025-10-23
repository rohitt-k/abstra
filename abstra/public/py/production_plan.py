from erpnext.manufacturing.doctype.production_plan.production_plan import ProductionPlan
import frappe
from frappe.utils.data import flt

class ProductionPlanOverride(ProductionPlan):
	def add_so_in_table(self, open_so):
		self.set("sales_orders", [])
		for data in open_so:
			self.append(
				"sales_orders",
				{
					"sales_order": data.name,
					"sales_order_date": data.transaction_date,
					"customer": data.customer,
					"grand_total": data.base_grand_total,
					"custom_project_master": frappe.db.get_value(
                        "Sales Order", data.name, "custom_project_master"
                    ) or "",
					"custom_project_master_quantity": frappe.db.get_value(
                        "Sales Order", data.name, "custom_project_qty"
                    ) or 0,
				},
			)

	@frappe.whitelist()
	def remove_add_sfa_raw_material(self):
		mr_items = self.get("mr_items") or []
		po_items = self.get("po_items") or []

		sub_assembly_items = []
		remaining_mr_items = []

		for po_item in po_items:
			bom_doc = get_bom_details(po_item.bom_no)
			if not bom_doc:
				continue

			for rmrow in mr_items:
				matched_items = [
					x for x in bom_doc.items
					if x.item_code == rmrow.item_code and is_valid_sfa_item(x.custom_msf)
				]

				if matched_items:
					sub_assembly_items.append({
						"production_item": rmrow.item_code,
						"item_name": rmrow.item_name,
						"qty": flt(rmrow.required_bom_qty),
						"type_of_manufacturing": "In House",
						"parent_item_code": matched_items[0].fg_item,
						"schedule_date": self.posting_date
					})
				else:
					clean_row = rmrow.as_dict()
					for key in ("name", "idx", "parent", "parentfield", "parenttype"):
						clean_row.pop(key, None)
					remaining_mr_items.append(clean_row)
		self.set("mr_items", [])  
		for idx, rm in enumerate(remaining_mr_items, start=1):
			self.append("mr_items", rm)

		self.set("sub_assembly_items", sub_assembly_items)

		frappe.msgprint("Sub Assembly Items and MR Items updated successfully.")



def get_bom_details(bom_item_code):
    bom_creator_name = frappe.db.get_value("BOM", bom_item_code, "bom_creator")
    if not bom_creator_name:
        return None

    try:
        return frappe.get_doc("BOM Creator", bom_creator_name)
    except frappe.DoesNotExistError:
        return None

def is_valid_sfa_item(operation_list):

    if not operation_list:
        return False

    cache = frappe.cache()
    valid_ops = cache.get_value("valid_sfa_operations")

    if not valid_ops:
        valid_ops = frappe.get_all(
            "Operation",
            filters={"custom_is_valid_for_sfa_item": 1},
            pluck="name"
        )
        valid_ops = set(valid_ops)
        cache.set_value("valid_sfa_operations", list(valid_ops))

    ops = [op.strip() for op in operation_list.split(",") if op.strip()]
    if not ops:
        return False

    return any(op in valid_ops for op in ops)