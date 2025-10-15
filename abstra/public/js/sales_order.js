frappe.ui.form.on("Sales Order", {
    custom_project_master: function (frm) {
        if (!frm.doc.custom_project_master) return;

        frappe.call({
            method: "abstra.api.get_project_fg_items",
            args: {
                project_master: frm.doc.custom_project_master,
                project_qty: frm.doc.custom_project_qty || 1,
            },
            callback: function (r) {
                if (!r.message || !r.message.success) {
                    frappe.msgprint(__(r.message?.message || "Failed to fetch Project Items"));
                    return;
                }

                const items = r.message.items || [];
                frm.clear_table("custom_project_fg_item");

                items.forEach((item) => {
                    frm.add_child("custom_project_fg_item", item);
                });

                frm.refresh_field("custom_project_fg_item");

                frappe.show_alert({
                    message: __("FG Items populated from Project Master"),
                    indicator: "green",
                });
            },
        });
    },
    custom_project_qty: function (frm) {
        if (frm.doc.custom_project_master && frm.doc.custom_project_fg_item.length > 0) {
            frm.doc.custom_project_fg_item.forEach(element => {
                element.total_qty = frm.doc.custom_project_qty * element.planned_qty;
                element.total_rate = element.rate * element.total_qty;
            });
        }
        frm.refresh_field("custom_project_fg_item");

    }
});
