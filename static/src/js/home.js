/** @odoo-module **/
/*
 * Home workspace: welcome section, shortcuts, key figures and the user's activities.
 *
 * The component only renders an empty container; its content is built with plain DOM elements, like the rest of the
 * theme, so that it behaves the same with every OWL version of Odoo 16 to 20. Texts from the database are set as text.
 */
import * as owl from "@odoo/owl";
import { registry } from "@web/core/registry";
import { session } from "@web/session";
import { _t } from "@web/core/l10n/translation";
import { h, icon } from "./theme_core";

let counter = 0;

function locale() {
    return (session.user_context?.lang || document.documentElement.lang || "en_US").replace("_", "-");
}

function formatDate(value) {
    try {
        return new Date(`${value}T00:00:00`).toLocaleDateString(locale(), { day: "numeric", month: "short" });
    } catch {
        return value;
    }
}

export class AxhHome extends owl.Component {
    static template = "axs_horizon_theme.Home";

    setup() {
        this.uid = `axh-home-${++counter}`;
        this.orm = this.env.services.orm;
        this.action = this.env.services.action;
        this.theme = this.env.services.axh_theme;
        this.notification = this.env.services.notification;
        owl.onMounted(() => {
            this.el = document.querySelector(`[data-axh-home="${this.uid}"]`);
            this.load();
        });
    }

    async load() {
        if (!this.el) {
            return;
        }
        this.el.replaceChildren(h("div", { class: "o_axh_home_loading" },
            h("span", { class: "spinner-border spinner-border-sm", role: "status" }), " ", _t("Loading your workspace...")));
        try {
            this.data = await this.orm.call("res.users", "axh_home_data", []);
        } catch (error) {
            this.el.replaceChildren(h("div", { class: "o_axh_home_empty" }, _t("The Home page could not be loaded.")));
            throw error;
        }
        if (this.el.isConnected) {
            this.render_();
        }
    }

    render_() {
        const data = this.data;
        const parts = [];
        if (data.show_hero) {
            parts.push(this.hero());
        }
        if (data.show_shortcuts && (data.shortcuts.length || data.is_admin)) {
            parts.push(this.shortcuts());
        }
        const columns = [];
        if (data.show_metrics) {
            columns.push(this.metrics());
        }
        if (data.show_activities) {
            columns.push(this.activities());
        }
        if (columns.length) {
            parts.push(h("div", { class: `o_axh_home_columns ${columns.length === 1 ? "o_axh_home_single" : ""}` }, ...columns));
        }
        if (!parts.length) {
            parts.push(h("div", { class: "o_axh_home_empty" }, _t("Every section of the Home page is switched off.")));
        }
        this.el.replaceChildren(h("div", { class: "o_axh_home_inner" }, ...parts));
    }

    hero() {
        const data = this.data;
        const now = new Date();
        const greeting = this.theme ? this.theme.greeting() : data.user_name;
        const overdue = data.metrics.find((m) => m.key === "activities_overdue");
        const today = data.metrics.find((m) => m.key === "activities_today");
        const chips = [];
        if (today) {
            chips.push(this.chip(today, _t("due today")));
        }
        if (overdue && overdue.count) {
            chips.push(this.chip(overdue, _t("overdue")));
        }
        return h("section", {
            class: `o_axh_home_hero ${data.image_url ? "o_axh_home_hero_image" : ""}`,
            style: data.image_url ? { backgroundImage: `url('${data.image_url}')` } : null,
        },
        h("div", { class: "o_axh_home_hero_text" },
            h("div", { class: "o_axh_home_date", text: now.toLocaleDateString(locale(), { weekday: "long", day: "numeric", month: "long" }) }),
            h("h1", { class: "o_axh_home_greeting", text: greeting }),
            data.tagline ? h("p", { class: "o_axh_home_tagline", text: data.tagline }) : null,
            h("div", { class: "o_axh_home_company" }, icon("fa-building-o"), " ", h("span", { text: data.company_name }))),
        chips.length ? h("div", { class: "o_axh_home_chips" }, ...chips) : null);
    }

    chip(metric, label) {
        return h("button", {
            type: "button", class: "o_axh_home_chip", onClick: () => this.openMetric(metric),
        }, h("strong", { text: String(metric.count) }), " ", h("span", { text: label }));
    }

    shortcuts() {
        const data = this.data;
        const tiles = data.shortcuts.map((shortcut) => h("button", {
            type: "button", class: `o_axh_home_shortcut o_axh_color_${shortcut.color}`, "data-menu": shortcut.menu_id,
            onClick: () => this.openMenu(shortcut.menu_id),
        }, h("span", { class: "o_axh_home_shortcut_icon" }, icon(shortcut.icon)), h("span", { text: shortcut.name })));
        return h("section", { class: "o_axh_home_section o_axh_home_shortcuts" },
            h("div", { class: "o_axh_home_section_head" },
                h("h2", { text: _t("Shortcuts") }),
                data.is_admin ? h("button", {
                    type: "button", class: "btn btn-link btn-sm o_axh_home_manage",
                    onClick: () => this.action.doAction({
                        type: "ir.actions.act_window", name: _t("Home Shortcuts"), res_model: "axh.home.shortcut",
                        views: [[false, "list"], [false, "form"]], target: "current",
                    }),
                }, icon("fa-pencil"), " ", _t("Manage")) : null),
            tiles.length ? h("div", { class: "o_axh_home_shortcut_grid" }, ...tiles)
                : h("p", { class: "o_axh_home_muted", text: _t("No shortcut yet. Click Manage to add the menus your team uses most.") }));
    }

