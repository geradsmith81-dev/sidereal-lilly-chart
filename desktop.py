"""Desktop-only behaviour for The Sidereal Oracle (thin wrapper: the code is in sharedcore/desktop.py).

Covers where this computer keeps The Sidereal Oracle's data, the Quit button, the automatic shutdown when the app
window is closed, the password used when the app is shared on the local network, and clearing stored data.
Everything here is switched off on the hosted (GitHub / Streamlit Community Cloud) copy, because only
tools/launch.py sets SIDEREALORACLE_DESKTOP=1. Pages keep using ``import desktop as dk``.
"""
from app_spec import SPEC
from sharedcore import compat
from sharedcore import desktop as _core

_core.configure(SPEC)
from sharedcore.desktop import *  # noqa: E402,F401,F403

globals().update(compat.desktop_names(SPEC))


def require_password(st, password=None, heading=None, prompt=None, button=None):
    """As sharedcore.desktop.require_password, with this app's own wording of the prompt."""
    return _core.require_password(
        st, password, heading,
        prompt or 'Enter the password shown in The Sidereal Oracle sharing window on that computer.', button)
