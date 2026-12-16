/** @odoo-module **/
import * as owl from "@odoo/owl";
import { registry } from "@web/core/registry";

export class AxhThemeSystray extends owl.Component {
    static template = "axs_horizon_theme.Systray";

    setup() {
        this.theme = this.env.services.axh_theme;
        this.greetingText = this.theme && this.theme.prefs.greeting ? this.theme.greeting() : "";
        this.dark = Boolean(this.theme && this.theme.prefs.dark);
    }
}

registry.category("systray").add("axh_theme", { Component: AxhThemeSystray }, { sequence: 1 });
