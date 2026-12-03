"""The Sidereal Oracle's settings for sharedcore (the app's identity stays in the app's own modules)."""
from sharedcore.appspec import AppSpec

SPEC = AppSpec(
    app='The Sidereal Oracle', slug='siderealoracle', prefix='SIDEREALORACLE', port=8504,
    install_folder='SiderealLillyApp', data_folder='TheSiderealOracle',
    icon=r'assets\lilly_icon.ico', shortcut='The Sidereal Oracle.lnk',
    old_shortcuts=('Sidereal Oracle.lnk', "William Lilly's Sidereal Chart.lnk"),
    data_dirs={'SIDEREALORACLE_PROFILE_DIR': ('profile',), 'SIDEREALORACLE_EPHEM_DIR': ('ephem',)},
    move_old=('profile',),
    clear_title='saved profile, picture, friends and Biography notes',
    clear_text=('Your saved profile (name, picture, birth details and where you live), your friends and your '
                'Biography chart notes are kept on this computer. Clear them before you lend or hand on this computer.'),
)
