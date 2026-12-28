# NBA picks : récupère ESPN, calcule les picks, écrit docs/index.html + docs/NBA_stats_picks.xlsx
import os, re, json, math, time, datetime as dt
import requests
import pandas as pd, numpy as np
from zoneinfo import ZoneInfo
from concurrent.futures import ThreadPoolExecutor
import xlsxwriter
from xlsxwriter.utility import xl_rowcol_to_cell, xl_cell_to_rowcol

TZ = ZoneInfo('Europe/Budapest')
ROOT = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(ROOT, 'cache') + '/'
OUT = os.path.join(ROOT, 'docs', 'NBA_stats_picks.xlsx')
STAGE = 3
os.makedirs(D, exist_ok=True); os.makedirs(os.path.join(ROOT, 'docs'), exist_ok=True)
now = dt.datetime.now(TZ)
us_day = now.date()
y_day = us_day - dt.timedelta(days=1)
# ESPN date du scoreboard : avant 12:00 Budapest on veut la soirée US qui commence le soir même
SESSION = requests.Session()
SESSION.headers['User-Agent'] = 'Mozilla/5.0'

def dl(url, fn):
    for attempt in range(4):
        try:
            r = SESSION.get(url, timeout=30)
            r.raise_for_status()
            json.loads(r.text)
            open(D + fn, 'w', encoding='utf-8').write(r.text)
            return True
        except Exception:
            time.sleep(1.5 * (attempt + 1))
    return False

def jload(fn):
    return json.load(open(D + fn, encoding='utf-8'))

def cell(r, c):
    return xl_rowcol_to_cell(r, c)

_fmt = {}
def _f(wb, style, nf):
    key = (json.dumps(style, sort_keys=True), nf)
    if key not in _fmt:
        d = dict(style or {})
        if nf and nf != 'General' and nf != '@':
            d['num_format'] = nf
        _fmt[key] = wb.add_format(d)
    return _fmt[key]

def set_cell_range(wb, ref, values, styles=None, number_format=None, header_rows=0, types=None):
    m = re.match(r"'?([^'!]+)'?!([A-Z]+\d+)(?::([A-Z]+\d+))?", ref)
    ws = wb.get_worksheet_by_name(m.group(1))
    r0, c0 = xl_cell_to_rowcol(m.group(2))
    for i, row in enumerate(values):
        for j, v in enumerate(row):
            st = styles[i][j] if styles else None
            nf = number_format[i][j] if number_format else None
            fm = _f(wb, st, nf)
            if v is None or (isinstance(v, float) and math.isnan(v)):
                ws.write_blank(r0 + i, c0 + j, None, fm)
            elif isinstance(v, str) and v.startswith('='):
                ws.write_formula(r0 + i, c0 + j, v, fm)
            elif isinstance(v, (dt.date, dt.datetime, pd.Timestamp)):
                ws.write_datetime(r0 + i, c0 + j, pd.Timestamp(v).to_pydatetime(), _f(wb, st, nf if nf not in (None, 'General') else 'dd/mm/yyyy'))
            elif isinstance(v, (bool, np.bool_)):
                ws.write(r0 + i, c0 + j, 'Oui' if v else 'Non', fm)
            elif isinstance(v, (int, float, np.integer, np.floating)):
                ws.write_number(r0 + i, c0 + j, float(v), fm)
            else:
                ws.write_string(r0 + i, c0 + j, str(v), fm)

def valid_save(wb, path):
    wb.close(); return {}

# ---------- Récupération ----------
base = 'https://site.api.espn.com/apis/site/v2/sports/basketball/nba/'
srcs = {
    'stand.json': 'https://site.api.espn.com/apis/v2/sports/basketball/nba/standings',
    'inj.json': base + 'injuries',
    'sb.json': base + f'scoreboard?dates={us_day:%Y%m%d}',
    'sb_y.json': base + f'scoreboard?dates={y_day:%Y%m%d}',
}
with ThreadPoolExecutor(5) as p:
    list(p.map(lambda kv: dl(kv[1], kv[0]), srcs.items()))

PU = 'https://site.web.api.espn.com/apis/common/v3/sports/basketball/nba/statistics/byathlete?region=us&lang=en&contentorigin=espn&isqualified=false&limit=100&sort=offensive.avgPoints%3Adesc&page='
with ThreadPoolExecutor(6) as p:
    list(p.map(lambda pg: dl(PU + str(pg), f'players_p{pg}.json'), range(1, 7)))
pages = [jload(f'players_p{pg}.json') for pg in range(1, 7) if os.path.exists(D + f'players_p{pg}.json')]
d = pages[0]
rows = []
for a in [x for pg in pages for x in pg['athletes']]:
    ath = a['athlete']
    r = {'Joueur': ath['displayName'], 'Équipe': ath.get('teamShortName'), 'Poste': (ath.get('position') or {}).get('abbreviation'), 'Âge': ath.get('age'), '_id': ath['id']}
    for c in a['categories']:
        names = [x['names'] for x in d['categories'] if x['name'] == c['name']][0]
        for n, v in zip(names, c['totals']):
            r[c['name'] + '.' + n] = v
    rows.append(r)
P = pd.DataFrame(rows)
for c in P.columns:
    if '.' in c:
        P[c] = pd.to_numeric(P[c].astype(str).str.replace(',', ''), errors='coerce')

rot = P[P['general.avgMinutes'] >= 15]
with ThreadPoolExecutor(3) as p:
    list(p.map(lambda pid: dl(f'https://site.web.api.espn.com/apis/common/v3/sports/basketball/nba/athletes/{pid}/gamelog', f'gl_{pid}.json'), rot['_id']))

def parse_gl(pid):
    fn = D + f'gl_{pid}.json'
    if not os.path.exists(fn):
        return None
    try:
        g = json.load(open(fn))
    except Exception:
        return None
    names = g['names']; out = []
    for stt in g.get('seasonTypes', []):
        if 'Regular' not in stt['displayName']:
            continue
        for cat in stt.get('categories', []):
            for ev in cat.get('events') or []:
                e = g['events'].get(ev['eventId'], {})
                r = dict(zip(names, ev['stats'])); r['date'] = e.get('gameDate'); r['opp'] = (e.get('opponent') or {}).get('abbreviation')
                out.append(r)
    if not out:
        return None
    df = pd.DataFrame(out).sort_values('date', ascending=False)
    for c in ['minutes', 'totalRebounds', 'assists', 'points']:
        df[c] = pd.to_numeric(df[c], errors='coerce')
    df['3PM'] = pd.to_numeric(df['threePointFieldGoalsMade-threePointFieldGoalsAttempted'].str.split('-').str[0], errors='coerce')
    return df

GL = {pid: g for pid in rot['_id'] for g in [parse_gl(pid)] if g is not None}
form = []
for pid, g in GL.items():
    r = {'_id': pid, 'Dernier match': dt.datetime.fromisoformat(g['date'].iloc[0].replace('Z', '+00:00')).astimezone(TZ).date()}
    for n in (5, 10):
        h = g.head(n)
        r[f'PTS L{n}'] = h.points.mean(); r[f'REB L{n}'] = h.totalRebounds.mean(); r[f'AST L{n}'] = h.assists.mean(); r[f'MIN L{n}'] = h.minutes.mean()
    r['3PM L5'] = g.head(5)['3PM'].mean()
    form.append(r)
F = pd.DataFrame(form)
M = P.merge(F, on='_id', how='left')

st = jload('stand.json')
T = []
for ch in st['children']:
    for e in ch['standings']['entries']:
        s = {x['name']: x.get('displayValue') for x in e['stats']}
        T.append({'Équipe': e['team']['displayName'], 'Abr': e['team']['abbreviation'], 'Conf.': 'Est' if 'East' in ch['name'] else 'Ouest',
                  'V': int(s['wins']), 'D': int(s['losses']), 'Pts marqués': float(s['avgPointsFor']), 'Pts encaissés': float(s['avgPointsAgainst']),
                  'Domicile': s['Home'], 'Extérieur': s['Road'], '10 derniers': s['Last Ten Games'], 'Série': s['streak']})
T = pd.DataFrame(T)
Tx = T.set_index('Abr')
abbr = dict(zip(T['Équipe'], T['Abr']))
TID = {e['team']['abbreviation']: e['team']['id'] for ch in st['children'] for e in ch['standings']['entries']}
with ThreadPoolExecutor(6) as p:
    list(p.map(lambda kv: dl(f'https://site.api.espn.com/apis/site/v2/sports/basketball/nba/teams/{kv[1]}/schedule', f'sch_{kv[0]}.json'), TID.items()))
def _sc(x):
    v = x.get('score')
    return float(v.get('value', 0)) if isinstance(v, dict) else float(v or 0)
