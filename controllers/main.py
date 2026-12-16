import base64
import json
import re

from odoo import http
from odoo.http import request


class AxhThemeController(http.Controller):

    @http.route('/axs_horizon_theme/login_image/<int:company_id>', type='http', auth='public', methods=['GET'])
    def login_image(self, company_id, **kwargs):
        """The login page image, readable before signing in."""
        company = request.env['res.company'].sudo().browse(company_id).exists()
        if not company or not company.axh_login_image:
            return request.not_found()
        data = company.axh_login_image
        content = data.content if hasattr(data, 'content') else base64.b64decode(data)
        mimetype = 'image/png' if content[:4] == b'\x89PNG' else 'image/jpeg' if content[:2] == b'\xff\xd8' \
            else 'image/webp' if content[8:12] == b'WEBP' else 'image/gif' if content[:3] == b'GIF' else None
        if not mimetype:
            return request.not_found()
        return request.make_response(content, headers=[
            ('Content-Type', mimetype), ('Cache-Control', 'public, max-age=86400')])

    @http.route('/axs_horizon_theme/export/<int:company_id>', type='http', auth='user', methods=['GET'])
    def export_theme(self, company_id, **kwargs):
        """Theme and branding settings of a company as a JSON file (administrators)."""
        if not request.env.user.has_group('base.group_system'):
            return request.not_found()
        company = request.env['res.company'].browse(company_id).exists()
        if not company or company not in request.env.user.company_ids:
            return request.not_found()
        content = json.dumps(company.sudo()._axh_export(), indent=2, ensure_ascii=False)
        filename = 'horizon-theme-%s.json' % re.sub(r'[^A-Za-z0-9]+', '-', company.name).strip('-').lower()
        return request.make_response(content, headers=[
            ('Content-Type', 'application/json; charset=utf-8'),
            ('Content-Disposition', 'attachment; filename="%s"' % filename)])
