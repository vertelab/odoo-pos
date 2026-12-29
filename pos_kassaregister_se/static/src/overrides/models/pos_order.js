import { PosOrder } from "@point_of_sale/app/models/pos_order";
import { patch } from "@web/core/utils/patch";

/*
 * The Point of Sale screen receipt is Odoo's standard receipt. It carries no
 * model designation, which a Swedish cash register receipt must have
 * (4 kap. 6 § SKVFS 2021:17). The designation lives on the registration unit
 * attached to the POS configuration.
 *
 * The unit is loaded into the client with pos.config.registration_unit_id
 * (pos.registration.unit._load_pos_data_fields).
 */
patch(PosOrder.prototype, {
    export_for_printing(baseUrl, headerData) {
        const result = super.export_for_printing(...arguments);

        const unit = this.config.registration_unit_id;
        result.modelDesignation = unit
            ? unit.model_designation || ""
            : "";
        return result;
    },
});
