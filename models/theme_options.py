"""Horizon theme options: allowed values, defaults and palettes. Shared by the server and the web client."""
import re

PRESETS = {
    # name: (label, main colour, top bar colour, sidebar colour)
    'horizon': ('Horizon', '#2563eb', '#0f172a', '#111c33'),
    'evergreen': ('Evergreen', '#15803d', '#14301f', '#173a26'),
    'harbour': ('Harbour', '#0e7490', '#0b2a36', '#0f3441'),
    'amber': ('Amber', '#b45309', '#2b1d0e', '#33230f'),
    'rose': ('Rose', '#be185d', '#2a0f1d', '#331224'),
    'violet': ('Violet', '#6d28d9', '#1e1537', '#251a43'),
    'graphite': ('Graphite', '#475569', '#111827', '#1f2937'),
    'sand': ('Sand', '#9a6b3f', '#f5efe6', '#efe6d8'),
    'crimson': ('Crimson', '#b91c1c', '#ffffff', '#f8fafc'),
    'mint': ('Mint', '#0d9488', '#ffffff', '#f0fdfa'),
}

DRAWERS = {
    # name: (label, CSS background)
    'sunrise': ('Sunrise', 'linear-gradient(135deg, #ff9a8b 0%, #ff6a88 55%, #ff99ac 100%)'),
    'lagoon': ('Lagoon', 'linear-gradient(135deg, #0f4c75 0%, #3282b8 55%, #bbe1fa 100%)'),
    'meadow': ('Meadow', 'linear-gradient(135deg, #134e5e 0%, #2f855a 55%, #9ae6b4 100%)'),
    'dusk': ('Dusk', 'linear-gradient(135deg, #2c1a4d 0%, #875a7b 55%, #f3c6d3 100%)'),
    'nebula': ('Nebula', 'linear-gradient(160deg, #0b1220 0%, #312e81 55%, #6d28d9 100%)'),
    'ember': ('Ember', 'linear-gradient(135deg, #2d1b17 0%, #c2410c 55%, #fbbf24 100%)'),
    'glacier': ('Glacier', 'linear-gradient(135deg, #e0f2fe 0%, #bae6fd 55%, #7dd3fc 100%)'),
    'pearl': ('Pearl', 'linear-gradient(135deg, #f8fafc 0%, #eef2f7 60%, #dfe6ee 100%)'),
    'peach': ('Peach', 'linear-gradient(135deg, #fde8d7 0%, #fbcfb0 55%, #f6a97c 100%)'),
    'slate': ('Slate', 'linear-gradient(160deg, #0f172a 0%, #1e293b 60%, #334155 100%)'),
    'teal': ('Teal', 'linear-gradient(135deg, #042f2e 0%, #0f766e 55%, #5eead4 100%)'),
    'night': ('Night', '#111827'),
}

LIGHT_DRAWERS = ('glacier', 'pearl', 'peach')

FONTS = {
    'system': ('System default', None),
    'inter': ('Inter', 'Inter'),
    'roboto': ('Roboto', 'Roboto'),
    'open_sans': ('Open Sans', 'Open Sans'),
    'lato': ('Lato', 'Lato'),
    'poppins': ('Poppins', 'Poppins'),
    'montserrat': ('Montserrat', 'Montserrat'),
    'nunito': ('Nunito', 'Nunito'),
    'source_sans': ('Source Sans 3', 'Source Sans 3'),
    'rubik': ('Rubik', 'Rubik'),
    'raleway': ('Raleway', 'Raleway'),
    'work_sans': ('Work Sans', 'Work Sans'),
    'manrope': ('Manrope', 'Manrope'),
    'dm_sans': ('DM Sans', 'DM Sans'),
    'figtree': ('Figtree', 'Figtree'),
}

CHOICES = {
    'layout': ['classic', 'sidebar'],
    'palette': list(PRESETS) + ['custom'],
    'drawer': list(DRAWERS) + ['custom', 'image'],
    'font': list(FONTS),
    'font_size': ['small', 'normal', 'large'],
    'zoom': ['90', '100', '110', '120'],
    'input_style': ['default', 'underline', 'filled', 'rounded'],
    'checkbox_style': ['default', 'rounded', 'circle', 'square'],
    'radio_style': ['default', 'filled', 'ring', 'square'],
    'separator_style': ['default', 'line', 'dashed', 'tinted', 'bold'],
    'tab_style': ['default', 'pills', 'underline', 'boxed', 'segmented'],
    'popup_anim': ['none', 'fade', 'zoom', 'slide', 'slide_up', 'slide_down', 'flip', 'bounce', 'rotate', 'blur',
                   'swing'],
    'loader': ['default', 'spinner', 'dots', 'bars', 'pulse', 'ring', 'dual', 'wave', 'square', 'bounce',
               'progress'],
    'list_density': ['comfortable', 'compact'],
    'chatter': ['auto', 'bottom'],
    'chatter_density': ['comfortable', 'compact'],
    'dialog_size': ['standard', 'wide', 'full'],
    'profile_position': ['navbar', 'sidebar'],
}

BOOLEANS = ['dark', 'list_striped', 'sticky_list', 'sidebar_pinned', 'greeting', 'drawer_group', 'show_logo']

COLORS = ['primary_color', 'navbar_color', 'sidebar_color', 'drawer_color']