RES = {}
for ab in TID:
    lst = []
    try:
        for ev in jload(f'sch_{ab}.json').get('events', []):
            c = ev['competitions'][0]
            if not c['status']['type']['completed'] or 'Regular' not in ev.get('seasonType', {}).get('name', 'Regular'):
                continue
            me = [x for x in c['competitors'] if x['team']['abbreviation'] == ab][0]; op = [x for x in c['competitors'] if x['team']['abbreviation'] != ab][0]
            d_ = dt.datetime.fromisoformat(ev['date'].replace('Z', '+00:00')).astimezone(TZ)
            lst.append({'iso': d_.isoformat(), 'd': d_.strftime('%d/%m'), 'opp': op['team']['abbreviation'], 'h': me['homeAway'] == 'home', 'pf': _sc(me), 'pa': _sc(op), 'w': _sc(me) > _sc(op)})
    except Exception:
        pass
    RES[ab] = sorted(lst, key=lambda x: x['iso'], reverse=True)

inj = jload('inj.json')
I = []
for t in inj['injuries']:
    for x in t['injuries']:
        a = x.get('athlete', {})
        I.append({'Abr': abbr.get(t.get('displayName')), 'Joueur': a.get('displayName'), 'Statut': x.get('status'), 'Détail': x.get('shortComment'), 'Mis à jour': (x.get('date') or '')[:10]})
I = pd.DataFrame(I)
out_set = set(I[I.Statut == 'Out'].Joueur)
dtd_set = set(I[I.Statut != 'Out'].Joueur)

sb = jload('sb.json'); sby = jload('sb_y.json')
played_y = {x['team']['abbreviation'] for e in sby.get('events', []) for x in e['competitions'][0]['competitors']}
G = []
for e in sb.get('events', []):
    c = e['competitions'][0]; t = {x['homeAway']: x for x in c['competitors']}; o = (c.get('odds') or [{}])[0]
    G.append({'Heure (Budapest)': dt.datetime.fromisoformat(e['date'].replace('Z', '+00:00')).astimezone(TZ).strftime('%d/%m %H:%M'),
              'Ext.': t['away']['team']['abbreviation'], 'Dom.': t['home']['team']['abbreviation'],
              'Handicap bookmaker': o.get('details') or '', 'Total bookmaker': o.get('overUnder'),
              'B2B ext.': t['away']['team']['abbreviation'] in played_y, 'B2B dom.': t['home']['team']['abbreviation'] in played_y})
G = pd.DataFrame(G)
def _ml(x):
    try: return int(str(x).replace('+', ''))
    except Exception: return None
ODDS = {}
for e in sb.get('events', []):
    c = e['competitions'][0]; t = {x['homeAway']: x for x in c['competitors']}; o = (c.get('odds') or [{}])[0]
    a_, h_ = t['away']['team']['abbreviation'], t['home']['team']['abbreviation']
    hs = None
    m_ = re.match(r'([A-Z]+)\s*([+-]?\d+(?:\.\d+)?)', o.get('details') or '')
    if m_: hs = float(m_.group(2)) if m_.group(1) == h_ else -float(m_.group(2))
    elif (o.get('details') or '').upper() == 'EVEN': hs = 0.0
    ml = o.get('moneyline') or {}
    ODDS[f'{a_} @ {h_}'] = {'hs': hs, 'mlh': _ml(((ml.get('home') or {}).get('close') or {}).get('odds')), 'mla': _ml(((ml.get('away') or {}).get('close') or {}).get('odds'))}

# ---------- Cotes Winamax / Betclic / Unibet (pages publiques, sans clé) ----------
import unicodedata, time as _time
_UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36', 'Accept-Language': 'fr-FR,fr;q=0.9'}
ALIAS = {'Los Angeles Clippers': 'LAC', 'LA Clippers': 'LAC', 'Los Angeles Lakers': 'LAL', 'Utah Jazz': 'UTAH', 'Golden State Warriors': 'GS', 'New Orleans Pelicans': 'NO', 'New York Knicks': 'NY', 'San Antonio Spurs': 'SA', 'Washington Wizards': 'WSH'}
NAME2AB = {**dict(zip(T['Équipe'], T['Abr'])), **ALIAS}
def nn(s): return re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().lower())
def fnum(s):
    m = re.search(r'(\d+(?:[.,]\d+)?)', str(s)); return float(m.group(1).replace(',', '.')) if m else None
def _get(u, **kw):
    _time.sleep(0.4); r = requests.get(u, headers=_UA, timeout=30, **kw); r.raise_for_status(); return r
def _pair(name):
    p = [x.strip() for x in re.split(r'\s+-\s+|\s+@\s+', name)]
    return (NAME2AB.get(p[0]), NAME2AB.get(p[1])) if len(p) == 2 else (None, None)
def _new(): return {'h2h': {}, 'totals': {}, 'spread': {}, 'tt': {}, 'players': {}}
def _tot(d, line, side, price):
    d.setdefault(line, [None, None])[0 if side == 'o' else 1] = float(price)
def _pl(e, name, stat, line, side, price):
    _tot(e['players'].setdefault(nn(name), {}).setdefault(stat, {}), line, side, price)
def _tt(e, ab, line, side, price):
    if ab: _tot(e['tt'].setdefault(ab, {}), line, side, price)
def _sp(e, ab, line, price):
    if ab and price: e['spread'].setdefault(ab, {})[line] = float(price)
def _team_in(txt):
    for nm in sorted(NAME2AB, key=len, reverse=True):
        if nm in txt: return NAME2AB[nm]
    return None
PCODE_UNI = {'Points marqués par le joueur': 'points', 'Rebonds du joueur': 'totalRebounds', 'Passes décisives du joueur': 'assists', 'Paniers à 3 points du joueur': '3PM',
             'Points & rebonds du joueur': 'PR', 'Points & Passes décisives du joueur': 'PA', 'Rebonds & passes décisives du joueur': 'RA', 'Points, rebonds & passes décisives du joueur': 'PRA'}
PCODE_WIN = {921: 'points', 922: 'assists', 923: 'totalRebounds', 924: '3PM', 9053: 'PRA', 9054: 'PA', 9055: 'RA', 9056: 'PR'}

def fetch_winamax():
    out = {}
    def st(u):
        h = _get(u).text; i = h.index('PRELOADED_STATE'); j = h.index('{', i)
        return json.JSONDecoder().raw_decode(h[j:])[0]
    for m in st('https://www.winamax.fr/paris-sportifs/sports/2/15/177').get('matches', {}).values():
        a, b = _pair(m.get('title', ''))
        if not a or not b: continue
        try: s = st(f"https://www.winamax.fr/paris-sportifs/match/{m['matchId']}")
        except Exception as ex:
            print('winamax match', ex); continue
        e = _new()
        for bt in s.get('bets', {}).values():
            mid = bt.get('marketId'); title = bt.get('betTitle', ''); sv = bt.get('specialBetValue') or ''
            outs = [(s['outcomes'][str(o)]['label'], s['odds'].get(str(o))) for o in bt.get('outcomes', []) if str(o) in s['outcomes']]
            if mid == 219:
                for lab, pr in outs:
                    ab = NAME2AB.get(lab)
                    if ab and pr: e['h2h'][ab] = float(pr)
            elif mid == 223:
                for lab, pr in outs:
                    mt = re.search(r'([+-]\d+(?:[.,]\d+)?)\s*$', lab)
                    if mt: _sp(e, _team_in(lab), float(mt.group(1).replace(',', '.')), pr)
            elif mid in (225, 227, 228) or mid in PCODE_WIN:
                mt = re.search(r'total=([\d.]+)', sv)
                if not mt: continue
                line = float(mt.group(1))
                for lab, pr in outs:
                    if not pr: continue
                    side = 'o' if lab.startswith('Plus') else ('u' if lab.startswith('Moins') else None)
                    if not side: continue
                    if mid == 225: _tot(e['totals'], line, side, pr)
                    elif mid in (227, 228): _tt(e, _team_in(title), line, side, pr)
                    else: _pl(e, title.rsplit(' - ', 1)[-1], PCODE_WIN[mid], line, side, pr)
        out[frozenset((a, b))] = e
    return out

