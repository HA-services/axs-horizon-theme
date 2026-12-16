import base64
import json

from odoo import _, fields, models
from odoo.exceptions import AccessError, UserError


class AxhThemeImport(models.TransientModel):
    _name = 'axh.theme.import'
    _description = 'Import Theme Settings'

    company_id = fields.Many2one('res.company', required=True, default=lambda self: self.env.company)
    file = fields.Binary('Theme File', required=True, help='A file made with "Export the theme settings".')
    filename = fields.Char('File Name')

    def action_import(self):
        self.ensure_one()
        if not self.env.user.has_group('base.group_system') or self.company_id not in self.env.user.company_ids:
            raise AccessError(_('Only administrators can import theme settings.'))
        if not self.file:
            raise UserError(_('Choose a theme file to import.'))
        value = self.file
        # Odoo 20 gives the file itself, earlier versions base64
        content = value.content if hasattr(value, 'content') else base64.b64decode(value)
        try:
            data = json.loads(content.decode('utf-8'))
        except (ValueError, UnicodeDecodeError):
            raise UserError(_('This file is not a valid theme file.'))
        count = self.company_id.sudo()._axh_import(data)
        return {
            'type': 'ir.actions.client', 'tag': 'display_notification',
            'params': {'type': 'success', 'title': _('Theme imported'),
                       'message': _('%s settings imported. The page reloads to show the theme.') % count,
                       'next': {'type': 'ir.actions.client', 'tag': 'reload'}},
        }
