import json

from odoo import _, api, fields, models, release
from odoo.exceptions import AccessError, UserError
from odoo.http import request

from . import theme_options


def _can_read(model):
    if release.version_info[0] >= 18:
        return model.has_access('read')
    return model.check_access_rights('read', raise_exception=False)


class ResUsers(models.Model):
    _inherit = 'res.users'

    axh_theme_prefs = fields.Text('Personal Theme', help='Personal theme preferences, stored as JSON.')

    @property
    def SELF_READABLE_FIELDS(self):
        return super().SELF_READABLE_FIELDS + ['axh_theme_prefs']

    @property
    def SELF_WRITEABLE_FIELDS(self):
        return super().SELF_WRITEABLE_FIELDS + ['axh_theme_prefs']

    def _axh_user_prefs(self):
        self.ensure_one()
        try:
            return theme_options.sanitize(json.loads(self.sudo().axh_theme_prefs or '{}'))
        except ValueError:
            return {}

    def _axh_theme_company(self):
        """The company whose theme applies: the current company for the logged-in user, else the main one."""
        self.ensure_one()
        return (self.env.company if self.env.user == self else self.company_id).sudo()

    def _axh_can_customise(self):
        self.ensure_one()
        if self.has_group('base.group_system'):
            return True
        company = self._axh_theme_company()
        if company.axh_theme_access == 'all':
            return True
        if company.axh_theme_access == 'selected':
            return self in company.axh_theme_user_ids
        return False

    def axh_theme_effective(self):
        """Company theme, completed by the user's personal choices."""
        self.ensure_one()
        company = self._axh_theme_company()
        prefs = company._axh_company_prefs()
        own = self._axh_user_prefs()
        if not self._axh_can_customise():
            own = {key: value for key, value in own.items() if key in theme_options.PERSONAL}
        prefs.update(own)
        return prefs

    def _axh_theme_head(self):
        self.ensure_one()
        company = self.env.company.sudo()
        return theme_options.head_values(
            self.axh_theme_effective(),
            drawer_image_url=company._axh_image_url('axh_drawer_image'),
            sidebar_image_url=company._axh_image_url('axh_sidebar_image'),
            logo_url=company._axh_image_url('logo'))

    def _axh_is_dark(self):
        self.ensure_one()
        return bool(self.axh_theme_effective().get('dark'))

    @api.model
    def axh_theme_info(self):
        user = self.env.user
        company = self.env.company
        return {
            'prefs': user.axh_theme_effective(),
            'company_prefs': company.sudo()._axh_company_prefs(),
            'own_keys': sorted(user._axh_user_prefs()),
            'can_customise': user._axh_can_customise(),
            'is_admin': user.has_group('base.group_system'),
            'brand_name': company.axh_brand_name or '',
            'company_name': company.name,
            'palettes': {name: [label, primary, navbar, sidebar]
                         for name, (label, primary, navbar, sidebar) in theme_options.PRESETS.items()},
            'drawers': {name: [label, css] for name, (label, css) in theme_options.DRAWERS.items()},
            'fonts': {name: label for name, (label, family) in theme_options.FONTS.items()},
            'choices': theme_options.CHOICES,
            'personal': theme_options.PERSONAL,
            'has_drawer_image': bool(company.sudo().axh_drawer_image),
            'has_sidebar_image': bool(company.sudo().axh_sidebar_image),
            'logo_url': company.sudo()._axh_image_url('logo'),
            'avatar_url': '/web/image/res.users/%s/avatar_128' % user.id,
            'user_login': user.login,
            'home_action_id': self.env.ref('axs_horizon_theme.action_axh_home').id,
            'version': release.version_info[0],
            'drawer_image_url': company.sudo()._axh_image_url('axh_drawer_image'),
            'font_families': {name: family for name, (label, family) in theme_options.FONTS.items()},
            'user_name': user.name,
            # Odoo 17 and later load other style sheets in dark mode: the page is reloaded
            'reload_on_dark': release.version_info[0] >= 17,
            # Odoo 20 draws icons with Material Symbols instead of Font Awesome
            'icon_mode': 'oi' if release.version_info[0] >= 20 else 'fa',
        }

    @api.model
    def axh_theme_save(self, values, scope='user'):
        """Save theme values for the user, or for the company (administrators)."""
        values = theme_options.sanitize(values)
        user = self.env.user
        if scope == 'company':
            if not user.has_group('base.group_system'):
                raise AccessError(_('Only administrators can change the company theme.'))
            company = self.env.company.sudo()
            prefs = company._axh_company_prefs()
            prefs.update({k: v for k, v in values.items() if k != 'favorites'})
            company.axh_theme_prefs = json.dumps(prefs)
        else:
            personal_only = not user._axh_can_customise()
            if personal_only:
                values = {k: v for k, v in values.items() if k in theme_options.PERSONAL}
                if not values:
                    raise UserError(_('Your company does not allow personal themes.'))
            own = user._axh_user_prefs()
            own.update(values)
            user.sudo().axh_theme_prefs = json.dumps(own)
        return self.axh_theme_info()

    @api.model
    def axh_theme_reset(self):
        """Back to the company theme; personal choices such as favourites are kept."""
        user = self.env.user
        own = user._axh_user_prefs()
        kept = {key: own[key] for key in ('favorites', 'sidebar_pinned') if key in own}
        user.sudo().axh_theme_prefs = json.dumps(kept)
        return self.axh_theme_info()

    @api.model
    def axh_theme_toggle_favorite(self, menu_id):
        menu_id = int(menu_id)
        favorites = list(self.env.user.axh_theme_effective().get('favorites', []))
        if menu_id in favorites:
            favorites.remove(menu_id)
        else:
            favorites.append(menu_id)
        self.axh_theme_save({'favorites': favorites})
        return favorites

    @api.model
    def axh_theme_languages(self):
        return [{'code': code, 'name': name} for code, name in self.env['res.lang'].get_installed()]

    @api.model
    def axh_theme_set_language(self, code):
        if code not in dict(self.env['res.lang'].get_installed()):
            raise UserError(_('This language is not installed.'))
        self.env.user.sudo().lang = code
        # the page is reloaded next: its direction (right to left) and translations follow the session language
        if request and request.session.uid == self.env.uid:
            request.session.context = dict(request.session.context, lang=code)
        return True