DEFAULTS = {
    'layout': 'sidebar',
    'palette': 'horizon',
    'primary_color': '#2563eb',
    'navbar_color': '#0f172a',
    'sidebar_color': '#111c33',
    'drawer': 'lagoon',
    'drawer_color': '#1b2a4a',
    'font': 'inter',
    'font_size': 'normal',
    'zoom': '100',
    'input_style': 'default',
    'checkbox_style': 'default',
    'radio_style': 'default',
    'separator_style': 'default',
    'tab_style': 'default',
    'popup_anim': 'fade',
    'loader': 'default',
    'list_density': 'comfortable',
    'chatter': 'auto',
    'chatter_density': 'comfortable',
    'dialog_size': 'standard',
    'profile_position': 'navbar',
    'dark': False,
    'list_striped': False,
    'sticky_list': True,
    'sidebar_pinned': True,
    'greeting': True,
    'drawer_group': False,
    'show_logo': True,
    'favorites': [],
}

# preferences every user keeps for himself, even when the appearance is set by the company
PERSONAL = ['dark', 'zoom', 'sidebar_pinned', 'favorites', 'greeting', 'drawer_group', 'dialog_size', 'chatter',
            'chatter_density']

# preferences that can be exported and imported between databases (no record ids)
EXPORTABLE = [key for key in DEFAULTS if key != 'favorites']

HEX = re.compile(r'^#[0-9a-fA-F]{6}$')


def sanitize(values):
    """Keep only known keys with allowed values."""
    clean = {}
    for key, value in (values or {}).items():
        if key in CHOICES:
            value = str(value)
            if value in CHOICES[key]:
                clean[key] = value
        elif key in BOOLEANS:
            clean[key] = bool(value)
        elif key in COLORS:
            if isinstance(value, str) and HEX.match(value):
                clean[key] = value.lower()
        elif key == 'favorites':
            if isinstance(value, (list, tuple)):
                clean[key] = [int(v) for v in value if isinstance(v, int) or str(v).isdigit()][:60]
    return clean


def contrast_color(hex_color):
    """Black or white text, whichever reads better on the colour."""
    red, green, blue = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    luminance = (0.299 * red + 0.587 * green + 0.114 * blue) / 255
    return '#1f2328' if luminance > 0.6 else '#ffffff'


def colors(prefs):
    """Main, top bar and sidebar colours of the preferences."""
    if prefs['palette'] == 'custom':
        return prefs['primary_color'], prefs['navbar_color'], prefs['sidebar_color']
    _label, primary, navbar, sidebar = PRESETS[prefs['palette']]
    return primary, navbar, sidebar


def head_values(prefs, drawer_image_url=None, sidebar_image_url=None, logo_url=None):
    """CSS classes and variables applied to the html element before the web client starts."""
    primary, navbar, sidebar = colors(prefs)
    if prefs['drawer'] == 'custom':
        drawer = prefs['drawer_color']
    elif prefs['drawer'] == 'image' and drawer_image_url:
        drawer = "center / cover no-repeat url('%s')" % drawer_image_url
    else:
        drawer = DRAWERS.get(prefs['drawer'], DRAWERS['lagoon'])[1]
    classes = ['o_axh_theme', 'o_axh_layout_%s' % prefs['layout'],
               'o_axh_profile_%s' % prefs['profile_position'],
               'o_axh_font_%s' % prefs['font'], 'o_axh_fs_%s' % prefs['font_size'],
               'o_axh_input_%s' % prefs['input_style'], 'o_axh_check_%s' % prefs['checkbox_style'],
               'o_axh_radio_%s' % prefs['radio_style'], 'o_axh_sep_%s' % prefs['separator_style'],
               'o_axh_tab_%s' % prefs['tab_style'], 'o_axh_anim_%s' % prefs['popup_anim'],
               'o_axh_loader_%s' % prefs['loader'], 'o_axh_density_%s' % prefs['list_density'],
               'o_axh_chatter_%s' % prefs['chatter'], 'o_axh_chatter_%s' % prefs['chatter_density'],
               'o_axh_dialog_%s' % prefs['dialog_size']]
    if prefs['dark']:
        classes.append('o_axh_dark')
    if prefs['show_logo']:
        classes.append('o_axh_show_logo')
    if prefs['list_striped']:
        classes.append('o_axh_striped')
    if prefs['sticky_list']:
        classes.append('o_axh_sticky')
    if prefs['sidebar_pinned'] and prefs['layout'] == 'sidebar':
        classes.append('o_axh_pinned')
    if contrast_color(navbar) == '#ffffff':
        classes.append('o_axh_navbar_dark')
    if contrast_color(sidebar) != '#ffffff':
        classes.append('o_axh_sidebar_light')
    if prefs['drawer'] in LIGHT_DRAWERS or (prefs['drawer'] == 'custom' and contrast_color(prefs['drawer_color']) != '#ffffff'):
        classes.append('o_axh_drawer_light')
    font = FONTS[prefs['font']][1]
    style = {
        '--axh-primary': primary,
        '--axh-on-primary': contrast_color(primary),
        '--axh-navbar': navbar,
        '--axh-on-navbar': contrast_color(navbar),
        '--axh-sidebar': sidebar,
        '--axh-on-sidebar': contrast_color(sidebar),
        '--axh-drawer-bg': drawer,
        '--axh-zoom': str(int(prefs['zoom']) / 100),
    }
    if font:
        style['--axh-font'] = "'%s'" % font
    if sidebar_image_url:
        style['--axh-sidebar-image'] = "url('%s')" % sidebar_image_url
    if prefs['show_logo'] and logo_url:
        style['--axh-logo'] = "url('%s')" % logo_url
    return {
        'classes': ' '.join(classes),
        'style': '; '.join('%s: %s' % item for item in style.items()),
        'theme_color': navbar if navbar.lower() != '#ffffff' else primary,
        'dark': prefs['dark'],
    }
