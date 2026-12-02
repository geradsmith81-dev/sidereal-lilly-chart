"""Explanatory pop-up windows (user request, 1 Dec 2026).

1. Every circled "?" help icon opens its explanation in a pop-up window when it is clicked or tapped (the help text
   still shows on mouse-over as before). Streamlit draws each icon as a button named "Help for <label>"; the help texts
   of the run are collected here (install_help_capture) and handed to a small piece of JavaScript (mount), which
   matches the button's name to its text and opens the window.
2. The names of the planets and of the constellations are clickable wherever the app writes them with link(),
   linkify() or chips(): the window describes the body's or the sign's astrological meaning in the words of the
   reading in use (William Lilly, Christian Astrology 1647, or Ptolemy, Tetrabiblos, tr. Robbins 1940), with the page
   or chapter and "More" links to other glossaries.

Nothing is sent anywhere: the windows are built in the visitor's browser from text the app already has.
"""
import functools
import html
import threading
import inspect
import json
import os
import re

import pandas as pd
import streamlit as st

HERE = os.path.dirname(os.path.abspath(__file__))
_REG = '_xp_reg'

# ---------------------------------------------------------------- the run's register
def new_page():
    """Called by app.py at the start of every run: a fresh register of help texts and clickable names."""
    st.session_state[_REG] = {'help': {}, 'hkey': {}, 'items': {}}


def _reg():
    r = st.session_state.get(_REG)
    if not isinstance(r, dict):
        r = {'help': {}, 'hkey': {}, 'items': {}}
        st.session_state[_REG] = r
    return r


def _norm(s):
    return re.sub(r'\s+', ' ', str(s or '').strip())


def _plain_label(s):
    """A widget label without its Markdown marks, for the window title."""
    s = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', _norm(s))
    s = re.sub(r':material/[a-z_]+:', '', s)
    return re.sub(r'[*_`]', '', s).strip()