def fetch_unibet():
    out = {}
    B = 'https://eu-offering-api.kambicdn.com/offering/v2018/ub/'
    q = '?lang=fr_FR&market=FR'
    for ev in _get(B + 'listView/basketball/nba.json' + q).json().get('events', []):
        e0 = ev['event']; a, b = NAME2AB.get(e0.get('awayName')), NAME2AB.get(e0.get('homeName'))
        if not a or not b: continue
        try: offers = _get(B + f"betoffer/event/{e0['id']}.json" + q).json().get('betOffers', [])
        except Exception as ex:
            print('unibet match', ex); continue
        e = _new()
        for bo in offers:
            lab = bo['criterion']['label']; base = lab.replace(' - Prolongations incluses', '')
            if lab.startswith('Cotes du match') and bo['betOfferType']['name'] == 'Match':
                for o in bo['outcomes']:
                    ab = NAME2AB.get(o.get('participant') or o.get('label'))
                    if ab and o.get('odds'): e['h2h'][ab] = o['odds'] / 1000
            elif lab == 'Handicap - Prolongations incluses':
                for o in bo['outcomes']:
                    if o.get('odds') and o.get('line') is not None: _sp(e, NAME2AB.get(o.get('participant') or o.get('label')), o['line'] / 1000, o['odds'] / 1000)
            elif lab == 'Total de points - Prolongations incluses' or base in PCODE_UNI or base.startswith('Nombre total de points de '):
                for o in bo['outcomes']:
                    if not o.get('odds') or o.get('line') is None: continue
                    side = 'o' if o['label'] == 'Plus de' else ('u' if o['label'] == 'Moins de' else None)
                    if not side: continue
                    ln, pr = o['line'] / 1000, o['odds'] / 1000
                    if base in PCODE_UNI: _pl(e, o.get('participant', ''), PCODE_UNI[base], ln, side, pr)
                    elif base.startswith('Nombre total de points de '): _tt(e, NAME2AB.get(base.replace('Nombre total de points de ', '')), ln, side, pr)
                    else: _tot(e['totals'], ln, side, pr)
        out[frozenset((a, b))] = e
    return out

def fetch_betclic():
    out = {}
    RX = r'<script id="ng-state" type="application/json">(.*?)</script>'
    ml = []
    def w(o):
        if isinstance(o, dict):
            if 'matchId' in o and 'name' in o and 'contestants' in o: ml.append(o)
            else:
                for v in o.values(): w(v)
        elif isinstance(o, list):
            for v in o: w(v)
    w(json.loads(re.search(RX, _get('https://www.betclic.fr/basket-s4/nba-c13').text, re.S).group(1)))
    seen = set()
    for m in ml:
        if m['matchId'] in seen: continue
        seen.add(m['matchId']); a, b = _pair(m['name'])
        if not a or not b: continue
        try: st = json.loads(re.search(RX, _get(f"https://www.betclic.fr/basket-s4/nba-c13/x-m{m['matchId']}").text, re.S).group(1))
        except Exception as ex:
            print('betclic match', ex); continue
        e = _new(); mk = []
        def w2(o):
            if isinstance(o, dict):
                if 'selectionMatrix' in o and o.get('name'): mk.append(o)
                for v in o.values(): w2(v)
            elif isinstance(o, list):
                for v in o: w2(v)
        w2(st)
        for mm in mk:
            nm = mm['name']
            sels = [s['selectionOneof']['selection'] for row in mm['selectionMatrix'] for s in row['selections'] if s.get('selectionOneof', {}).get('oneofKind') == 'selection']
            for s in sels:
                if not s.get('odds') or s.get('status', 1) != 1: continue
                n = s['name']
                if nm == 'Vainqueur du match' or (nm == 'Vainqueur' and not e['h2h']):
                    ab = NAME2AB.get(n)
                    if ab: e['h2h'][ab] = float(s['odds'])
                elif nm == 'Nombre total de points':
                    mt = re.match(r'([+-]) de ([\d,]+)', n)
                    if mt: _tot(e['totals'], fnum(mt.group(2)), 'o' if mt.group(1) == '+' else 'u', s['odds'])
                elif nm.startswith('Nombre total de points - '):
                    mt = re.match(r'([+-]) de ([\d,]+)', n)
                    if mt: _tt(e, NAME2AB.get(nm.split(' - ', 1)[1]), fnum(mt.group(2)), 'o' if mt.group(1) == '+' else 'u', s['odds'])
                elif nm in ('Nombre de points du joueur (+/-)', 'Performance (points + rebonds + passes) du joueur (+/-)'):
                    mt = re.match(r'(.+?) ([+-]) de ([\d,]+)$', n)
                    if mt: _pl(e, mt.group(1), 'points' if nm.startswith('Nombre') else 'PRA', fnum(mt.group(3)), 'o' if mt.group(2) == '+' else 'u', s['odds'])
        if not e['h2h']:
            for s_ in ((m.get('market') or {}).get('mainSelections') or []):
                ab = NAME2AB.get(s_.get('name'))
                if ab and s_.get('odds'): e['h2h'][ab] = float(s_['odds'])
        out[frozenset((a, b))] = e
    return out

OD = {}
for bname, fn in (('Winamax', fetch_winamax), ('Betclic', fetch_betclic), ('Unibet', fetch_unibet)):
    try:
        res = fn()
        for k, e in res.items(): OD.setdefault(k, {})[bname] = e
        print('cotes', bname, len(res), 'matchs')
    except Exception as ex:
        print('cotes', bname, 'indisponibles :', repr(ex)[:150])
