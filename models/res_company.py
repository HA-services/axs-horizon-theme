import json

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from . import theme_options

LOGIN_STYLES = [
    ('default', 'Odoo default'),
    ('card', 'Centred card'),
    ('split', 'Split with image'),
    ('background', 'Full background'),
    ('minimal', 'Minimal'),
    ('glass', 'Frosted glass'),
    ('side', 'Form left, image right'),
    ('gradient', 'Moving gradient'),
]

THEME_ACCESS = [
    ('all', 'Every user'),
    ('selected', 'Selected users'),
    ('none', 'Nobody (company theme only)'),
]

METRIC_KEYS = ['activities_overdue', 'activities_today', 'activities_week', 'quotations', 'to_invoice',
               'opportunities', 'invoices_overdue', 'bills_to_pay', 'rfqs', 'transfers', 'tasks']

# company settings carried by the theme export, besides the theme preferences
EXPORT_FIELDS = ['axh_theme_access', 'axh_brand_name', 'axh_login_style', 'axh_login_color', 'axh_login_tagline',
                 'axh_home_tagline', 'axh_home_hero', 'axh_home_metrics', 'axh_home_activities',
                 'axh_home_shortcuts', 'axh_home_hidden_metrics']


class ResCompany(models.Model):
    _inherit = 'res.company'

    axh_theme_prefs = fields.Text('Theme Preferences', help='Company theme, stored as JSON.')
    axh_theme_access = fields.Selection(
        THEME_ACCESS, 'Who Can Customise the Theme', default='all', required=True,
        help='Users who may change the look for themselves. Dark mode, zoom, favourite apps, the sidebar state, '
             'dialog and chatter options are always personal. Administrators can always customise.')
    axh_theme_user_ids = fields.Many2many(
        'res.users', 'axh_theme_access_users_rel', 'company_id', 'user_id', 'Users Who Can Customise',
        domain=[('share', '=', False)])
    axh_brand_name = fields.Char('Brand Name', help='Replaces "Odoo" in the browser tab title and on the login page.')
    axh_login_style = fields.Selection(LOGIN_STYLES, 'Login Page Design', default='card', required=True)
    axh_login_color = fields.Char('Login Background Colour', default='#1b2a4a')
    axh_login_image = fields.Image('Login Image', max_width=1920, max_height=1920)
    axh_login_tagline = fields.Char('Login Tagline', translate=True)
    axh_drawer_image = fields.Image('App Drawer Image', max_width=1920, max_height=1920)
    axh_sidebar_image = fields.Image('Sidebar Image', max_width=600, max_height=1600)
    axh_home_tagline = fields.Char('Home Tagline', translate=True, help='Shown under the greeting on the Home page.')
    axh_home_image = fields.Image('Home Image', max_width=2400, max_height=1200,
                                  help='Background of the welcome section of the Home page.')
    axh_home_hero = fields.Boolean('Welcome Section', default=True)
    axh_home_metrics = fields.Boolean('Key Figures', default=True)
    axh_home_activities = fields.Boolean('My Activities', default=True)
    axh_home_shortcuts = fields.Boolean('Shortcuts', default=True)
    axh_home_hidden_metrics = fields.Char('Hidden Key Figures', help='Technical: keys of the key figures not shown.')

    def _axh_company_prefs(self):
        self.ensure_one()
        try:
            stored = json.loads(self.axh_theme_prefs or '{}')
        except ValueError:
            stored = {}
        prefs = dict(theme_options.DEFAULTS)
        prefs.update(theme_options.sanitize(stored))
        return prefs

    def _axh_image_url(self, field):
        self.ensure_one()
        if not self[field]:
            return None
        if field == 'logo':
            return '/web/binary/company_logo?company=%s' % self.id
        unique = fields.Datetime.to_string(self.write_date).replace(' ', '').replace(':', '').replace('-', '')
        return '/web/image/res.company/%s/%s?unique=%s' % (self.id, field, unique)

    def _axh_export(self):
        """Theme and branding settings as a dictionary, without images or record ids."""
        self.ensure_one()
        prefs = self._axh_company_prefs()
        return {
            'format': 'axsync-horizon-theme',
            'version': 1,
            'theme': {key: prefs[key] for key in theme_options.EXPORTABLE},
            'settings': {name: self[name] for name in EXPORT_FIELDS},
        }

    def _axh_import(self, data):
        """Apply exported settings; unknown keys and invalid values are ignored."""
        self.ensure_one()
        if not isinstance(data, dict) or data.get('format') != 'axsync-horizon-theme':
            raise ValidationError(_('This file is not an AXSync Horizon Theme export.'))
        theme = theme_options.sanitize({k: v for k, v in (data.get('theme') or {}).items()
                                        if k in theme_options.EXPORTABLE})
        prefs = self._axh_company_prefs()
        prefs.update(theme)
        values = {'axh_theme_prefs': json.dumps(prefs)}
        settings = data.get('settings') or {}
        for name in EXPORT_FIELDS:
            if name not in settings:
                continue
            field = self._fields[name]
            value = settings[name]
            if field.type == 'boolean':
                values[name] = bool(value)
            elif field.type == 'selection':
                if value in dict(field._description_selection(self.env)):
                    values[name] = value
            elif value is False or isinstance(value, str):
                values[name] = (value or False) and value[:500]
        if values.get('axh_login_color') and not theme_options.HEX.match(values['axh_login_color']):
            del values['axh_login_color']
        if 'axh_home_hidden_metrics' in values and values['axh_home_hidden_metrics']:
            values['axh_home_hidden_metrics'] = ','.join(
                k for k in values['axh_home_hidden_metrics'].split(',') if k in METRIC_KEYS)
        self.write(values)
        return len(theme) + len(values) - 1

    @api.constrains('axh_login_color')
    def _check_axh_login_color(self):
        for company in self:
            if company.axh_login_color and not theme_options.HEX.match(company.axh_login_color):
                raise ValidationError(_('Enter the login background colour as #RRGGBB.'))

    def _axh_login_style_attr(self):
        """Inline style of the login page: validated colour and the image route."""
        self.ensure_one()
        color = self.axh_login_color if self.axh_login_color and theme_options.HEX.match(self.axh_login_color) \
            else '#1b2a4a'
        style = '--axh-login-bg: %s;' % color
        if self.axh_login_image:
            unique = fields.Datetime.to_string(self.write_date).replace(' ', '').replace(':', '').replace('-', '')
            style += " --axh-login-image: url('/axs_horizon_theme/login_image/%s?unique=%s');" % (self.id, unique)
        return style
