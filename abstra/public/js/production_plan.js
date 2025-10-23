
frappe.ui.form.on('Production Plan', {
    // custom_scrap_percentage: async function (frm) {
    //     await calculatescrapwt(frm);
    //     await calculatetotalweight(frm);
    // },
    // custom_item_sheet_name: async function (frm) {
    //     await getweightfromitem(frm);
    //     await calculatescrapwt(frm);
    //     await calculatetotalweight(frm);

    // },
    // custom_get_nesting_items_: async function (frm) {
    //     await getsubassemblyitems(frm, [], []);
    // },
    // custom_add_nesting_details: async function (frm) {
    //     await addnestingdetails(frm);
    // },
    // custom_qty: async function (frm) {
    //     await calculatescrapwt(frm);
    //     await calculatetotalweight(frm);

    // },
    // custom_sheet_weight: async function (frm) {
    //     await calculatescrapwt(frm);
    //     await calculatetotalweight(frm);

    // },
    // custom_get_nesting_raw_material_for_purchase: async function (frm) {
    //     await addnestingrawmaterial(frm);

    // },
    // refresh: async function (frm) {
    //     await createjobcard(frm);
    // },


    get_items_for_mr: async function (frm) {
        frm.dirty();
        frappe.call({
            method: "remove_add_sfa_raw_material",
            freeze: true,
            doc: frm.doc,
        }).then((r) => {
            frm.refresh_field("mr_items");
            frm.refresh_field("sub_assembly_items");
        });

    }
    // custom_refresh_uploaded_nesting: async function (frm) {
    //     await update_sheet_weights_and_calculate(frm);
    //     await group_nesting_data(frm);
    //     await updatependinginnestingitems(frm);
    // }

})