def md_html(text):
    """The little Markdown used in help texts -> safe HTML: bold, italics, code, links and line breaks."""
    s = html.escape(str(text or ''), quote=False)
    s = re.sub(r'\[([^\]]+)\]\((https?://[^)\s]+)\)', lambda m: f'<a href="{html.escape(m.group(2))}" target="_blank" '
                                                         f'rel="noopener">{m.group(1)}</a>', s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
    s = re.sub(r'(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])', r'<i>\1</i>', s)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    paras = [p.strip() for p in re.split(r'\n\s*\n', s) if p.strip()]
    return ''.join(f'<p>{p.replace(chr(10), "<br>")}</p>' for p in paras)


# ---------------------------------------------------------------- 1. the help texts
_HELP_WIDGETS = ('toggle', 'checkbox', 'radio', 'selectbox', 'multiselect', 'number_input', 'text_input', 'text_area',
                 'time_input', 'date_input', 'slider', 'select_slider', 'segmented_control', 'pills', 'metric',
                 'file_uploader', 'camera_input', 'color_picker', 'button', 'download_button', 'feedback')


def _remember_help(label, text, key):
    if not text:
        return
    try:
        e = {'t': _plain_label(label) or 'Help', 'b': md_html(text)}
        r = _reg()
        r['help'][_norm(label)] = e
        if key:
            r['hkey'][str(key)] = e
    except Exception:
        pass                              # never let the pop-ups break a widget


def _wrap(fn):
    @functools.wraps(fn)
    def w(self, *args, **kwargs):
        try:
            label = kwargs.get('label', args[0] if args else '')
            _remember_help(label, kwargs.get('help'), kwargs.get('key'))
        except Exception:
            pass
        return fn(self, *args, **kwargs)
    w._xp_wrapped = True
    return w


def install_help_capture():
    """Wrap Streamlit's widgets once per server process so that their help texts are noted in the run's register."""
    try:
        from streamlit.delta_generator import DeltaGenerator as DG
    except Exception:
        return
    for name in _HELP_WIDGETS:
        f = getattr(DG, name, None)
        if f is None or getattr(f, '_xp_wrapped', False):
            continue
        try:
            setattr(DG, name, _wrap(f))
            main = getattr(st, '_main', None)
            if main is not None and hasattr(st, name):
                setattr(st, name, getattr(main, name))        # st.toggle(...) etc. use the wrapped method too
        except Exception:
            continue


# ---------------------------------------------------------------- 2. planets and constellations
def _csv(name):
    try:
        return pd.read_csv(os.path.join(HERE, 'data', name), encoding='utf-8').fillna('')
    except Exception:
        return pd.DataFrame()


PN, SN, ED = _csv('planet_natures.csv'), _csv('sign_natures.csv'), _csv('essential_dignities.csv')
PTP, PTD = _csv('ptolemy_planets.csv'), _csv('ptolemy_dignities.csv')
SCAN = 'https://archive.org/details/b30338724'
PT_BASE = 'https://penelope.uchicago.edu/Thayer/E/Roman/Texts/Ptolemy/Tetrabiblos/'
GLYPH = {'Saturn': '\u2644', 'Jupiter': '\u2643', 'Mars': '\u2642', 'Sun': '\u2609', 'Venus': '\u2640', 'Mercury': '\u263f',
         'Moon': '\u263d', 'Uranus': '\u2645', 'Neptune': '\u2646', 'Pluto': '\u2647'}
SEVEN = ('Saturn', 'Jupiter', 'Mars', 'Sun', 'Venus', 'Mercury', 'Moon')
MODERN = {'Uranus': ('1781', 'William Herschel'), 'Neptune': ('1846', 'Johann Galle, from predictions by Le Verrier'),
          'Pluto': ('1930', 'Clyde Tombaugh; since 2006 the IAU counts it a dwarf planet')}
# the 13 IAU constellations on the ecliptic -> the sign of that name in Lilly's and Ptolemy's tables
IAU_SIGN = {'Aries': 'Aries', 'Taurus': 'Taurus', 'Gemini': 'Gemini', 'Cancer': 'Cancer', 'Leo': 'Leo', 'Virgo': 'Virgo',
            'Libra': 'Libra', 'Scorpius': 'Scorpio', 'Ophiuchus': None, 'Sagittarius': 'Sagittarius',
            'Capricornus': 'Capricorn', 'Aquarius': 'Aquarius', 'Pisces': 'Pisces'}
SIGN_IAU = {v: k for k, v in IAU_SIGN.items() if v}
SIGN_GLYPH = {'Aries': '\u2648', 'Taurus': '\u2649', 'Gemini': '\u264a', 'Cancer': '\u264b', 'Leo': '\u264c',
              'Virgo': '\u264d', 'Libra': '\u264e', 'Scorpio': '\u264f', 'Sagittarius': '\u2650', 'Capricorn': '\u2651',
              'Aquarius': '\u2652', 'Pisces': '\u2653'}
# "More" links (text fragments that jump to the entry; built 1 Dec 2026 from the Medieval Astrology Guide dictionary,
# checked to match exactly once on its page; Skyscript links open its glossary page for that letter)
MORE = json.loads(r"""{
"Sun": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/S#:~:text=Sun"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Sun%2D%20The%20fourth"
]
],
"Moon": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/M#:~:text=Moon"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Moon%2D%20The%20first"
]
],
"Mercury": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/M#:~:text=Mercury"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Mercury%2D%20The%20second"
]
],
"Venus": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/V#:~:text=Venus"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Venus%2D%20The%20third"
]
],
"Mars": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/M#:~:text=Mars"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Mars%2D%20The%20fifth"
]
],
"Jupiter": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/J#:~:text=Jupiter"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Jupiter%2D%20The%20sixth"
]
],
"Saturn": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/S#:~:text=Saturn"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Saturn%2D%20The%20seventh"
]
],
"Uranus": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/U#:~:text=Uranus"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Uranus%2D%20An%20outer"
]
],
"Neptune": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/N#:~:text=Neptune"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Neptune%2D%20An%20outer"
]
],
"Pluto": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/P#:~:text=Pluto"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Pluto%2D%20Once%20the"
]
],
"Aries": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/A#:~:text=Aries"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Aries%2D%20The%20first"
]
],
"Taurus": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/T#:~:text=Taurus"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Taurus%2D%20The%20second"
]
],
"Gemini": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/G#:~:text=Gemini"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Gemini%2D%20The%20third"
]
],
"Cancer": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/C#:~:text=Cancer"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Cancer%2D%20The%20fourth"
]
],
"Leo": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/L#:~:text=Leo"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Leo%2D%20The%20fifth"
]
],
"Virgo": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/V#:~:text=Virgo"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Virgo%2D%20The%20sixth"
]
],
"Libra": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/L#:~:text=Libra"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Libra%2D%20The%20seventh"
]
],
"Scorpio": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/S#:~:text=Scorpio"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Scorpio%2D%20The%20eighth"
]
],
"Sagittarius": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/S#:~:text=Sagittarius"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Sagittarius%2D%20The%20ninth"
]
],
"Capricorn": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/C#:~:text=Capricorn"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Capricorn%2D%20The%20tenth"
]
],
"Aquarius": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/A#:~:text=Aquarius"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Aquarius%2D%20The%20eleventh"
]
],
"Pisces": [
[
"Skyscript",
"https://www.skyscript.co.uk/glossary/P#:~:text=Pisces"
],
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Pisces%20%2D%20The"
]
],
"Constellation": [
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Constellation%2D%20An%20image"
]
],
"Sidereal Zodiac": [
[
"Medieval Astrology Guide",
"https://www.medievalastrologyguide.com/astrology-dictionary#:~:text=Sidereal%20Zodiac%2D%20A"
]
]
}""")


def _scan(p):
    return f'{SCAN}/page/n{int(p) + 34}/mode/1up'


def _first_page(s):
    m = re.search(r'\d+', str(s))
    return int(m.group()) if m else None


def _lilly_cite(pages):
    p = _first_page(pages)
    return f'Lilly, <i>Christian Astrology</i> (1647), <a href="{_scan(p)}" target="_blank" rel="noopener">p.{pages}</a>' \
        if p else 'Lilly, <i>Christian Astrology</i> (1647)'


def _pt_cite(cite):
    """'Tetrabiblos I.4, Loeb pp.35-37' -> a link to that chapter on LacusCurtius (as the rest of the app)."""
    try:
        import glossary
        m = re.match(r'\s*Tetrabiblos\s+([IV]+\.\d+),\s*Loeb\s+pp?\.(\d+)', str(cite))
        if m:
            return f'Ptolemy, <a href="{glossary.pt_url(m.group(1), int(m.group(2)))}" target="_blank" rel="noopener">' \
                   f'{html.escape(str(cite))}</a>'
    except Exception:
        pass
    return html.escape(str(cite))


def _more(*keys):
    links = []
    for k in keys:
        links += [f'<a href="{html.escape(u)}" target="_blank" rel="noopener">{html.escape(s)}</a>' for s, u in MORE.get(k, [])]
    return ' · '.join(dict.fromkeys(links))


def _the(n):
    """'the Sun', 'the Moon', but 'Mars'."""
    return f'the {n}' if n in ('Sun', 'Moon') else n


def _row(df, col, val):
    if df.empty or col not in df.columns:
        return None
    m = df[df[col] == val]
    return None if m.empty else m.iloc[0].to_dict()


def _q(text):
    return f'<blockquote>{html.escape(str(text))}</blockquote>' if str(text).strip() else ''


def _ptolemy():
    try:
        import school
        return school.is_ptolemy()
    except Exception:
        return False


def body_entry(name, ctx=''):
    """Title, HTML body and source line for a planet (or the Sun, the Moon, Uranus, Neptune, Pluto)."""
    g = GLYPH.get(name, '')
    now = f'<p class="xp-now">{html.escape(ctx)}</p>' if ctx else ''
    if name in MODERN:
        year, who = MODERN[name]
        b = (f'<p>{name} was discovered in {year} ({html.escape(who)}), after Lilly and long after Ptolemy, so neither '
             f'book gives it any meaning. The app draws it on the wheel with its true position, but it takes no part '
             f'in the readings, the scores or the good times (an app rule).</p>{now}')
        return dict(t=f'{g} {name}', b=b, c='', m=_more(name))
    if _ptolemy():
        r = _row(PTP, 'planet', name) or {}
        b = (f'<p><b>{name}</b> is {html.escape(r.get("beneficence", ""))}, {html.escape(r.get("gender", ""))} and of the '
             f'{html.escape(r.get("sect", ""))} sect in Ptolemy\'s scheme.</p>'
             f'<p><b>Its nature</b> ({_pt_cite(r.get("nature_cite", ""))}):</p>{_q(r.get("nature", ""))}'
             + (f'<p><b>Ruling the soul, in an honourable position</b> ({_pt_cite(r.get("honourable_cite", ""))}):</p>'
                f'{_q(r.get("honourable", ""))}' if r.get('honourable') else '')
             + (f'<p><b>In the opposite position</b> ({_pt_cite(r.get("opposite_cite", ""))}):</p>{_q(r.get("opposite", ""))}'
                if r.get('opposite') else '') + now)
        return dict(t=f'{g} {name}', b=b, c='Ptolemy, <i>Tetrabiblos</i>, tr. F. E. Robbins (Loeb, 1940)', m=_more(name))
    r = _row(PN, 'planet', name) or {}
    homes = [s for s in (ED.to_dict('records') if not ED.empty else []) if s.get('house_ruler') == name]
    exalt = [s['sign'] for s in (ED.to_dict('records') if not ED.empty else []) if s.get('exaltation') == name]
    det = [s['sign'] for s in (ED.to_dict('records') if not ED.empty else []) if s.get('detriment') == name]
    fall = [s['sign'] for s in (ED.to_dict('records') if not ED.empty else []) if s.get('fall') == name]
    rule = []
    if homes:
        rule.append('rules ' + ' and '.join(s['sign'] for s in homes))
    if exalt:
        rule.append('is exalted in ' + ' and '.join(exalt))
    if det:
        rule.append('is in detriment in ' + ' and '.join(det))
    if fall:
        rule.append('falls in ' + ' and '.join(fall))
    b = (f'<p><b>Its nature</b> ({_lilly_cite(r.get("nature_page", ""))}):</p>{_q(r.get("nature", ""))}'
         + (f'<p>In Lilly\'s table of dignities {name} ' + '; '.join(rule) + ' (<a href="' + _scan(104) +
            '" target="_blank" rel="noopener">p.104</a>).</p>' if rule else '')
         + (f'<p><b>Well dignified</b> (strong in the chart):</p>{_q(r.get("manners_well_dignified", ""))}'
            if r.get('manners_well_dignified') else '')
         + (f'<p><b>Ill dignified</b> (weak in the chart):</p>{_q(r.get("manners_ill_dignified", ""))}'
            if r.get('manners_ill_dignified') else '')
         + (f'<p><b>People it signifies:</b> {html.escape(r.get("quality_of_men", ""))}</p>' if r.get('quality_of_men') else '')
         + (f'<p><b>Friends and enemies:</b> {html.escape(r.get("friends_enemies", ""))}</p>' if r.get('friends_enemies') else '')
         + (f'<p><b>Its day and hour:</b> {html.escape(r.get("day_and_hour", ""))}</p>' if r.get('day_and_hour') else '')
         + now)
    return dict(t=f'{g} {name}', b=b, c=_lilly_cite(r.get('chapter_pages', '')) if r else '', m=_more(name))


def const_entry(iau, ctx=''):
    """Title, HTML body and source line for one of the 13 IAU constellations on the ecliptic."""
    sign = IAU_SIGN.get(iau)
    now = f'<p class="xp-now">{html.escape(ctx)}</p>' if ctx else ''
    real = (f'<p>{html.escape(iau)} is one of the 13 constellations that the ecliptic (the Sun\'s yearly path) crosses, '
            'with the boundaries the International Astronomical Union fixed in 1930. They are of unequal widths, so this '
            'app reads each one as the sign of that name, stretched or squeezed to 30 degrees (an app rule).</p>')
    if sign is None:          # Ophiuchus
        rule = ('In Ptolemy\'s reading a planet here has no familiarity with a sign (-1), and Ophiuchus is joined to '
                'Scorpius\'s place.' if _ptolemy() else
                'Lilly has no Ophiuchus: every point of his zodiac lies in one of twelve signs. A planet here has no '
                'house ruler, exaltation, triplicity, term or face, so the app scores it as peregrine (-5) and says why.')
        b = (f'<p>Ophiuchus, the Serpent-bearer, lies on the ecliptic between Scorpius and Sagittarius; the Sun passes '
             f'through it for about two and a half weeks each year.</p>{real.replace(" as the sign of that name", "")}'
             f'<p>{rule}</p>{now}')
        return dict(t='\u26ce Ophiuchus', b=b, c='An app rule', m=_more('Constellation', 'Sidereal Zodiac'))
    title = f'{SIGN_GLYPH.get(sign, "")} {iau}' + (f' (the sign {sign})' if sign != iau else '')
    if _ptolemy():
        d = _row(PTD, 'sign', sign) or {}
        facts = []
        if d.get('domicile'):
            facts.append(f'the house of {_the(d["domicile"])}')
        if d.get('exaltation'):
            facts.append(f'the exaltation of {_the(d["exaltation"])}')
        if d.get('depression'):
            facts.append(f'the depression of {_the(d["depression"])}')
        tri = ' and '.join(dict.fromkeys(_the(x) for x in (d.get('triplicity_day'), d.get('triplicity_night')) if x))
        b = (f'<p>For Ptolemy {sign} is a {html.escape(str(d.get("gender", "")))}, {html.escape(str(d.get("quality", "")))} '
             f'sign of the {html.escape(str(d.get("element", "")))} triangle'
             + (f' (governed by {tri})' if tri else '') + (': ' + ', '.join(facts) if facts else '') + '.</p>'
             f'{real}{now}')
        return dict(t=title, b=b, c=_pt_cite('Tetrabiblos I.17, Loeb pp.79-83') + ' (houses); I.18-I.19 (triangles, '
                    'exaltations)', m=_more(sign))
    r, d = _row(SN, 'sign', sign) or {}, _row(ED, 'sign', sign) or {}
    facts = []
    if d.get('house_ruler'):
        facts.append(f'the house of {_the(d["house_ruler"])}')
    if d.get('exaltation'):
        facts.append(f'the exaltation of {_the(d["exaltation"])}' + (f' (at {d["exaltation_deg"]}°)' if d.get('exaltation_deg') else ''))
    if d.get('detriment'):
        facts.append(f'the detriment of {_the(d["detriment"])}')
    if d.get('fall'):
        facts.append(f'the fall of {_the(d["fall"])}')
    tri = ' by day, '.join(_the(x) for x in (d.get('triplicity_day'), d.get('triplicity_night')) if x)
    b = (f'<p><b>Its nature</b> ({_lilly_cite(r.get("page", ""))}):</p>{_q(r.get("nature", ""))}'
         + (f'<p>In Lilly\'s table it is ' + '; '.join(facts) + (f'; its triplicity is ruled by {tri} by night' if
                                                                 d.get('triplicity_day') and d.get('triplicity_night')
                                                                 and d['triplicity_day'] != d['triplicity_night'] else '')
            + f' (<a href="{_scan(104)}" target="_blank" rel="noopener">p.104</a>).</p>' if facts else '')
         + (f'<p><b>The body it describes:</b> {html.escape(r.get("description_of_body", ""))}</p>' if r.get('description_of_body') else '')
         + (f'<p><b>Places:</b> {html.escape(r.get("places", ""))}</p>' if r.get('places') else '')
         + real + now)
    return dict(t=title, b=b, c=_lilly_cite(r.get('page', '')) if r else '', m=_more(sign))


def _id(name):
    return 'b:' + name if name in GLYPH else 'c:' + name


def _entry(name, ctx=''):
    if name in GLYPH:
        return body_entry(name, ctx)
    if name in IAU_SIGN:
        return const_entry(name, ctx)
    if name in SIGN_IAU:
        return const_entry(SIGN_IAU[name], ctx)
    return None


def note(name, ctx=''):
    """Register the window for a name (with an optional line about it in this chart); returns its id or None."""
    key = SIGN_IAU.get(name, name)
    e = _entry(key, ctx)
    if not e:
        return None
    i = _id(key)
    items = _reg()['items']
    if ctx or i not in items:
        items[i] = e
    return i


def link(name, text=None, ctx=''):
    """HTML for a clickable name (use in st.markdown(..., unsafe_allow_html=True))."""
    i = note(name, ctx)
    t = html.escape(text if text is not None else name)
    return f'<span class="xp-name" data-xp="{i}" role="button" tabindex="0">{t}</span>' if i else t


_NAMES = sorted(list(GLYPH) + list(IAU_SIGN) + list(SIGN_IAU), key=len, reverse=True)
_NAME_RE = re.compile(r'(?<![\w-])(' + '|'.join(map(re.escape, _NAMES)) + r')(?![\w-])')
_SKIP_RE = re.compile(r'(<[^>]*>|\[[^\]]*\]\([^)]*\)|`[^`]*`|https?://\S+|:material/[a-z_]+:)')


def linkify(text, ctx=None):
    """Make the planet and constellation names in a piece of the app's own Markdown clickable. Quoted lines (Lilly's or
    Ptolemy's words, starting with '>') and links, code and HTML tags are left alone. ctx: {name: line about it}."""
    if not text:
        return text
    ctx = ctx or {}
    out = []
    for line in str(text).split('\n'):
        if line.lstrip().startswith('>'):
            out.append(line)
            continue
        parts = _SKIP_RE.split(line)
        for k, part in enumerate(parts):
            if k % 2 == 0 and part:
                parts[k] = _NAME_RE.sub(lambda m: link(m.group(1), m.group(1), ctx.get(m.group(1), '')), part)
        out.append(''.join(p for p in parts if p is not None))
    return '\n'.join(out)


def md(text, ctx=None, where=None, **kw):
    """st.markdown with the names made clickable."""
    (where or st).markdown(linkify(text, ctx), unsafe_allow_html=True, **kw)


def chips(names, label='Tap a name to learn about it', ctx=None, where=None):
    """A row of clickable name chips (planets and constellations), e.g. under the wheel or a table."""
    ctx = ctx or {}
    seen, parts = set(), []
    for n in names:
        n = SIGN_IAU.get(n, n)
        if not n or n in seen:
            continue
        i = note(n, ctx.get(n, ''))
        if not i:
            continue
        seen.add(n)
        g = GLYPH.get(n) or SIGN_GLYPH.get(IAU_SIGN.get(n) or '', '') or ('\u26ce' if n == 'Ophiuchus' else '')
        parts.append(f'<span class="xp-chip" data-xp="{i}" role="button" tabindex="0">{g} {html.escape(n)}</span>')
    if parts:
        (where or st).markdown(f'<div class="xp-chips"><span class="xp-chips-label">{html.escape(label)}:</span> '
                               + ''.join(parts) + '</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------- the browser side
_CSS = """
.xp-name{cursor:pointer;border-bottom:1px dotted rgba(111,208,220,.85);}
.xp-name:hover,.xp-name:focus-visible{border-bottom-style:solid;outline:none;}
.xp-chips{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:4px 0 10px;}
.xp-chips-label{font-size:.85rem;opacity:.85;margin-right:2px;}
.xp-chip{display:inline-flex;align-items:center;gap:4px;min-height:36px;padding:4px 12px;border-radius:999px;cursor:pointer;
 border:1px solid rgba(247,241,234,.18);background:rgba(23,33,52,.88);font-size:.9rem;line-height:1.2;}
.xp-chip:hover,.xp-chip:focus-visible{border-color:#6fd0dc;outline:none;}
[data-testid="stTooltipIcon"] button{cursor:pointer;}
body.xp-open [data-testid="stTooltipContent"]{display:none !important;}
#xp-pop{position:fixed;inset:0;z-index:2147483000;display:flex;align-items:center;justify-content:center;
 background:rgba(5,8,14,.62);padding:16px;}
#xp-pop .xp-card{position:relative;width:100%;max-width:560px;max-height:min(82vh,680px);overflow:auto;
 background:#111927;color:#f7f1ea;border:1px solid rgba(247,241,234,.18);border-radius:16px;
 box-shadow:0 24px 64px rgba(0,0,0,.6);padding:20px 22px 18px;font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;}
#xp-pop h3{font-family:Georgia,"Times New Roman",serif;font-weight:500;color:#ffcd9c;font-size:1.25rem;margin:0 44px 12px 0;}
#xp-pop p{margin:0 0 10px;} #xp-pop blockquote{margin:0 0 12px;padding:6px 12px;border-left:3px solid #f2994a;
 background:rgba(11,17,28,.55);border-radius:0 10px 10px 0;font-family:Georgia,"Times New Roman",serif;}
#xp-pop a{color:#6fd0dc;} #xp-pop .xp-now{color:#ffcd9c;} #xp-pop .xp-src{color:#c4ccdb;font-size:.85rem;margin-top:12px;}
#xp-pop .xp-x{position:absolute;top:10px;right:10px;min-width:44px;min-height:44px;border-radius:12px;border:1px solid
 rgba(247,241,234,.18);background:#172134;color:#f7f1ea;font-size:1.3rem;cursor:pointer;}
#xp-pop .xp-x:focus-visible{outline:2px solid #6fd0dc;outline-offset:2px;}
@media (max-width:640px){#xp-pop{align-items:flex-end;padding:0;}#xp-pop .xp-card{max-width:none;border-radius:18px 18px 0 0;
 max-height:86vh;padding-bottom:calc(20px + env(safe-area-inset-bottom,0px));}}
@media (pointer:coarse){#xp-pop .xp-card{padding-bottom:calc(120px + env(safe-area-inset-bottom,0px));}}
@media (pointer:coarse) and (min-width:641px){#xp-pop{padding-bottom:calc(96px + env(safe-area-inset-bottom,0px));}}
"""
_JS = """
export default function (component) {
  const d = component.data || {};
  const S = (window.__siderealXp = window.__siderealXp || {});
  S.help = d.help || {}; S.hkey = d.hkey || {}; S.items = d.items || {};
  if (S.installed) { return; }
  S.installed = true;
  const doc = document;
  const style = doc.createElement('style'); style.id = 'xp-style'; style.textContent = d.css || ''; doc.head.appendChild(style);
  let back = null;
  const norm = s => (s || '').replace(/\\s+/g, ' ').trim();
  const bare = s => norm(s).replace(/[*_`]/g, '');
  function close() {
    const el = doc.getElementById('xp-pop');
    if (el) { el.remove(); doc.body.classList.remove('xp-open'); if (back && back.focus) { try { back.focus(); } catch (e) {} } }
  }
  function open(e) {
    close(); back = doc.activeElement;
    const wrap = doc.createElement('div'); wrap.id = 'xp-pop';
    const card = doc.createElement('div'); card.className = 'xp-card';
    card.setAttribute('role', 'dialog'); card.setAttribute('aria-modal', 'true'); card.setAttribute('aria-labelledby', 'xp-title');
    const x = doc.createElement('button'); x.className = 'xp-x'; x.type = 'button'; x.setAttribute('aria-label', 'Close'); x.textContent = '\\u00d7';
    const h = doc.createElement('h3'); h.id = 'xp-title'; h.textContent = e.t || '';
    const b = doc.createElement('div'); b.className = 'xp-b'; b.innerHTML = e.b || '';
    card.appendChild(x); card.appendChild(h); card.appendChild(b);
    const src = [e.c, e.m ? 'More: ' + e.m : ''].filter(Boolean).join(' \\u00b7 ');
    if (src) { const s = doc.createElement('div'); s.className = 'xp-src'; s.innerHTML = src; card.appendChild(s); }
    wrap.appendChild(card); doc.body.appendChild(wrap); doc.body.classList.add('xp-open');
    x.addEventListener('click', close);
    wrap.addEventListener('click', ev => { if (ev.target === wrap) { close(); } });
    x.focus();
  }
  function helpFor(btn) {
    const al = btn.getAttribute('aria-label') || '';
    const lab = al.indexOf('Help for ') === 0 ? norm(al.slice(9)) : '';
    if (lab) {
      if (S.help[lab]) { return S.help[lab]; }
      const k = bare(lab);
      for (const key in S.help) { if (bare(key) === k) { return S.help[key]; } }
    }
    const box = btn.closest('[class*="st-key-"]');
    if (box) { for (const c of box.classList) { if (c.indexOf('st-key-') === 0 && S.hkey[c.slice(7)]) { return S.hkey[c.slice(7)]; } } }
    return null;
  }
  function handle(ev) {
    const t = ev.target; if (!t || !t.closest) { return false; }
    if (t.closest('#xp-pop')) { return false; }
    const n = t.closest('[data-xp]');
    if (n) { const e = S.items[n.getAttribute('data-xp')]; if (e) { ev.preventDefault(); ev.stopPropagation(); open(e); return true; } }
    const icon = t.closest('[data-testid="stTooltipIcon"]');
    if (icon) {
      const btn = icon.querySelector('button') || icon; const e = helpFor(btn);
      if (e) { ev.preventDefault(); ev.stopPropagation(); open(e); return true; }
    }
    return false;
  }
  doc.addEventListener('click', handle, true);
  doc.addEventListener('keydown', ev => {
    if (ev.key === 'Escape') { if (doc.getElementById('xp-pop')) { ev.stopPropagation(); close(); } return; }
    if ((ev.key === 'Enter' || ev.key === ' ') && ev.target && ev.target.closest && ev.target.closest('[data-xp]')) { handle(ev); }
  }, true);
}
"""
_component = None
try:
    _component = st.components.v2.component('sidereal_oracle_explain', js=_JS, isolate_styles=False)
except Exception:                         # an older Streamlit without st.components.v2: plain tooltips only
    _component = None


def mount():
    """Hand the run's help texts and name windows to the browser. Called once, at the end of every run."""
    if _component is None:
        return
    r = _reg()
    try:
        with st.container(key='sidereal_explain_box'):
            # the styles also come with the page itself, so the names look right before the script has started
            st.markdown('<style>.st-key-sidereal_explain_box{display:none !important;}' + _CSS + '</style>',
                        unsafe_allow_html=True)
            _component(key='sidereal_explain', data={'help': r['help'], 'hkey': r['hkey'], 'items': r['items'], 'css': _CSS})
    except Exception:
        pass


# A page that ends early with st.stop() (e.g. the Chart page in Simple view) used to end the whole run, and Streamlit
# throws away anything drawn after a stop, so the pop-up script never reached the browser. While a page runs inside
# run(), st.stop() ends only the page; the pop-up script is then drawn and the run ends normally.
# The switch is per thread, so one visitor's page never changes what st.stop() does for another.
_TLS = threading.local()


class _PageStopped(BaseException):
    """Raised by st.stop() inside run(): ends the page, not the run."""


def _install_stop_guard():
    real = getattr(st, '_xp_real_stop', None)
    if real is None:
        real = st.stop
        try:
            st._xp_real_stop = real
        except Exception:
            return

    def stop():
        if getattr(_TLS, 'guard', False):
            raise _PageStopped()
        return real()
    stop.__doc__ = getattr(real, '__doc__', None)
    try:
        st.stop = stop
    except Exception:
        pass


def run(page):
    """Run the page (a function); a st.stop() in it ends only the page. Then hand the pop-up windows to the browser."""
    _install_stop_guard()
    _TLS.guard = True
    try:
        page()
    except _PageStopped:
        pass
    finally:
        _TLS.guard = False
        mount()
