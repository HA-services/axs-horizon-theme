"""Home workspace: hero, role-aware metrics, activities and shortcuts."""
from datetime import timedelta

from odoo import _, api, fields, models, release
from odoo.exceptions import AccessError, UserError

SHORTCUT_ICONS = [
    ('fa-address-book', 'Contacts'), ('fa-shopping-cart', 'Cart'), ('fa-line-chart', 'Chart'),
    ('fa-file-text-o', 'Document'), ('fa-truck', 'Delivery'), ('fa-cubes', 'Stock'), ('fa-credit-card', 'Payment'),
    ('fa-users', 'Team'), ('fa-calendar', 'Calendar'), ('fa-comments', 'Chat'), ('fa-tasks', 'Tasks'),
    ('fa-briefcase', 'Briefcase'), ('fa-cog', 'Settings'), ('fa-star', 'Star'), ('fa-bolt', 'Bolt'),
    ('fa-envelope', 'Email'),
]

SHORTCUT_COLORS = [
    ('blue', 'Blue'), ('green', 'Green'), ('teal', 'Teal'), ('orange', 'Orange'), ('red', 'Red'),
    ('purple', 'Purple'), ('pink', 'Pink'), ('grey', 'Grey'),
]

# default shortcuts created at installation, for the apps that are installed: (menu xml id, icon, colour, groups)
DEFAULT_SHORTCUTS = [
    ('contacts.menu_contacts', 'fa-address-book', 'blue', ''),
    ('sale.sale_menu_root', 'fa-shopping-cart', 'green', 'sales_team.group_sale_salesman'),
    ('crm.crm_menu_root', 'fa-line-chart', 'purple', 'sales_team.group_sale_salesman'),
    ('account.menu_finance', 'fa-credit-card', 'teal', 'account.group_account_invoice'),
    ('purchase.menu_purchase_root', 'fa-briefcase', 'orange', 'purchase.group_purchase_user'),
    ('stock.menu_stock_root', 'fa-cubes', 'red', 'stock.group_stock_user'),
    ('project.menu_main_pm', 'fa-tasks', 'pink', 'project.group_project_user'),
    ('mail.menu_root_discuss', 'fa-comments', 'grey', ''),
    ('base.menu_administration', 'fa-cog', 'grey', 'base.group_system'),
]


def _can_read(model):
    if release.version_info[0] >= 18:
        return model.has_access('read')
    return model.check_access_rights('read', raise_exception=False)


class AxhHomeShortcut(models.Model):
    _name = 'axh.home.shortcut'
    _description = 'Home Shortcut'
    _order = 'sequence, id'

    name = fields.Char(required=True, translate=True)
    menu_id = fields.Many2one('ir.ui.menu', 'Menu', required=True, ondelete='cascade',
                              help='Menu opened by the shortcut. Users who cannot see the menu do not see the shortcut.')
    icon = fields.Selection(SHORTCUT_ICONS, default='fa-star', required=True)
    color = fields.Selection(SHORTCUT_COLORS, default='blue', required=True)
    group_ids = fields.Many2many('res.groups', 'axh_home_shortcut_group_rel', 'shortcut_id', 'group_id', 'Groups',
                                 help='Only members of these groups see the shortcut. Leave empty for every user.')
    company_id = fields.Many2one('res.company', 'Company',
                                 help='Only shown in this company. Leave empty for every company.')
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    @api.model
    def _axh_create_defaults(self):
        """At installation: shortcuts to the main apps that are installed."""
        if self.with_context(active_test=False).search_count([]):
            return
        values = []
        for sequence, (xmlid, icon, color, group) in enumerate(DEFAULT_SHORTCUTS):
            menu = self.env.ref(xmlid, raise_if_not_found=False)
            if not menu:
                continue
            groups = self.env.ref(group, raise_if_not_found=False) if group else False
            values.append({'name': menu.name, 'menu_id': menu.id, 'icon': icon, 'color': color,
                           'sequence': (sequence + 1) * 10, 'group_ids': [(6, 0, groups.ids)] if groups else []})
        self.create(values)

    def _axh_visible(self, user):
        """Shortcuts the user may use: in his groups and company, and pointing to a menu he can see."""
        visible_menus = self.env['ir.ui.menu'].with_user(user)._visible_menu_ids()
        # implied groups included: Odoo 19 and later keep them apart
        user_groups = set((user.all_group_ids if 'all_group_ids' in user._fields else user.groups_id).ids)
        company = self.env.company
        return self.filtered(lambda s: s.menu_id.id in visible_menus
                             and (not s.group_ids or user_groups & set(s.group_ids.ids))
                             and (not s.company_id or s.company_id == company))