    metrics() {
        const data = this.data;
        const cards = data.metrics.map((metric) => h("div", { class: `o_axh_home_metric o_axh_color_${metric.color}`, "data-key": metric.key },
            h("button", { type: "button", class: "o_axh_home_metric_main", onClick: () => this.openMetric(metric) },
                h("span", { class: "o_axh_home_metric_icon" }, icon(metric.icon)),
                h("span", { class: "o_axh_home_metric_count", text: String(metric.count) }),
                h("span", { class: "o_axh_home_metric_label", text: metric.label })),
            data.is_admin ? h("button", {
                type: "button", class: "o_axh_home_metric_hide", title: _t("Hide for everyone"), "aria-label": _t("Hide for everyone"),
                onClick: () => this.setMetric(metric.key, false),
            }, icon("fa-eye-slash")) : null));
        const hidden = data.hidden_metrics.length ? h("div", { class: "o_axh_home_hidden" },
            h("span", { class: "o_axh_home_muted", text: _t("Hidden:") }),
            ...data.hidden_metrics.map((metric) => h("button", {
                type: "button", class: "btn btn-sm btn-outline-secondary o_axh_home_unhide", "data-key": metric.key,
                onClick: () => this.setMetric(metric.key, true),
            }, icon("fa-eye"), " ", metric.label))) : null;
        return h("section", { class: "o_axh_home_section o_axh_home_metrics" },
            h("div", { class: "o_axh_home_section_head" }, h("h2", { text: _t("Key figures") }),
                h("button", { type: "button", class: "btn btn-link btn-sm o_axh_home_refresh", title: _t("Refresh"),
                    onClick: () => this.load() }, icon("fa-refresh"))),
            cards.length ? h("div", { class: "o_axh_home_metric_grid" }, ...cards)
                : h("p", { class: "o_axh_home_muted", text: _t("No key figure for your apps and access rights.") }),
            hidden);
    }

    activities() {
        const data = this.data;
        const labels = { overdue: _t("Overdue"), today: _t("Today"), planned: _t("Planned") };
        const rows = data.activities.map((activity) => h("div", { class: `o_axh_home_activity o_axh_state_${activity.state}`, "data-id": activity.id },
            h("span", { class: "o_axh_home_activity_icon" }, icon(activity.icon)),
            h("button", { type: "button", class: "o_axh_home_activity_main", onClick: () => this.openRecord(activity) },
                h("strong", { text: activity.summary }),
                h("span", { class: "o_axh_home_muted", text: activity.res_name })),
            h("span", { class: `o_axh_home_badge o_axh_badge_${activity.state}`, title: labels[activity.state] },
                activity.state === "today" ? labels.today : formatDate(activity.deadline)),
            h("button", {
                type: "button", class: "btn btn-sm btn-outline-success o_axh_home_done", title: _t("Mark as done"),
                "aria-label": _t("Mark as done"), onClick: () => this.done(activity),
            }, icon("fa-check"))));
        return h("section", { class: "o_axh_home_section o_axh_home_activities" },
            h("div", { class: "o_axh_home_section_head" },
                h("h2", {}, _t("My activities"), " ", h("span", { class: "o_axh_home_count", text: String(data.total) })),
                data.total ? h("button", { type: "button", class: "btn btn-link btn-sm o_axh_home_all",
                    onClick: () => this.action.doAction({
                        type: "ir.actions.act_window", name: _t("My activities"), res_model: "mail.activity",
                        domain: [["user_id", "=", this.data.uid]],
                        views: [[false, "list"], [false, "form"]], target: "current",
                    }) }, _t("View all")) : null),
            rows.length ? h("div", { class: "o_axh_home_activity_list" }, ...rows)
                : h("div", { class: "o_axh_home_empty" }, icon("fa-coffee fa-2x"),
                    h("p", { text: _t("No activity planned. Enjoy your day.") })));
    }

    openMenu(menuId) {
        const menus = this.env.services.menu;
        const menu = menus.getMenu(menuId);
        if (menu) {
            menus.selectMenu(menu);
        }
    }

    openMetric(metric) {
        return this.action.doAction({
            type: "ir.actions.act_window", name: metric.label, res_model: metric.model, domain: metric.domain,
            views: [[false, "list"], [false, "form"]], target: "current",
        });
    }

    openRecord(activity) {
        return this.action.doAction({
            type: "ir.actions.act_window", res_model: activity.res_model, res_id: activity.res_id,
            views: [[false, "form"]], target: "current",
        });
    }

    async done(activity) {
        await this.orm.call("res.users", "axh_home_done", [activity.id]);
        this.notification.add(_t("Activity done"), { type: "success" });
        await this.load();
    }

    async setMetric(key, visible) {
        await this.orm.call("res.users", "axh_home_set_metric", [key, visible]);
        await this.load();
    }
}

registry.category("actions").add("axh_home", AxhHome);
