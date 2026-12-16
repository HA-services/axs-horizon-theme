from odoo import _, fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    axh_theme_access = fields.Selection(related='company_id.axh_theme_access', readonly=False)
    axh_theme_user_ids = fields.Many2many(related='company_id.axh_theme_user_ids', readonly=False)
    axh_home_tagline = fields.Char(related='company_id.axh_home_tagline', readonly=False)
    axh_home_image = fields.Image(related='company_id.axh_home_image', readonly=False)
    axh_home_hero = fields.Boolean(related='company_id.axh_home_hero', readonly=False)
    axh_home_metrics = fields.Boolean(related='company_id.axh_home_metrics', readonly=False)
    axh_home_activities = fields.Boolean(related='company_id.axh_home_activities', readonly=False)
    axh_home_shortcuts = fields.Boolean(related='company_id.axh_home_shortcuts', readonly=False)
    axh_brand_name = fields.Char(related='company_id.axh_brand_name', readonly=False)
    axh_login_style = fields.Selection(related='company_id.axh_login_style', readonly=False)
    axh_login_color = fields.Char(related='company_id.axh_login_color', readonly=False)
    axh_login_image = fields.Image(related='company_id.axh_login_image', readonly=False)
    axh_login_tagline = fields.Char(related='company_id.axh_login_tagline', readonly=False)
    axh_drawer_image = fields.Image(related='company_id.axh_drawer_image', readonly=False)
    axh_sidebar_image = fields.Image(related='company_id.axh_sidebar_image', readonly=False)
    axh_web_app_name = fields.Char('Installable App Name', config_parameter='web.web_app_name',
                                   help='Name of the app when Odoo is installed from the browser.')

    def action_axh_open_customizer(self):
        return {'type': 'ir.actions.client', 'tag': 'axh_theme_customizer', 'params': {'scope': 'company'}}

    def action_axh_export(self):
        self.ensure_one()
        return {'type': 'ir.actions.act_url', 'url': '/axs_horizon_theme/export/%s' % self.company_id.id,
                'target': 'self'}

    def action_axh_import(self):
        return {
            'type': 'ir.actions.act_window', 'name': _('Import Theme Settings'), 'res_model': 'axh.theme.import',
            'view_mode': 'form', 'target': 'new', 'context': {'default_company_id': self.company_id.id},
        }

    def action_axh_shortcuts(self):
        return {
            'type': 'ir.actions.act_window', 'name': _('Home Shortcuts'), 'res_model': 'axh.home.shortcut',
            'view_mode': 'list,form', 'target': 'current',
        }
