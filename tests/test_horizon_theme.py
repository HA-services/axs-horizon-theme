import base64
import json
from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.release import version_info
from odoo.tests import HttpCase, tagged

from ..models import theme_options

MAJOR = version_info[0]
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')


@tagged('post_install', '-at_install', 'axs_horizon_theme')
class TestHorizonTheme(HttpCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.company.write({'axh_theme_prefs': False, 'axh_theme_access': 'all', 'axh_theme_user_ids': [(5, 0, 0)],
                           'axh_brand_name': False, 'axh_login_style': 'card', 'axh_login_image': False,
                           'axh_drawer_image': False, 'axh_home_hidden_metrics': False, 'axh_home_hero': True,
                           'axh_home_metrics': True, 'axh_home_activities': True, 'axh_home_shortcuts': True})
        cls.admin = cls.env.ref('base.user_admin')
        cls.admin.axh_theme_prefs = False
        groups = 'group_ids' if MAJOR >= 19 else 'groups_id'
        cls.user = cls.env['res.users'].create({
            'name': 'Theme Tester', 'login': 'axh_theme_tester', 'password': 'axh_theme_tester_pw',
            'email': 'tester@example.com', groups: [(6, 0, [cls.env.ref('base.group_user').id,
                                                             cls.env.ref('base.group_partner_manager').id])]})
        cls.other = cls.env['res.users'].create({
            'name': 'Other Tester', 'login': 'axh_theme_other', 'password': 'axh_theme_other_pw',
            groups: [(6, 0, [cls.env.ref('base.group_user').id])]})

    def as_user(self, user=None):
        return self.env['res.users'].with_user(user or self.user)

    # ------------------------------------------------------------------ options

    def test_sanitize(self):
        clean = theme_options.sanitize({
            'layout': 'sidebar', 'palette': 'nope', 'primary_color': '#12AB34', 'navbar_color': 'red',
            'sidebar_color': '#ABCDEF', 'dark': 1, 'zoom': 110, 'favorites': [3, '4', 'x'], 'unknown': 'value',
            'loader': 'dots', 'shape': 'oval', 'dialog_size': 'wide', 'chatter_density': 'tiny'})
        self.assertEqual(clean, {'layout': 'sidebar', 'primary_color': '#12ab34', 'sidebar_color': '#abcdef',
                                 'dark': True, 'zoom': '110', 'favorites': [3, 4], 'loader': 'dots',
                                 'dialog_size': 'wide'})
        self.assertEqual(len(theme_options.PRESETS), 10)
        self.assertEqual(len(theme_options.DRAWERS), 12)
        self.assertEqual(len(theme_options.FONTS), 15)
        self.assertNotIn('favorites', theme_options.EXPORTABLE)
        for key in ('dialog_size', 'chatter', 'chatter_density', 'dark'):
            self.assertIn(key, theme_options.PERSONAL)

    def test_head_values(self):
        prefs = dict(theme_options.DEFAULTS, layout='sidebar', palette='custom', primary_color='#ffcc00',
                     navbar_color='#101010', sidebar_color='#f8fafc', drawer='pearl', dark=True, font='figtree',
                     zoom='120', dialog_size='full', chatter='bottom', chatter_density='compact',
                     profile_position='sidebar', separator_style='bold')
        head = theme_options.head_values(prefs, sidebar_image_url='/img.png',
                                         logo_url='/web/binary/company_logo?company=1')
        classes = head['classes'].split()
        for cls in ('o_axh_theme', 'o_axh_layout_sidebar', 'o_axh_dark', 'o_axh_pinned', 'o_axh_navbar_dark',
                    'o_axh_sidebar_light', 'o_axh_drawer_light', 'o_axh_font_figtree', 'o_axh_dialog_full',
                    'o_axh_chatter_bottom', 'o_axh_chatter_compact', 'o_axh_profile_sidebar', 'o_axh_sep_bold',
                    'o_axh_show_logo'):
            self.assertIn(cls, classes)
        self.assertIn('--axh-sidebar: #f8fafc', head['style'])
        self.assertIn('--axh-on-sidebar: #1f2328', head['style'])
        self.assertIn("--axh-logo: url('/web/binary/company_logo?company=1')", head['style'])
        default = theme_options.head_values(dict(theme_options.DEFAULTS))
        self.assertIn('--axh-sidebar: #111c33', default['style'])
        self.assertIn('o_axh_dialog_standard', default['classes'].split())
        self.assertNotIn('o_axh_sidebar_light', default['classes'].split())

    # ------------------------------------------------------------------ company and personal theme

    def test_company_and_user_theme(self):
        Users = self.as_user()
        info = Users.axh_theme_info()
        self.assertEqual(info['prefs']['layout'], 'sidebar')
        self.assertTrue(info['can_customise'])
        self.assertFalse(info['is_admin'])
        self.assertEqual(info['home_action_id'], self.env.ref('axs_horizon_theme.action_axh_home').id)
        self.assertEqual(len(info['palettes']['horizon']), 4)
        with self.assertRaises(AccessError):
            Users.axh_theme_save({'palette': 'harbour'}, 'company')
        self.env['res.users'].with_user(self.admin).axh_theme_save({'palette': 'harbour', 'layout': 'classic'},
                                                                    'company')
        self.assertEqual(json.loads(self.company.axh_theme_prefs)['palette'], 'harbour')
        info = Users.axh_theme_save({'palette': 'rose', 'dark': True, 'bogus': 1})
        self.assertEqual(info['prefs']['palette'], 'rose')
        self.assertEqual(info['prefs']['layout'], 'classic', 'not chosen by the user: company value')
        self.assertEqual(sorted(info['own_keys']), ['dark', 'palette'])
        # nobody may customise: only the personal options stay
        self.company.axh_theme_access = 'none'
        with self.assertRaises(UserError):
            Users.axh_theme_save({'palette': 'mint'})
        info = Users.axh_theme_save({'palette': 'mint', 'dialog_size': 'wide', 'chatter': 'bottom',
                                     'chatter_density': 'compact'})
        self.assertEqual(info['prefs']['palette'], 'harbour')
        self.assertEqual((info['prefs']['dialog_size'], info['prefs']['chatter'], info['prefs']['chatter_density']),
                         ('wide', 'bottom', 'compact'), 'dialog and chatter options are personal')
        # selected users
        self.company.write({'axh_theme_access': 'selected', 'axh_theme_user_ids': [(6, 0, [self.other.id])]})
        self.assertFalse(Users.axh_theme_info()['can_customise'])
        self.assertTrue(self.as_user(self.other).axh_theme_info()['can_customise'])
        # reset keeps the favourites
        self.company.axh_theme_access = 'all'
        Users.axh_theme_toggle_favorite(5)
        info = Users.axh_theme_reset()
        self.assertEqual(info['prefs']['favorites'], [5])
        self.assertEqual(info['prefs']['palette'], 'harbour')
        self.assertFalse(info['prefs']['dark'])

    def test_favorites_languages_categories(self):
        Users = self.as_user()
        self.assertEqual(Users.axh_theme_toggle_favorite(7), [7])
        self.assertEqual(Users.axh_theme_toggle_favorite(9), [7, 9])
        self.assertEqual(Users.axh_theme_toggle_favorite(7), [9])
        languages = Users.axh_theme_languages()
        self.assertIn('en_US', [lang['code'] for lang in languages])
        with self.assertRaises(UserError):
            Users.axh_theme_set_language('xx_XX')
        Users.axh_theme_set_language('en_US')
        categories = self.env['ir.ui.menu'].with_user(self.admin).axh_app_categories()
        settings = self.env.ref('base.menu_administration')
        self.assertIn(settings.id, categories)
        user_categories = self.env['ir.ui.menu'].with_user(self.user).axh_app_categories()
        self.assertNotIn(settings.id, user_categories, 'only the apps the user can open')
        self.assertTrue(all(isinstance(name, str) and name for name in categories.values()))

    # ------------------------------------------------------------------ home workspace

    def test_home_data(self):
        Activity = self.env['mail.activity']
        partner = self.env['res.partner'].create({'name': 'Horizon Home Partner'})
        model_id = self.env['ir.model']._get_id('res.partner')
        todo = self.env.ref('mail.mail_activity_data_todo')
        today = fields.Date.context_today(self.user)
        values = {'res_model_id': model_id, 'res_id': partner.id, 'activity_type_id': todo.id,
                  'user_id': self.user.id}
        late = Activity.create(dict(values, summary='Call back', date_deadline=today - timedelta(days=2)))
        Activity.create(dict(values, summary='Send the offer', date_deadline=today))
        Activity.create(dict(values, summary='Plan the visit', date_deadline=today + timedelta(days=3)))
        Activity.create(dict(values, summary='Not mine', user_id=self.other.id, date_deadline=today))
        data = self.as_user().axh_home_data()
        self.assertEqual(data['user_name'], 'Theme Tester')
        self.assertEqual(data['company_name'], self.company.name)
        self.assertEqual(data['total'], 3)
        self.assertEqual([a['summary'] for a in data['activities']], ['Call back', 'Send the offer', 'Plan the visit'])
        self.assertEqual([a['state'] for a in data['activities']], ['overdue', 'today', 'planned'])
        self.assertEqual(data['activities'][0]['res_name'], 'Horizon Home Partner')
        counts = {m['key']: m['count'] for m in data['metrics']}
        self.assertEqual((counts['activities_overdue'], counts['activities_today'], counts['activities_week']),
                         (1, 1, 1))
        # role-aware: a plain user sees no key figure of an app he cannot read
        for metric in data['metrics']:
            Model = self.env[metric['model']].with_user(self.user)
            self.assertTrue(Model.check_access_rights('read', raise_exception=False) if MAJOR < 18
                            else Model.has_access('read'))
        self.assertFalse(data['is_admin'])
        self.assertEqual(data['hidden_metrics'], [])
        # mark as done: only his own activities
        self.as_user().axh_home_done(late.id)
        # Odoo 19 and later keep done activities, archived
        self.assertFalse(late.exists() and late.active)
        self.assertEqual(self.as_user().axh_home_data()['total'], 2)
        other_activity = Activity.search([('summary', '=', 'Not mine')])
        with self.assertRaises(UserError):
            self.as_user().axh_home_done(other_activity.id)
        # sections switched off
        self.company.write({'axh_home_metrics': False, 'axh_home_activities': False})
        data = self.as_user().axh_home_data()
        self.assertEqual((data['metrics'], data['activities'], data['total']), ([], [], 0))

    def test_home_metrics_admin(self):
        Admin = self.env['res.users'].with_user(self.admin)
        with self.assertRaises(AccessError):
            self.as_user().axh_home_set_metric('activities_week', False)
        with self.assertRaises(UserError):
            Admin.axh_home_set_metric('nope', False)
        Admin.axh_home_set_metric('activities_week', False)
        self.assertNotIn('activities_week', [m['key'] for m in self.as_user().axh_home_metrics()])
        data = Admin.axh_home_data()
        self.assertEqual([m['key'] for m in data['hidden_metrics']], ['activities_week'])
        Admin.axh_home_set_metric('activities_week', True)
        self.assertIn('activities_week', [m['key'] for m in self.as_user().axh_home_metrics()])
        keys = [m['key'] for m in Admin.axh_home_metrics()]
        if 'sale.order' in self.env:
            self.assertIn('quotations', keys)
        if 'account.move' in self.env:
            self.assertIn('invoices_overdue', keys)

    def test_home_shortcuts(self):
        Shortcut = self.env['axh.home.shortcut']
        contacts = self.env.ref('contacts.menu_contacts', raise_if_not_found=False)
        settings_menu = self.env.ref('base.menu_administration')
        Shortcut.search([]).unlink()
        everyone = Shortcut.create({'name': 'Settings for all', 'menu_id': settings_menu.id})
        admins = Shortcut.create({'name': 'Admins only', 'menu_id': settings_menu.id,
                                  'group_ids': [(6, 0, self.env.ref('base.group_system').ids)]})
        other_company = self.env['res.company'].create({'name': 'Horizon Other Co'})
        elsewhere = Shortcut.create({'name': 'Elsewhere', 'menu_id': settings_menu.id, 'company_id': other_company.id})
        names = [s['name'] for s in self.env['res.users'].with_user(self.admin).axh_home_data()['shortcuts']]
        self.assertEqual(names, ['Settings for all', 'Admins only'], 'groups and company respected')
        names = [s['name'] for s in self.as_user().axh_home_data()['shortcuts']]
        self.assertEqual(names, [], 'the Settings menu is not visible to a plain user')
        if contacts:
            Shortcut.create({'name': 'Contacts', 'menu_id': contacts.id})
            names = [s['name'] for s in self.as_user().axh_home_data()['shortcuts']]
            self.assertEqual(names, ['Contacts'])
        with self.assertRaises(AccessError):
            Shortcut.with_user(self.user).create({'name': 'Mine', 'menu_id': settings_menu.id})
        # defaults are created for the installed apps only, once
        Shortcut.with_context(active_test=False).search([]).unlink()
        Shortcut._axh_create_defaults()
        defaults = Shortcut.search([])
        self.assertTrue(defaults)
        self.assertTrue(all(s.menu_id for s in defaults))
        Shortcut._axh_create_defaults()
        self.assertEqual(Shortcut.search_count([]), len(defaults))
        self.assertTrue(everyone | admins | elsewhere)

    # ------------------------------------------------------------------ import and export

    def test_export_import(self):
        Admin = self.env['res.users'].with_user(self.admin)
        Admin.axh_theme_save({'palette': 'violet', 'font': 'manrope', 'dialog_size': 'wide', 'favorites': [1, 2]},
                             'company')
        self.company.write({'axh_brand_name': 'Acme ERP', 'axh_login_style': 'glass', 'axh_home_tagline': 'Hello team',
                            'axh_home_shortcuts': False, 'axh_home_hidden_metrics': 'rfqs'})
        data = self.company._axh_export()
        self.assertEqual(data['format'], 'axsync-horizon-theme')
        self.assertEqual(data['theme']['palette'], 'violet')
        self.assertNotIn('favorites', data['theme'])
        self.assertEqual(data['settings']['axh_login_style'], 'glass')
        # the file of the export route
        self.authenticate('admin', 'admin')
        response = self.url_open('/axs_horizon_theme/export/%s' % self.company.id)
        self.assertEqual(response.status_code, 200)
        self.assertIn('attachment', response.headers['Content-Disposition'])
        self.assertEqual(json.loads(response.content)['theme']['font'], 'manrope')
        self.authenticate('axh_theme_tester', 'axh_theme_tester_pw')
        self.assertEqual(self.url_open('/axs_horizon_theme/export/%s' % self.company.id).status_code, 404,
                         'administrators only')
        # import into another company, with invalid values ignored
        target = self.env['res.company'].create({'name': 'Horizon Import Co'})
        data['theme']['palette'] = 'not-a-preset'
        data['theme']['bogus'] = 1
        data['settings']['axh_login_color'] = 'red'
        data['settings']['axh_login_style'] = 'nope'
        target._axh_import(data)
        prefs = target._axh_company_prefs()
        self.assertEqual((prefs['font'], prefs['dialog_size'], prefs['palette']), ('manrope', 'wide', 'horizon'))
        self.assertEqual((target.axh_brand_name, target.axh_home_tagline, target.axh_home_shortcuts),
                         ('Acme ERP', 'Hello team', False))
        self.assertEqual(target.axh_login_style, 'card', 'invalid design ignored')
        self.assertEqual(target.axh_login_color, '#1b2a4a', 'invalid colour ignored')
        self.assertEqual(target.axh_home_hidden_metrics, 'rfqs')
        with self.assertRaises(ValidationError):
            target._axh_import({'format': 'something else'})
        # the settings buttons
        settings = self.env['res.config.settings'].create({})
        self.assertIn('/axs_horizon_theme/export/', settings.action_axh_export()['url'])
        self.assertEqual(settings.action_axh_import()['res_model'], 'axh.theme.import')
        Wizard = self.env['axh.theme.import']
        with self.assertRaises(UserError):
            Wizard.create({'file': base64.b64encode(b'not json').decode()}).action_import()
        result = Wizard.create({'file': base64.b64encode(json.dumps(data).encode()).decode()}).action_import()
        self.assertEqual(result['params']['type'], 'success')
        with self.assertRaises(AccessError):
            Wizard.with_user(self.user).create({'file': base64.b64encode(json.dumps(data).encode()).decode()})

    def test_app_icon_restore(self):
        app = self.env['ir.ui.menu'].search([('parent_id', '=', False), ('web_icon', '!=', False)], limit=1)
        def content(value):
            return value.content if hasattr(value, 'content') else base64.b64decode(value)
        original = content(app.web_icon_data)
        app.web_icon_data = base64.b64encode(PNG).decode()
        self.assertEqual(content(app.web_icon_data), PNG)
        app.action_axh_restore_icon()
        self.assertEqual(content(app.web_icon_data), original)

    def test_settings(self):
        settings = self.env['res.config.settings'].create({
            'axh_brand_name': 'Acme ERP', 'axh_login_style': 'split', 'axh_login_color': '#123456',
            'axh_theme_access': 'none', 'axh_home_tagline': 'Have a good day', 'axh_home_metrics': False})
        settings.execute()
        self.assertEqual(self.company.axh_brand_name, 'Acme ERP')
        self.assertEqual(self.company.axh_login_style, 'split')
        self.assertEqual(self.company.axh_theme_access, 'none')
        self.assertEqual(self.company.axh_home_tagline, 'Have a good day')
        self.assertFalse(self.company.axh_home_metrics)
        with self.assertRaises(ValidationError):
            self.company.axh_login_color = 'red; background: url(x)'
        self.assertEqual(settings.action_axh_open_customizer()['tag'], 'axh_theme_customizer')
        self.assertEqual(settings.action_axh_shortcuts()['res_model'], 'axh.home.shortcut')

    # ------------------------------------------------------------------ pages

    def test_webclient_page(self):
        self.env['res.users'].with_user(self.admin).axh_theme_save(
            {'layout': 'sidebar', 'palette': 'evergreen', 'font': 'poppins', 'dialog_size': 'wide'}, 'company')
        self.authenticate('axh_theme_tester', 'axh_theme_tester_pw')
        page = self.url_open('/web').text
        self.assertIn('o_axh_theme o_axh_layout_sidebar', page)
        self.assertIn('o_axh_font_poppins', page)
        self.assertIn('o_axh_dialog_wide', page)
        self.assertIn('content="#14301f"', page, 'top bar colour of the preset as the theme colour')
        self.assertNotIn('assets_web_dark', page)
        self.env['res.users'].with_user(self.user).axh_theme_save({'dark': True})
        page = self.url_open('/web').text
        self.assertIn('o_axh_dark', page)
        if MAJOR >= 17:
            self.assertIn('assets_web_dark', page, 'the dark style sheets of Odoo are loaded')
        # the Home app is the first app of the menu
        menus = self.env['ir.ui.menu'].with_user(self.user).load_menus(False)
        first = self.env['ir.ui.menu'].browse(menus['root']['children'][0])
        self.assertEqual(first, self.env.ref('axs_horizon_theme.menu_axh_home'))

    def test_reset_password_page(self):
        if 'auth_signup' not in self.env.registry._init_modules:
            self.skipTest('auth_signup is not installed')
        params = self.env['ir.config_parameter'].sudo()
        (params.set_param if hasattr(params, 'set_param') else params.set_str)('auth_signup.reset_password', 'True')
        self.company.write({'axh_login_style': 'glass', 'axh_brand_name': 'Acme ERP'})
        page = self.url_open('/web/reset_password').text
        self.assertIn('o_axh_login o_axh_login_glass', page)
        self.assertIn('Acme ERP', page)

    def test_login_page(self):
        self.company.write({'axh_login_style': 'split', 'axh_login_color': '#204060', 'axh_brand_name': 'Acme ERP',
                            'axh_login_tagline': 'Work, simplified', 'axh_login_image': base64.b64encode(PNG).decode()})
        page = self.url_open('/web/login').text
        self.assertIn('o_axh_login o_axh_login_split', page)
        self.assertIn('--axh-login-bg: #204060;', page)
        self.assertIn('/axs_horizon_theme/login_image/%s' % self.company.id, page)
        self.assertIn('Work, simplified', page)
        self.assertIn('Powered by <span>Acme ERP</span>', page)
        image = self.url_open('/axs_horizon_theme/login_image/%s' % self.company.id)
        self.assertEqual(image.status_code, 200)
        self.assertEqual(image.headers['Content-Type'], 'image/png')
        for style in ('glass', 'side', 'gradient'):
            self.company.axh_login_style = style
            self.assertIn('o_axh_login o_axh_login_%s' % style, self.url_open('/web/login').text)
        self.assertIn('o_axh_login_aside', page)
        self.company.write({'axh_login_style': 'default', 'axh_brand_name': False, 'axh_login_image': False})
        page = self.url_open('/web/login').text
        self.assertNotIn('o_axh_login', page)
        self.assertIn('Powered by <span>Odoo</span>', page)
        self.assertEqual(self.url_open('/axs_horizon_theme/login_image/%s' % self.company.id).status_code, 404)