def consensus(vals):
    vals = sorted(vals); return vals[len(vals) // 2] if vals else None
def book_line_tt(a, h, ab):
    return consensus([ln for e in OD.get(frozenset((a, h)), {}).values() for ln in (e['tt'].get(ab) or {})])
def book_line_pl(a, h, name, code):
    return consensus([ln for e in OD.get(frozenset((a, h)), {}).values() for ln in ((e['players'].get(nn(name)) or {}).get(code) or {})])

# ---------- Modèle de picks ----------
def recent_outs(ab):
    """Absents dont le dernier match date de moins de 8 jours (absence encore peu intégrée aux moyennes)."""
    m = M[(M['Équipe'] == ab) & (M.Joueur.isin(out_set)) & (M['general.avgMinutes'] >= 20)]
    m = m[m['Dernier match'].notna() & (m['Dernier match'] >= us_day - dt.timedelta(days=8))]
    return m

# ---------- Probabilités ----------
from math import erf, sqrt
def Phi(x): return 0.5 * (1 + erf(x / sqrt(2)))
SD_M, SD_T = 12.5, 18.0
def pct(x): return int(round(100 * x))
def S(label, val, p=None, tone='', sub=''):
    return {'l': label, 'v': val, 'p': p, 't': tone, 's': sub}
def tform(ab, n=10):
    r = RES.get(ab, [])[:n]
    if not r: return None
    w = sum(1 for x in r if x['w'])
    pf = sum(x['pf'] for x in r) / len(r); pa = sum(x['pa'] for x in r) / len(r)
    return {'n': len(r), 'w': w, 'wp': w / len(r), 'pf': pf, 'pa': pa, 'tot': pf + pa}
def rec_pct(s):
    try:
        w, l = [int(v) for v in str(s).split('-')[:2]]
        return w, l, w / (w + l)
    except Exception:
        return None
def imp(ml): return 100 / (ml + 100) if ml > 0 else -ml / (-ml + 100)

GST = {}
CODES = {'points': (12, 'points'), 'totalRebounds': (4, 'rebonds'), 'assists': (3, 'passes'), '3PM': (1.5, 'paniers à 3 pts'),
         'PR': (18, 'pts+reb'), 'PA': (17, 'pts+passes'), 'RA': (8, 'reb+passes'), 'PRA': (22, 'pts+reb+passes')}
def sser(gl, code):
    if code == 'PR': return gl['points'] + gl['totalRebounds']
    if code == 'PA': return gl['points'] + gl['assists']
    if code == 'RA': return gl['totalRebounds'] + gl['assists']
    if code == 'PRA': return gl['points'] + gl['totalRebounds'] + gl['assists']
    return gl[code]
def mov(ab, n=10):
    r = RES.get(ab, [])[:n]
    return sum(x['pf'] - x['pa'] for x in r) / len(r) if r else 0.0
def extra_tiles(a, h, g, oa, oh):
    ta, th = Tx.loc[a], Tx.loc[h]; out = []
    out.append(S('Marge moyenne (10 derniers)', f'{mov(a):+.1f} / {mov(h):+.1f}', None, '', f'{a} / {h}'))
    out.append(S('Points marqués (saison)', f"{ta['Pts marqués']:.1f} / {th['Pts marqués']:.1f}", None, '', f'{a} / {h}'))
    out.append(S('Points encaissés (saison)', f"{ta['Pts encaissés']:.1f} / {th['Pts encaissés']:.1f}", None, '', f'{a} / {h}'))
    b2 = [x for x, b in ((a, g['B2B ext.']), (h, g['B2B dom.'])) if b]
    out.append(S('Repos', ', '.join(b2) + ' en back-to-back' if b2 else 'Aucun back-to-back', None, 'b' if b2 else '', 'a joué hier' if b2 else ''))
    ab_ = list(oa.Joueur) + list(oh.Joueur)
    out.append(S('Absents récents (titulaires)', str(len(ab_)), None, 'b' if ab_ else '', ', '.join(ab_)))
    hh = [x for x in RES.get(h, []) if x['opp'] == a]
    if hh: out.append(S('Confrontations cette saison', f"{h} {sum(1 for x in hh if x['w'])}-{sum(1 for x in hh if not x['w'])}", None, '', f"écart moyen {sum(x['pf'] - x['pa'] for x in hh) / len(hh):+.1f} pour {h}"))
    return out

picks, gtab = [], []
for _, g in G.iterrows():
    a, h = g['Ext.'], g['Dom.']; ta, th = Tx.loc[a], Tx.loc[h]
    da, dh = ta['Pts marqués'] - ta['Pts encaissés'], th['Pts marqués'] - th['Pts encaissés']
    oa, oh = recent_outs(a), recent_outs(h)
    adj = float(np.clip(0.2 * (oa['offensive.avgPoints'].sum() - oh['offensive.avgPoints'].sum()), -5, 5))
    margin = (dh - da) / 2 + 2.5 + 1.5 * g['B2B ext.'] - 1.5 * g['B2B dom.'] + adj
    total = (ta['Pts marqués'] + th['Pts encaissés']) / 2 + (th['Pts marqués'] + ta['Pts encaissés']) / 2 - 1.0 * (g['B2B ext.'] + g['B2B dom.']) - min(0.1 * (oa['offensive.avgPoints'].sum() + oh['offensive.avgPoints'].sum()), 3)
    match = f'{a} @ {h}'
    od = ODDS.get(match, {})
    pdom = pct(Phi(margin / SD_M))
    gtab.append({'Match': match, 'Écart prévu (dom.)': round(margin, 1), 'Total prévu': round(total, 1), 'Absents récents ext.': ', '.join(oa.Joueur), 'Absents récents dom.': ', '.join(oh.Joueur),
                 'p_dom': pdom, 'ml_ext': od.get('mla'), 'ml_dom': od.get('mlh')})
    fav, dog = (h, a) if margin > 0 else (a, h)
    EX = extra_tiles(a, h, g, oa, oh)
    # --- fiche du match : stats clés ---
    fa, fh = tform(a), tform(h)
    def _ft(ab, f_): return S(f'Forme {ab} (10 derniers)', f"{f_['w']}-{f_['n'] - f_['w']}", pct(f_['wp']), '', f"{f_['pf']:.1f} marqués · {f_['pa']:.1f} encaissés") if f_ else S(f'Forme {ab}', 'n/d')
    def _top(ab):
        t_ = M[M['Équipe'] == ab].nlargest(1, 'offensive.avgPoints')
        return f"{t_.iloc[0]['Joueur']} {t_.iloc[0]['offensive.avgPoints']:.1f}" if len(t_) else 'n/d'
    ra_, rh_ = rec_pct(ta.Extérieur), rec_pct(th.Domicile)
    GST[match] = [S(f'Probabilité de victoire {fav}', f'{max(pdom, 100 - pdom)}%', max(pdom, 100 - pdom), '', 'modèle'),
                  S('Écart prévu (modèle)', f'{fav} +{abs(margin):.1f}', None, '', f"ligne bookmaker : {g['Handicap bookmaker'] or 'n/d'}"),
                  S('Total prévu vs ligne', f"{total:.1f} vs {g['Total bookmaker'] or 'n/d'}", None, '', 'points du match'),
                  _ft(a, fa), _ft(h, fh),
                  S(f'Bilan {a} à l extérieur', f'{ra_[0]}-{ra_[1]}' if ra_ else 'n/d', pct(ra_[2]) if ra_ else None),
                  S(f'Bilan {h} à domicile', f'{rh_[0]}-{rh_[1]}' if rh_ else 'n/d', pct(rh_[2]) if rh_ else None),
                  S('Écart de points moyen (saison)', f'{da:+.1f} / {dh:+.1f}', None, '', f'{a} / {h}'),
                  S('Meilleur marqueur', f'{_top(a)}', None, '', f'{a} · {h} : {_top(h)}')] + EX
    if abs(margin) >= 3.5:
        tf = Tx.loc[fav]; isH = fav == h
        why = f"Écart prévu {abs(margin):.1f} pts. {fav} {tf.V}-{tf.D} ({'à domicile ' + tf.Domicile if isH else 'à l extérieur ' + tf.Extérieur}), 10 derniers {tf['10 derniers']}, série {tf['Série']}. {dog} : 10 derniers {Tx.loc[dog]['10 derniers']}."
        if g['B2B ext.'] or g['B2B dom.']:
            why += ' Fatigue : ' + ', '.join([x for x, b in ((a, g['B2B ext.']), (h, g['B2B dom.'])) if b]) + ' a joué hier.'
        if len(oa) + len(oh):
            why += ' Absents : ' + ', '.join(list(oa.Joueur) + list(oh.Joueur)) + '.'
        pw = Phi(abs(margin) / SD_M)
        tiles = [S('Probabilité de victoire (modèle)', f'{pct(pw)}%', pct(pw))]
        pm = None
        if od.get('mlh') is not None and od.get('mla') is not None:
            ih, ia = imp(od['mlh']), imp(od['mla']); pm = (ih if isH else ia) / (ih + ia)
            tiles.append(S('Probabilité implicite bookmaker', f'{pct(pm)}%', pct(pm), 'n', f"cote {(od['mlh'] if isH else od['mla']):+d}"))
            e = pw - pm
            tiles.append(S('Value (modèle moins bookmaker)', f'{e * 100:+.1f} pts', None, 'g' if e > 0.02 else ('b' if e < -0.02 else 'n')))
        hs = od.get('hs')
        if hs is not None:
            pc = Phi((margin + hs) / SD_M) if isH else 1 - Phi((margin + hs) / SD_M)
            lf = hs if isH else -hs
            tiles.append(S(f'Probabilité de couvrir {lf:+g}', f'{pct(pc)}%', pct(pc), '', f'écart prévu {abs(margin):.1f} vs ligne {abs(lf):.1f}'))
        ff, fd = tform(fav), tform(dog)
        if ff: tiles.append(S(f'Forme {fav} (10 derniers)', f"{ff['w']}-{ff['n'] - ff['w']}", pct(ff['wp']), '', f"{ff['pf']:.1f} marqués · {ff['pa']:.1f} encaissés"))
        if fd: tiles.append(S(f'Forme {dog} (10 derniers)', f"{fd['w']}-{fd['n'] - fd['w']}", pct(fd['wp']), 'g' if fd['wp'] <= .4 else ('b' if fd['wp'] >= .6 else 'n'), f"{fd['pf']:.1f} marqués · {fd['pa']:.1f} encaissés"))
        rv = rec_pct(tf.Domicile if isH else tf.Extérieur)
        if rv: tiles.append(S(f"Bilan {fav} {'à domicile' if isH else 'à l extérieur'}", f'{rv[0]}-{rv[1]}', pct(rv[2])))
        nf, nd = tf['Pts marqués'] - tf['Pts encaissés'], Tx.loc[dog]['Pts marqués'] - Tx.loc[dog]['Pts encaissés']
        tiles.append(S('Écart de points moyen (saison)', f'{nf:+.1f} vs {nd:+.1f}', None, 'g' if nf > nd else 'b', f'{fav} contre {dog}'))
        tiles += [t_ for t_ in EX if not t_['l'].startswith('Confrontations') or True]
        picks.append({'Type': 'Vainqueur', 'Match': match, 'Pick': f'{fav} gagne', 'Confiance': 'Élevée' if abs(margin) >= 7 else 'Moyenne', 'Pourquoi': why,
                      'Proba': pct(pw), 'Edge': round((pw - pm) * 100, 1) if pm is not None else None, 'Stats': tiles, 'Meta': {'k': 'w', 'team': fav, 'a': a, 'h': h}})
    hs = od.get('hs')
    if hs is not None:
        pch = Phi((margin + hs) / SD_M)
        tm, lf, pp = (h, hs, pch) if pch >= 0.5 else (a, -hs, 1 - pch)
        mt = margin if tm == h else -margin; opp_ = a if tm == h else h
        if pp >= 0.56:
            tiles = [S(f'Probabilité de couvrir {lf:+g}', f'{pct(pp)}%', pct(pp)),
                     S('Marge prévue vs ligne', f'{mt:+.1f} vs {-lf:+.1f}', None, 'g', f'coussin {mt + lf:+.1f} pts'),
                     S('Value vs cote -110 (52,4 %)', f'{(pp - 0.524) * 100:+.1f} pts', None, 'g' if pp > 0.55 else 'n'),
                     S(f'Marge {tm} (10 derniers)', f'{mov(tm):+.1f}', None, 'g' if mov(tm) + lf > 0 else 'b', f'contre ligne {lf:+g}'),
                     S(f'Marge {opp_} (10 derniers)', f'{mov(opp_):+.1f}', None, 'g' if mov(opp_) < mov(tm) else 'n'),
                     _ft(tm, tform(tm)), _ft(opp_, tform(opp_))] + EX
            picks.append({'Type': 'Handicap', 'Match': match, 'Pick': f'{tm} {lf:+g} (handicap)', 'Confiance': 'Moyenne' if pp >= 0.62 else 'Faible',
                          'Pourquoi': f'Marge prévue {mt:+.1f} pts pour {tm}, ligne {lf:+g} (coussin {mt + lf:+.1f}). Marge moyenne 10 derniers : {tm} {mov(tm):+.1f}, {opp_} {mov(opp_):+.1f}.',
                          'Proba': pct(pp), 'Edge': round((pp - 0.524) * 100, 1), 'Stats': tiles, 'Meta': {'k': 's', 'team': tm, 'line': float(lf), 'a': a, 'h': h}})
    line = g['Total bookmaker']
    if line:
        diff = total - line
        if abs(diff) >= 2.5:
            over = diff > 0; side = 'Plus' if over else 'Moins'
            po = Phi(diff / SD_T); pp = po if over else 1 - po
            tiles = [S(f'Probabilité {side.lower()} de {line}', f'{pct(pp)}%', pct(pp)),
                     S('Total prévu vs ligne', f'{total:.1f} vs {line}', None, 'g', f'écart {diff:+.1f} pts'),
                     S('Value vs cote -110 (52,4 %)', f'{(pp - 0.524) * 100:+.1f} pts', None, 'g' if pp > 0.55 else 'n')]
            for ab in (a, h):
                r = RES.get(ab, [])[:10]
                if r:
                    k = sum(1 for x in r if ((x['pf'] + x['pa']) > line) == over)
                    tiles.append(S(f'{ab} : matchs {side.lower()} la ligne (10 derniers)', f'{k}/{len(r)}', pct(k / len(r))))
                    tiles.append(S(f'{ab} : total moyen (10 derniers)', f"{sum(x['pf'] + x['pa'] for x in r) / len(r):.1f}", None, '', f"{sum(x['pf'] for x in r) / len(r):.1f} marqués"))
            tiles.append(S('Attaques de la saison', f"{ta['Pts marqués']:.1f} + {th['Pts marqués']:.1f}", None, '', f'{a} + {h} (points marqués par match)'))
            tiles += EX
            picks.append({'Type': 'Total du match', 'Match': match, 'Pick': f"{side} de {line} pts", 'Confiance': 'Moyenne' if abs(diff) >= 4 else 'Faible',
                          'Pourquoi': f'Total prévu {total:.1f} contre {line} chez le bookmaker (écart {diff:+.1f}).' + (' Équipe(s) en back-to-back.' if g['B2B ext.'] or g['B2B dom.'] else ''),
                          'Proba': pct(pp), 'Edge': round((pp - 0.524) * 100, 1), 'Stats': tiles, 'Meta': {'k': 't', 'a': a, 'h': h, 'line': float(line), 'over': bool(over)}})
    for ab, opp_, isH in ((a, h, False), (h, a, True)):
        ln = book_line_tt(a, h, ab)
        if ln is None: continue
        proj = (total + margin) / 2 if isH else (total - margin) / 2
        diff = proj - ln
        if abs(diff) < 2.5: continue
        over = diff > 0; side = 'Plus' if over else 'Moins'
        po = Phi(diff / 12.0); pp = po if over else 1 - po
        r = RES.get(ab, [])[:10]; ro = RES.get(opp_, [])[:10]
        k10 = sum(1 for x in r if (x['pf'] > ln) == over)
        rh_ = [x['pf'] for x in RES.get(ab, []) if x['h'] == isH]
        tiles = [S(f'Probabilité {side.lower()} de {ln:g} pts', f'{pct(pp)}%', pct(pp)),
                 S(f'Points prévus {ab} vs ligne', f'{proj:.1f} vs {ln:g}', None, 'g', f'écart {diff:+.1f}'),
                 S(f'{ab} : matchs {side.lower()} la ligne (10 derniers)', f'{k10}/{len(r)}' if r else 'n/d', pct(k10 / len(r)) if r else None),
                 S(f'{ab} : points marqués (10 derniers)', f"{sum(x['pf'] for x in r) / len(r):.1f}" if r else 'n/d', None, 'g' if r and (sum(x['pf'] for x in r) / len(r) > ln) == over else 'b'),
                 S(f"{ab} : points marqués {'à domicile' if isH else 'à l extérieur'}", f'{sum(rh_) / len(rh_):.1f}' if rh_ else 'n/d', None, '', f'{len(rh_)} matchs'),
                 S(f'{ab} : points marqués (saison)', f"{Tx.loc[ab]['Pts marqués']:.1f}"),
                 S(f'{opp_} : points encaissés (saison)', f"{Tx.loc[opp_]['Pts encaissés']:.1f}"),
                 S(f'{opp_} : points encaissés (10 derniers)', f"{sum(x['pa'] for x in ro) / len(ro):.1f}" if ro else 'n/d')] + EX
        picks.append({'Type': 'Total équipe', 'Match': match, 'Pick': f'{ab} : {side.lower()} de {ln:g} pts', 'Confiance': 'Moyenne' if abs(diff) >= 4 else 'Faible',
                      'Pourquoi': f'{ab} prévu à {proj:.1f} pts contre une ligne de {ln:g} (écart {diff:+.1f}). {ab} a marqué {k10}/{len(r)} {side.lower()} la ligne sur ses 10 derniers matchs.',
                      'Proba': pct(pp), 'Edge': round((pp - 0.524) * 100, 1), 'Stats': tiles, 'Meta': {'k': 'tt', 'team': ab, 'line': float(ln), 'over': bool(over), 'a': a, 'h': h}})
    for ab, opp in ((a, h), (h, a)):
        cand = M[(M['Équipe'] == ab) & (~M.Joueur.isin(out_set | dtd_set)) & (M['MIN L5'] >= 26)]
        for _, p in cand.iterrows():
            gl = GL.get(p._id)
            if gl is None or len(gl) < 8:
                continue
            bestc = None
            for code, (mn, lab) in CODES.items():
                full = sser(gl, code); ser = full.dropna()
                if len(ser) < 8: continue
                avg = float(ser.mean())
                if avg < mn: continue
                real = book_line_pl(a, h, p.Joueur, code)
                ref = real if real is not None else (math.floor(avg) + 0.5 if avg - math.floor(avg) >= 0.5 else math.floor(avg) - 0.5)
                l10 = ser.head(10); l5 = ser.head(5); l5m = float(l5.mean())
                for over in (True, False):
                    cmp_ = (lambda s_: s_ > ref) if over else (lambda s_: s_ < ref)
                    hit = int(cmp_(l10).sum())
                    if hit < 7 or (over and l5m <= avg) or ((not over) and l5m >= avg): continue
                    h5 = int(cmp_(l5).sum()); hsn = float(cmp_(ser).mean())
                    raw = 0.5 * hit / 10 + 0.3 * hsn + 0.2 * h5 / 5
                    pest = float(np.clip(0.5 + (raw - 0.5) * 0.65, 0.05, 0.9))
                    sc = hit + abs(l5m - ref) / max(ref, 1) + (0.5 if real is not None else 0)
                    if bestc is not None and sc <= bestc['_score']: continue
                    vs = full[gl.opp == opp].dropna().tolist()
                    sd = 'plus' if over else 'moins'
                    good = lambda v_: (v_ > ref) if over else (v_ < ref)
                    tiles = [S('Probabilité estimée', f'{pct(pest)}%', pct(pest), '', 'mélange 10 derniers, 5 derniers et saison, prudence appliquée'),
                             S('Réussite 10 derniers', f'{hit}/10', hit * 10), S('Réussite 5 derniers', f'{h5}/5', h5 * 20),
                             S('Réussite sur la saison', f'{int(cmp_(ser).sum())}/{len(ser)}', pct(hsn)),
                             S(f'Moyenne saison vs ligne {ref:g}', f'{avg:.1f}', None, 'g' if good(avg) else 'b', f'ligne {"bookmaker" if real is not None else "de référence"} {ref:g}'),
                             S('Moyenne 5 derniers', f'{l5m:.1f}', None, 'g' if good(l5m) else 'b'),
                             S('Moyenne 10 derniers', f'{l10.mean():.1f}', None, 'g' if good(l10.mean()) else 'b', f'médiane {l10.median():.1f}'),
                             S('Min / max (10 derniers)', f'{l10.min():.0f} / {l10.max():.0f}'),
                             S('Minutes (5 derniers)', f"{gl.head(5)['minutes'].mean():.1f}"),
                             S('Marge vs seuil de rentabilité (52,4 %)', f'{(pest - 0.524) * 100:+.1f} pts', None, 'g' if pest > 0.55 else 'n'),
                             S('Ligne utilisée', f'{ref:g}', None, 'g' if real is not None else 'n', 'consensus Winamax / Betclic / Unibet' if real is not None else 'moyenne arrondie : vérifie la ligne réelle')]
                    if vs: tiles.append(S(f'Contre {opp} cette saison', f"{sum(1 for v in vs if good(v))}/{len(vs)}", pct(sum(1 for v in vs if good(v)) / len(vs)), '', ', '.join(str(int(v)) for v in vs)))
                    bestc = {'Type': 'Stat joueur', 'Match': match, 'Pick': f"{p.Joueur} {sd} de {ref:g} {lab}",
                             'Confiance': 'Élevée' if hit >= 8 and ((l5m >= ref * 1.15) if over else (l5m <= ref * 0.85)) else 'Moyenne',
                             'Pourquoi': f"{'Au-dessus' if over else 'En dessous'} de {ref:g} sur {hit} des 10 derniers matchs. Moyenne saison {avg:.1f}, 5 derniers {l5m:.1f}." + (f" Contre {opp} cette saison : {', '.join(str(int(v)) for v in vs)}." if vs else '') + ('' if real is not None else ' La ligne est une référence (moyenne arrondie) : vérifie la ligne réelle.'),
                             '_score': sc, 'Proba': pct(pest), 'Edge': None, 'Stats': tiles, 'Meta': {'k': 'p', 'name': p.Joueur, 'pid': str(p._id), 'col': code, 'ref': float(ref), 'over': bool(over), 'a': a, 'h': h}}
            if bestc: picks.append(bestc)
PK = pd.DataFrame(picks)
if len(PK): PK = PK[PK.Stats.map(len) >= 6].reset_index(drop=True)

def _near(d, want):
    if not d: return None
    ln = min(d, key=lambda x: abs(x - want)); return ln, d[ln]
COTES, EVS = [], []
for i, r in PK.iterrows() if len(PK) else []:
    m = r.Meta; lst = []
    for bname, e in OD.get(frozenset((m['a'], m['h'])), {}).items():
        k = m['k']
        if k == 'w' and e['h2h'].get(m['team']): lst.append({'b': bname, 'o': e['h2h'][m['team']], 'pt': None})
        elif k == 't':
            nr = _near(e['totals'], m['line'])
            if nr and nr[1][0 if m['over'] else 1]: lst.append({'b': bname, 'o': nr[1][0 if m['over'] else 1], 'pt': nr[0]})
        elif k == 's':
            nr = _near(e['spread'].get(m['team']), m['line'])
            if nr: lst.append({'b': bname, 'o': nr[1], 'pt': nr[0]})
        elif k == 'tt':
            nr = _near(e['tt'].get(m['team']), m['line'])
            if nr and nr[1][0 if m['over'] else 1]: lst.append({'b': bname, 'o': nr[1][0 if m['over'] else 1], 'pt': nr[0]})
        elif k == 'p':
            pe = e['players'].get(nn(m['name']), {}).get(m['col'])
            nr = _near(pe, m['ref']) if pe else None
            ix = 0 if m.get('over', True) else 1
            if nr and nr[1][ix]: lst.append({'b': bname, 'o': nr[1][ix], 'pt': nr[0]})
    ev_ = None
    if lst:
        want = m.get('line') if m['k'] in ('t', 's', 'tt') else (m['ref'] if m['k'] == 'p' else None)
        ok_ = [x for x in lst if x['pt'] is None or want is None or abs(x['pt'] - want) < 0.01]
        best = max(x['o'] for x in (ok_ or lst))
        r.Stats.insert(1, S('Meilleure cote (Winamax, Betclic, Unibet)', f'{best:.2f}', None, '', max(ok_ or lst, key=lambda x: x['o'])['b'] + ('' if ok_ else ' (ligne différente, EV non comparable)')))
        if ok_:
            ev_ = r.Proba / 100 * best - 1
            r.Stats.insert(2, S('Gain espéré (proba modèle x meilleure cote)', f'{ev_ * 100:+.1f} %', None, 'g' if ev_ > 0.03 else ('b' if ev_ < 0 else 'n'), 'pour 1 euro misé, selon le modèle'))
            r.Stats.insert(3, S('Probabilité implicite de la meilleure cote', f'{100 / best:.0f}%', int(round(100 / best))))
    COTES.append(lst or None); EVS.append(None if ev_ is None else round(ev_, 3))
if len(PK):
    PK['Cotes'] = pd.Series(COTES, index=PK.index, dtype=object); PK['EV'] = pd.Series(EVS, index=PK.index, dtype=object)
    PK['Score'] = [r.Proba + {'Élevée': 8, 'Moyenne': 4}.get(r.Confiance, 0) + min(max(r.Edge or 0, 0), 6) * 0.5 + (min(max(r.EV, 0), 0.2) * 25 if r.EV is not None else 0) for r in PK.itertuples()]
    PKALL = PK.copy()
    def _ident(typ, match, m):
        m = m or {}
        return (match, typ, m.get('k'), m.get('team'), m.get('name'), m.get('col'), m.get('over'))
    FROZEN = None
    if os.environ.get('ODDS_ONLY') == '1':
        try:
            _h0 = json.load(open(os.path.join(ROOT, 'docs', 'history.json'), encoding='utf-8'))
            _e0 = [e for e in _h0 if e['day'] == us_day.isoformat()]
            if _e0 and _e0[0]['picks']:
                FROZEN = {_ident(p['Type'], p['Match'], p['Meta']) for p in _e0[0]['picks']}
        except Exception:
            FROZEN = None
        print('mode cotes seules :', 'picks du matin conservés (%d)' % len(FROZEN) if FROZEN else 'pas de picks du matin, calcul complet')
    eq = PK[PK.Type != 'Stat joueur'].sort_values('Score', ascending=False)
    cnt, keep = {}, []
    if FROZEN:
        keep = [ix for ix, r in PK.sort_values('Score', ascending=False).iterrows() if _ident(r.Type, r.Match, r.Meta) in FROZEN]
        eq = eq.iloc[0:0]; 
    for ix, r in eq.iterrows():
        if cnt.get(r.Match, 0) >= 2: continue
        cnt[r.Match] = cnt.get(r.Match, 0) + 1; keep.append(ix)
        if len(keep) == 5: break
    jo = PK[PK.Type == 'Stat joueur'].sort_values('Score', ascending=False)
    cnt = {}
    if FROZEN: jo = jo.iloc[0:0]
    for ix, r in jo.iterrows():
        if cnt.get(r.Match, 0) >= 4: continue
        cnt[r.Match] = cnt.get(r.Match, 0) + 1; keep.append(ix)
        if len(keep) == 15 or sum(1 for k_ in keep if PK.loc[k_, 'Type'] == 'Stat joueur') == 10: break
    PK = PK.loc[keep].drop(columns='_score', errors='ignore').reset_index(drop=True)
    _cat = lambda r: ('Moneyline' if r.Type == 'Vainqueur' else 'Points par équipe' if r.Type == 'Total équipe' else
                      {'points': 'Points joueurs', 'totalRebounds': 'Rebonds joueurs', 'assists': 'Passes joueurs'}.get((r.Meta or {}).get('col')) if r.Type == 'Stat joueur' else None)
    PKALL['Cat'] = [_cat(r) for r in PKALL.itertuples()]
    BEST = {}
    for _c in ['Moneyline', 'Points joueurs', 'Rebonds joueurs', 'Passes joueurs', 'Points par équipe']:
        BEST[_c] = PKALL[PKALL.Cat == _c].sort_values(['Proba', 'Score'], ascending=False).head(5).drop(columns=['Cat'], errors='ignore')
else:
    BEST = {}

# ---------- Historique ----------
HP = os.path.join(ROOT, 'docs', 'history.json')
try:
    HIST = json.load(open(HP, encoding='utf-8'))
except Exception:
    HIST = []
def _gd(iso):
    return dt.datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone(TZ).date()
def grade(day, p):
    d0 = dt.date.fromisoformat(day); m = p.get('Meta') or {}
    ev = [x for x in RES.get(m.get('h'), []) if x['opp'] == m.get('a') and x['h'] and d0 <= _gd(x['iso']) <= d0 + dt.timedelta(days=3)]
    if not ev: return None
    ev = ev[-1]; k = m['k']
    if k == 'w':
        won = (ev['pf'] > ev['pa']) == (m['team'] == m['h'])
        return {'r': 'W' if won else 'L', 'x': f"{m['a']} {ev['pa']:.0f} - {ev['pf']:.0f} {m['h']}"}
    if k == 't':
        tot = ev['pf'] + ev['pa']
        if tot == m['line']: return {'r': 'P', 'x': f'total {tot:.0f}'}
        return {'r': 'W' if (tot > m['line']) == m['over'] else 'L', 'x': f'total {tot:.0f} (ligne {m["line"]:g})'}
    if k == 's':
        mg = (ev['pf'] - ev['pa']) if m['team'] == m['h'] else (ev['pa'] - ev['pf'])
        v = mg + m['line']
        return {'r': 'P' if v == 0 else ('W' if v > 0 else 'L'), 'x': f"{m['a']} {ev['pa']:.0f} - {ev['pf']:.0f} {m['h']} (handicap {m['line']:+g})"}
    if k == 'tt':
        pts = ev['pf'] if m['team'] == m['h'] else ev['pa']
        if pts == m['line']: return {'r': 'P', 'x': f"{m['team']} {pts:.0f} pts"}
        return {'r': 'W' if (pts > m['line']) == m['over'] else 'L', 'x': f"{m['team']} {pts:.0f} pts (ligne {m['line']:g})"}
    if k == 'p':
        gl = GL.get(m['pid']) if m['pid'] in GL else GL.get(int(m['pid']) if m['pid'].isdigit() else m['pid'])
        if gl is None: return None
        sel = [(_gd(x) == _gd(ev['iso'])) for x in gl['date']]
        rows = sser(gl, m['col'])[sel]
        if not len(rows) or pd.isna(rows.iloc[0]): return None
        v = float(rows.iloc[0]); ov = m.get('over', True)
        return {'r': 'W' if (v > m['ref']) == ov else 'L', 'x': f"{v:.0f} (ligne {m['ref']:g})"}
    return None
for e in HIST:
    for p in e['picks']:
        if p.get('res') is None:
            try: p['res'] = grade(e['day'], p)
            except Exception: p['res'] = None
_keep_morning = bool(len(PK)) and bool(globals().get('FROZEN'))
if not _keep_morning:
  HIST = [e for e in HIST if e['day'] != us_day.isoformat()]
  HIST.append({'day': us_day.isoformat(), 'picks': [{'Type': r.Type, 'Match': r.Match, 'Pick': r.Pick, 'Confiance': r.Confiance, 'Proba': int(r.Proba), 'Meta': r.Meta, 'res': None} for r in PK.itertuples()] if len(PK) else []})
HIST = sorted(HIST, key=lambda e: e['day'])[-60:]
json.dump(HIST, open(HP, 'w', encoding='utf-8'), ensure_ascii=False)
GT = pd.DataFrame(gtab)
if len(PK):
    PKX = PK[['Type', 'Match', 'Pick', 'Confiance', 'Pourquoi']].assign(**{'Proba %': PK['Proba']})
else:
    PKX = PK


# ---------- Excel ----------
wb = xlsxwriter.Workbook(OUT)
NAVY, ORANGE = '#1D428A', '#C8102E'
hdr = {'bold': True, 'bg_color': NAVY, 'font_color': '#FFFFFF', 'border': 1, 'text_wrap': True, 'valign': 'vcenter', 'align': 'center'}
dat = {'border': 1, 'valign': 'vcenter'}
title = {'bold': True, 'font_size': 16, 'font_color': NAVY}
sub = {'italic': True, 'font_color': '#595959'}

def table(ws_name, df, r0, fmts=None, widths=None):
    n, k = df.shape
    vals = [list(df.columns)] + df.astype(object).where(pd.notna(df), '').values.tolist()
    nf = [['@'] * k] + [[(fmts or {}).get(c, 'General') for c in df.columns]] * n
    set_cell_range(wb, f"'{ws_name}'!{cell(r0, 0)}:{cell(r0 + n, k - 1)}", values=vals, styles=[[hdr] * k] + [[dat] * k] * n, number_format=nf, header_rows=1)
    ws = wb.get_worksheet_by_name(ws_name)
    for i, w in enumerate(widths or [14] * k):
        ws.set_column(i, i, w)
    return ws

def head(ws_name, t, s):
    set_cell_range(wb, f"'{ws_name}'!A1:A2", values=[[t], [s]], styles=[[title], [sub]], types='str')

stamp = f"Mis à jour le {now:%d/%m/%Y à %H:%M} (heure de Budapest)" + (" : cotes seules, picks du matin conservés" if globals().get("FROZEN") else "") + ". Source : ESPN (stats, blessures, lignes DraftKings)."

# 1. Picks du jour
wb.add_worksheet('Picks du jour')
head('Picks du jour', f'Picks NBA – soirée du {us_day:%d/%m/%Y}', stamp)
if len(PK):
    ws = table('Picks du jour', PKX, 3, widths=[15, 13, 34, 11, 95, 9])
    ws.conditional_format(4, 3, 3 + len(PK), 3, {'type': 'cell', 'criteria': '==', 'value': '"Élevée"', 'format': wb.add_format({'bg_color': '#C6EFCE', 'font_color': '#006100'})})
    ws.conditional_format(4, 3, 3 + len(PK), 3, {'type': 'cell', 'criteria': '==', 'value': '"Moyenne"', 'format': wb.add_format({'bg_color': '#FFEB9C', 'font_color': '#9C5700'})})
    ws.conditional_format(4, 3, 3 + len(PK), 3, {'type': 'cell', 'criteria': '==', 'value': '"Faible"', 'format': wb.add_format({'bg_color': '#F2F2F2'})})
    r = 5 + len(PK)
else:
    set_cell_range(wb, "'Picks du jour'!A4", values=[['Aucun pick ce soir (pas de match ou aucun signal assez fort).']], types='str'); r = 6
set_cell_range(wb, f"'Picks du jour'!{cell(r, 0)}:{cell(r + 1, 0)}", values=[['Les picks sont des analyses statistiques, pas des certitudes. Compare toujours avec la ligne réelle de ton site.'], ['']], styles=[[sub]] * 2, types='str')
wb.get_worksheet_by_name('Picks du jour').freeze_panes(4, 0)

# 2. Matchs du soir
wb.add_worksheet('Matchs du soir')
head('Matchs du soir', 'Programme, lignes des bookmakers et prévisions du modèle', stamp)
if len(G):
    MG = pd.concat([G.reset_index(drop=True), GT.drop(columns='Match')], axis=1)
    MG['B2B ext.'] = MG['B2B ext.'].map({True: 'Oui', False: 'Non'}); MG['B2B dom.'] = MG['B2B dom.'].map({True: 'Oui', False: 'Non'})
    table('Matchs du soir', MG, 3, fmts={'Total bookmaker': '0.0', 'Écart prévu (dom.)': '+0.0;-0.0', 'Total prévu': '0.0'}, widths=[15, 7, 7, 16, 13, 9, 9, 14, 11, 30, 30])
    set_cell_range(wb, f"'Matchs du soir'!A{6 + len(MG)}", values=[["Écart prévu : positif = l'équipe à domicile gagne de X points. B2B = a joué la veille."]], styles=[[sub]], types='str')

if STAGE >= 2:
    # 3. Classement
    wb.add_worksheet('Classement')
    head('Classement', 'Classement par conférence', stamp)
    TT = T.copy()
    r0 = 3
    for conf in ('Est', 'Ouest'):
        c = TT[TT['Conf.'] == conf].sort_values(['V', 'D'], ascending=[False, True]).reset_index(drop=True)
        c.insert(0, 'Rang', range(1, len(c) + 1))
        c = c.drop(columns=['Conf.'])
        n = len(c)
        c['% V'] = [f'={cell(r0 + 1 + i, 3)}/({cell(r0 + 1 + i, 3)}+{cell(r0 + 1 + i, 4)})' for i in range(n)]
        c['Écart moyen'] = [f'={cell(r0 + 1 + i, 5)}-{cell(r0 + 1 + i, 6)}' for i in range(n)]
        set_cell_range(wb, f"'Classement'!{cell(r0 - 1, 0)}", values=[[f'Conférence {conf}']], styles=[[{'bold': True, 'font_size': 12, 'font_color': ORANGE}]], types='str')
        ws = table('Classement', c, r0, fmts={'% V': '0.0%', 'Pts marqués': '0.0', 'Pts encaissés': '0.0', 'Écart moyen': '+0.0;-0.0'}, widths=[6, 24, 6, 5, 5, 11, 12, 10, 10, 11, 8, 9, 11])
        ws.conditional_format(r0 + 1, 12, r0 + n, 12, {'type': '3_color_scale', 'min_color': '#F8696B', 'mid_color': '#FFFFFF', 'max_color': '#63BE7B'})
        r0 += n + 4

    # 4. Leaders
    wb.add_worksheet('Leaders')
    head('Leaders', 'Top 15 par catégorie (moyennes par match, min. 15 matchs)', stamp)
    Q = M[M['general.gamesPlayed'] >= 15]
    cats = [('Points', 'offensive.avgPoints'), ('Rebonds', 'general.avgRebounds'), ('Passes', 'offensive.avgAssists'), ('Interceptions', 'defensive.avgSteals'), ('Contres', 'defensive.avgBlocks'), ('3 pts réussis', 'offensive.avgThreePointFieldGoalsMade')]
    for j, (lab, col) in enumerate(cats):
        top = Q.nlargest(15, col)[['Joueur', 'Équipe', col]].rename(columns={col: lab}).reset_index(drop=True)
        c0 = j * 4
        vals = [['Joueur', 'Équipe', lab]] + top.values.tolist()
        set_cell_range(wb, f"'Leaders'!{cell(3, c0)}:{cell(18, c0 + 2)}", values=vals, styles=[[hdr] * 3] + [[dat] * 3] * 15, number_format=[['@'] * 3] + [['@', '@', '0.0']] * 15, header_rows=1)
        ws = wb.get_worksheet_by_name('Leaders'); ws.set_column(c0, c0, 22); ws.set_column(c0 + 1, c0 + 1, 7); ws.set_column(c0 + 2, c0 + 2, 10); ws.set_column(c0 + 3, c0 + 3, 2)

    # 5. Forme
    wb.add_worksheet('Forme')
    head('Forme', 'Joueurs en forme et en baisse (points : 5 derniers matchs vs saison, min. 25 min/match)', stamp)
    Z = M[(M['general.avgMinutes'] >= 25) & M['PTS L5'].notna()].copy()
    Z['Écart'] = Z['PTS L5'] - Z['offensive.avgPoints']
    cols = ['Joueur', 'Équipe', 'offensive.avgPoints', 'PTS L5', 'Écart']
    ren = {'offensive.avgPoints': 'PTS saison', 'PTS L5': 'PTS 5 derniers'}
    for j, (lab, df) in enumerate((('En forme 🔥', Z.nlargest(15, 'Écart')), ('En baisse ❄️', Z.nsmallest(15, 'Écart')))):
        c0 = j * 6; t = df[cols].rename(columns=ren).reset_index(drop=True)
        set_cell_range(wb, f"'Forme'!{cell(2, c0)}", values=[[lab]], styles=[[{'bold': True, 'font_size': 12, 'font_color': ORANGE}]], types='str')
        vals = [list(t.columns)] + t.values.tolist()
        set_cell_range(wb, f"'Forme'!{cell(3, c0)}:{cell(3 + len(t), c0 + 4)}", values=vals, styles=[[hdr] * 5] + [[dat] * 5] * len(t), number_format=[['@'] * 5] + [['@', '@', '0.0', '0.0', '+0.0;-0.0']] * len(t), header_rows=1)
        ws = wb.get_worksheet_by_name('Forme'); ws.set_column(c0, c0, 22); ws.set_column(c0 + 1, c0 + 4, 10); ws.set_column(c0 + 5, c0 + 5, 3)

    # 6. Blessures
    wb.add_worksheet('Blessures')
    head('Blessures', 'Joueurs absents ou incertains', stamp)
    IB = I.sort_values(['Abr', 'Statut']).rename(columns={'Abr': 'Équipe'})[['Équipe', 'Joueur', 'Statut', 'Mis à jour', 'Détail']]
    IB['Statut'] = IB['Statut'].replace({'Out': 'Absent', 'Day-To-Day': 'Incertain', 'Questionable': 'Incertain', 'Doubtful': 'Douteux'})
    ws = table('Blessures', IB.reset_index(drop=True), 3, widths=[8, 24, 11, 11, 110])
    ws.autofilter(3, 0, 3 + len(IB), 4)

if STAGE >= 3:
    colmap = [('Joueur', 'Joueur'), ('Poste', 'Poste'), ('Âge', 'Âge'), ('general.gamesPlayed', 'MJ'), ('general.avgMinutes', 'MIN'), ('offensive.avgPoints', 'PTS'), ('general.avgRebounds', 'REB'), ('offensive.avgAssists', 'AST'),
              ('defensive.avgSteals', 'INT'), ('defensive.avgBlocks', 'CTR'), ('offensive.avgTurnovers', 'BP'), ('offensive.fieldGoalPct', 'TIR %'), ('offensive.threePointFieldGoalPct', '3PT %'), ('offensive.freeThrowPct', 'LF %'),
              ('offensive.avgThreePointFieldGoalsMade', '3PM'), ('PTS L5', 'PTS L5'), ('REB L5', 'REB L5'), ('AST L5', 'AST L5'), ('PTS L10', 'PTS L10'), ('REB L10', 'REB L10'), ('AST L10', 'AST L10'), ('Dernier match', 'Dernier match')]
    fm = {'MIN': '0.0', 'PTS': '0.0', 'REB': '0.0', 'AST': '0.0', 'INT': '0.0', 'CTR': '0.0', 'BP': '0.0', 'TIR %': '0.0', '3PT %': '0.0', 'LF %': '0.0', '3PM': '0.0',
          'PTS L5': '0.0', 'REB L5': '0.0', 'AST L5': '0.0', 'PTS L10': '0.0', 'REB L10': '0.0', 'AST L10': '0.0', 'Dernier match': 'dd/mm/yyyy', 'MJ': '0', 'Âge': '0'}
    W = [22, 6, 5, 5, 6, 6, 6, 6, 5, 5, 5, 7, 7, 7, 5, 7, 7, 7, 7, 7, 7, 12, 11]

    def players_df(df):
        x = df[[c for c, _ in colmap]].rename(columns=dict(colmap)).sort_values('PTS', ascending=False)
        x['_eq'] = df.loc[x.index, 'Équipe']
        x = x.reset_index(drop=True)
        x['Statut'] = x['Joueur'].map(lambda j: 'Absent' if j in out_set else ('Incertain' if j in dtd_set else ''))
        return x

    # 7. Tous les joueurs
    wb.add_worksheet('Tous les joueurs')
    head('Tous les joueurs', f'{len(M)} joueurs – moyennes par match saison 2026-27 + forme (L5/L10 = 5/10 derniers matchs)', stamp)
    A = players_df(M); A.insert(1, 'Équipe', A.pop('_eq'))
    ws = table('Tous les joueurs', A, 3, fmts=fm, widths=[22, 7] + W[1:])
    ws.autofilter(3, 0, 3 + len(A), A.shape[1] - 1); ws.freeze_panes(4, 1)

    # 8. Une feuille par équipe
    for ab in sorted(T.Abr):
        t = Tx.loc[ab]; name = ab
        wb.add_worksheet(name)
        head(name, f"{t['Équipe']} – {t.V}-{t.D}", f"Pts marqués {t['Pts marqués']:.1f} · encaissés {t['Pts encaissés']:.1f} · Dom. {t.Domicile} · Ext. {t.Extérieur} · 10 derniers {t['10 derniers']} · Série {t['Série']}")
        x = players_df(M[M['Équipe'] == ab]).drop(columns='_eq')
        ws = table(name, x, 3, fmts=fm, widths=W)
        ws.freeze_panes(4, 1)
        n = len(x)
        ws.conditional_format(4, 15, 3 + n, 15, {'type': 'formula', 'criteria': f'=AND(P5<>"",P5>F5*1.15)', 'format': wb.add_format({'bg_color': '#C6EFCE'})})
        ws.conditional_format(4, 15, 3 + n, 15, {'type': 'formula', 'criteria': f'=AND(P5<>"",P5<F5*0.85)', 'format': wb.add_format({'bg_color': '#FFC7CE'})})
        ws.conditional_format(4, 22, 3 + n, 22, {'type': 'cell', 'criteria': '==', 'value': '"Absent"', 'format': wb.add_format({'font_color': '#C00000', 'bold': True})})

    # Lexique
    wb.add_worksheet('Lexique')
    lex = [['Abréviation', 'Signification'], ['MJ', 'Matchs joués'], ['MIN', 'Minutes par match'], ['PTS / REB / AST', 'Points / rebonds / passes décisives par match'], ['INT / CTR / BP', 'Interceptions / contres / balles perdues'],
           ['TIR % / 3PT % / LF %', 'Réussite aux tirs / à 3 points / aux lancers francs'], ['3PM', 'Paniers à 3 points réussis par match'], ['L5 / L10', 'Moyenne sur les 5 / 10 derniers matchs'],
           ['B2B', 'Back-to-back : l\'équipe a joué la veille (fatigue)'], ['Écart prévu', 'Marge de victoire prévue par le modèle pour l\'équipe à domicile'],
           ['Modèle', 'Écart = (bilan pts dom. – bilan pts ext.)/2 + 2,5 pts avantage domicile ± 1,5 si B2B ± absences récentes. Pick vainqueur si écart ≥ 3,5 (élevée si ≥ 7).'],
           ['Stat joueur', 'Proposé si le joueur dépasse la ligne de référence sur au moins 7 des 10 derniers matchs et est au-dessus de sa moyenne sur les 5 derniers.']]
    set_cell_range(wb, f"'Lexique'!A1:B{len(lex)}", values=lex, styles=[[hdr] * 2] + [[dat] * 2] * (len(lex) - 1), header_rows=1, types='str')
    wb.get_worksheet_by_name('Lexique').set_column(0, 0, 22); wb.get_worksheet_by_name('Lexique').set_column(1, 1, 120)

report = valid_save(wb, OUT)
exec(open(os.path.join(ROOT,'render_html.py'),encoding='utf-8').read())
print('OK', OUT, 'stage', STAGE, '| matchs', len(G), '| picks', len(PK), '| erreurs formules', report.get('formula_results', {}).get('total_errors'))
