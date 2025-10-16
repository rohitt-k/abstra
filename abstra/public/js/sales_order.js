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
                frm.clear_table("items");

                items.forEach((item) => {
                    frm.add_child("items", item);
                });

                frm.refresh_field("items");

                frappe.show_alert({
                    message: __("FG Items populated from Project Master"),
                    indicator: "green",
                });
            },
        });
    },
    custom_project_qty: function (frm) {
        if (frm.doc.custom_project_master && frm.doc.items.length > 0) {
            frm.doc.items.forEach(element => {
                element.qty = frm.doc.custom_project_qty * element.custom_project_qty;
                element.amount = element.rate * element.qty;
            });
        }
        frm.refresh_field("items");

    }
});