class ResUsers(models.Model):
    _inherit = 'res.users'

    def _axh_metric_definitions(self):
        """Metrics of the home workspace, each kept only when its document is installed and readable."""
        today = fields.Date.context_today(self)
        uid = self.env.uid
        date = fields.Date.to_string
        return [
            ('activities_overdue', _('Overdue activities'), 'fa-exclamation-circle', 'red', 'mail.activity',
             [('user_id', '=', uid), ('date_deadline', '<', date(today))]),
            ('activities_today', _('Activities today'), 'fa-clock-o', 'orange', 'mail.activity',
             [('user_id', '=', uid), ('date_deadline', '=', date(today))]),
            ('activities_week', _('Planned this week'), 'fa-calendar', 'blue', 'mail.activity',
             [('user_id', '=', uid), ('date_deadline', '>', date(today)),
              ('date_deadline', '<=', date(today + timedelta(days=7)))]),
            ('quotations', _('My quotations'), 'fa-file-text-o', 'green', 'sale.order',
             [('user_id', '=', uid), ('state', 'in', ['draft', 'sent'])]),
            ('to_invoice', _('Orders to invoice'), 'fa-pencil-square-o', 'teal', 'sale.order',
             [('invoice_status', '=', 'to invoice')]),
            ('opportunities', _('My opportunities'), 'fa-line-chart', 'purple', 'crm.lead',
             [('user_id', '=', uid), ('type', '=', 'opportunity')]),
            ('invoices_overdue', _('Overdue invoices'), 'fa-credit-card', 'red', 'account.move',
             [('move_type', '=', 'out_invoice'), ('state', '=', 'posted'),
              ('payment_state', 'in', ['not_paid', 'partial']), ('invoice_date_due', '<', date(today))]),
            ('bills_to_pay', _('Bills to pay'), 'fa-money', 'orange', 'account.move',
             [('move_type', '=', 'in_invoice'), ('state', '=', 'posted'),
              ('payment_state', 'in', ['not_paid', 'partial'])]),
            ('rfqs', _('Requests for quotation'), 'fa-briefcase', 'orange', 'purchase.order',
             [('state', 'in', ['draft', 'sent'])]),
            ('transfers', _('Transfers ready'), 'fa-truck', 'blue', 'stock.picking',
             [('state', '=', 'assigned')]),
            ('tasks', _('My tasks'), 'fa-tasks', 'pink', 'project.task',
             [('user_ids', 'in', [uid]), ('stage_id.fold', '=', False)]),
        ]

    def _axh_metric_valid(self, model, domain):
        Model = self.env[model]
        return all(leaf[0].split('.')[0] in Model._fields for leaf in domain if isinstance(leaf, (list, tuple)))

    @api.model
    def axh_home_metrics(self):
        """Counts of the metrics the user may read, with the domain used to open them."""
        company = self.env.company.sudo()
        hidden = set(filter(None, (company.axh_home_hidden_metrics or '').split(',')))
        metrics = []
        for key, label, icon, color, model, domain in self._axh_metric_definitions():
            if key in hidden or model not in self.env or not self._axh_metric_valid(model, domain):
                continue
            Model = self.env[model]
            if not _can_read(Model):
                continue
            try:
                count = Model.search_count(domain)
            except AccessError:
                continue
            metrics.append({'key': key, 'label': label, 'icon': icon, 'color': color, 'model': model,
                            'domain': domain, 'count': count})
        return metrics

    @api.model
    def axh_home_set_metric(self, key, visible):
        """Show or hide a key figure for every user of the company (administrators)."""
        if not self.env.user.has_group('base.group_system'):
            raise AccessError(_('Only administrators can choose the key figures.'))
        keys = [definition[0] for definition in self._axh_metric_definitions()]
        if key not in keys:
            raise UserError(_('Unknown key figure.'))
        company = self.env.company.sudo()
        hidden = [k for k in (company.axh_home_hidden_metrics or '').split(',') if k in keys and k != key]
        if not visible:
            hidden.append(key)
        company.axh_home_hidden_metrics = ','.join(hidden)
        return hidden

    @api.model
    def axh_home_activities(self, limit=8):
        """Next activities of the user, overdue first."""
        Activity = self.env['mail.activity']
        limit = min(max(int(limit), 1), 30)
        domain = [('user_id', '=', self.env.uid)]
        activities = Activity.search(domain, order='date_deadline, id', limit=limit)
        today = fields.Date.context_today(self)
        result = []
        for activity in activities:
            deadline = activity.date_deadline
            result.append({
                'id': activity.id,
                'res_model': activity.res_model,
                'res_id': activity.res_id,
                'res_name': activity.res_name or '',
                'summary': activity.summary or activity.activity_type_id.name or '',
                'type': activity.activity_type_id.name or '',
                'icon': activity.activity_type_id.icon or 'fa-tasks',
                'deadline': fields.Date.to_string(deadline),
                'state': 'overdue' if deadline < today else 'today' if deadline == today else 'planned',
            })
        return {'activities': result, 'total': Activity.search_count(domain)}

    @api.model
    def axh_home_done(self, activity_id):
        """Mark one of the user's activities as done."""
        activity = self.env['mail.activity'].browse(int(activity_id)).exists()
        if not activity or activity.user_id != self.env.user:
            raise UserError(_('This activity is not yours or no longer exists.'))
        activity.action_feedback()
        return True

    @api.model
    def axh_home_data(self):
        """Everything the home workspace shows, in one call."""
        user = self.env.user
        company = self.env.company.sudo()
        shortcuts = self.env['axh.home.shortcut'].sudo().search([])._axh_visible(user)
        data = {
            'uid': user.id,
            'user_name': user.name,
            'company_name': company.name,
            'tagline': company.axh_home_tagline or '',
            'image_url': company._axh_image_url('axh_home_image'),
            'show_hero': company.axh_home_hero,
            'show_metrics': company.axh_home_metrics,
            'show_activities': company.axh_home_activities,
            'show_shortcuts': company.axh_home_shortcuts,
            'shortcuts': [{'id': s.id, 'name': s.name, 'menu_id': s.menu_id.id, 'icon': s.icon, 'color': s.color}
                          for s in shortcuts],
            'is_admin': user.has_group('base.group_system'),
            'hidden_metrics': [],
        }
        if data['is_admin']:
            hidden = set(filter(None, (company.axh_home_hidden_metrics or '').split(',')))
            data['hidden_metrics'] = [{'key': d[0], 'label': d[1]} for d in self._axh_metric_definitions()
                                      if d[0] in hidden]
        data['metrics'] = self.axh_home_metrics() if company.axh_home_metrics else []
        data.update(self.axh_home_activities() if company.axh_home_activities else {'activities': [], 'total': 0})
        return data
