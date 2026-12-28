import json as _json

def _clean(df):
    return df.astype(object).where(pd.notna(df), None).to_dict('records')

_games = []
if len(G):
    _mg = pd.concat([G.reset_index(drop=True), GT.drop(columns='Match')], axis=1)
    _mg['B2B ext.'] = _mg['B2B ext.'].astype(bool); _mg['B2B dom.'] = _mg['B2B dom.'].astype(bool)
    _games = _clean(_mg)
    for _g in _games: _g['Stats'] = GST.get(f"{_g['Ext.']} @ {_g['Dom.']}", [])
_pl = M.copy()
_pl['Statut'] = _pl['Joueur'].map(lambda j: 'Absent' if j in out_set else ('Incertain' if j in dtd_set else ''))
_LG = [('Points', 'offensive.avgPoints', 1, None), ('Rebonds', 'general.avgRebounds', 1, None), ('Passes', 'offensive.avgAssists', 1, None),
       ('Interceptions', 'defensive.avgSteals', 1, None), ('Contres', 'defensive.avgBlocks', 1, None), ('Balles perdues', 'offensive.avgTurnovers', 1, None),
       ('Minutes', 'general.avgMinutes', 1, None), ('Tirs réussis', 'offensive.avgFieldGoalsMade', 1, None), ('Tirs tentés', 'offensive.avgFieldGoalsAttempted', 1, None),
       ('Tirs %', 'offensive.fieldGoalPct', 1, ('offensive.avgFieldGoalsAttempted', 5)), ('3 pts réussis', 'offensive.avgThreePointFieldGoalsMade', 1, None),
       ('3 pts tentés', 'offensive.avgThreePointFieldGoalsAttempted', 1, None), ('3 pts %', 'offensive.threePointFieldGoalPct', 1, ('offensive.avgThreePointFieldGoalsAttempted', 2)),
       ('LF réussis', 'offensive.avgFreeThrowsMade', 1, None), ('LF tentés', 'offensive.avgFreeThrowsAttempted', 1, None), ('LF %', 'offensive.freeThrowPct', 1, ('offensive.avgFreeThrowsAttempted', 2)),
       ('Fautes', 'general.avgFouls', 1, None), ('Double-doubles', 'general.doubleDouble', 0, None), ('Triple-doubles', 'general.tripleDouble', 0, None)]
_gmax = float(M['general.gamesPlayed'].max())
_pool = M[M['general.gamesPlayed'] >= 0.5 * _gmax]
def _lgrow(row):
    out = []
    for lab, col, dec, flt in _LG:
        v = row.get(col)
        if v is None or pd.isna(v): continue
        rk = None
        if row['general.gamesPlayed'] >= 0.5 * _gmax and (flt is None or row[flt[0]] >= flt[1]):
            pl_ = _pool if flt is None else _pool[_pool[flt[0]] >= flt[1]]
            rk = int((pl_[col] > v).sum()) + 1
            out.append([lab, round(float(v), dec), rk, len(pl_)])
        else: out.append([lab, round(float(v), dec), None, None])
    return out
_pl['lg'] = [_lgrow(r_) for _, r_ in _pl.iterrows()]
def _f(v): return None if v is None or pd.isna(v) else round(float(v), 1)
def _g10(pid_):
    gl = GL.get(pid_)
    if gl is None: return None
    return [[_gd(r_['date']).strftime('%d/%m'), r_['opp'], _f(r_['minutes']), _f(r_['points']), _f(r_['totalRebounds']), _f(r_['assists']), _f(r_['3PM'])] for _, r_ in gl.head(10).iterrows()]
_pl['g10'] = [_g10(i_) for i_ in _pl['_id']]
_pl = _pl.rename(columns={'offensive.avgPoints': 'pts', 'general.avgRebounds': 'reb', 'offensive.avgAssists': 'ast', 'general.avgMinutes': 'min',
                          'offensive.avgThreePointFieldGoalsMade': 'tpm', 'general.gamesPlayed': 'mj', 'defensive.avgSteals': 'stl', 'defensive.avgBlocks': 'blk'})
_pl = _pl[['Joueur', 'Équipe', 'Poste', 'mj', 'min', 'pts', 'reb', 'ast', 'tpm', 'stl', 'blk', 'PTS L5', 'REB L5', 'AST L5', 'PTS L10', 'Statut', 'lg', 'g10']].sort_values('pts', ascending=False)
for c in _pl.columns:
    if _pl[c].dtype.kind == 'f': _pl[c] = _pl[c].round(1)
_forme = {'hot': [], 'cold': []}
try:
    _Z = M[(M['general.avgMinutes'] >= 25) & M['PTS L5'].notna()].copy()
    _Z['diff'] = _Z['PTS L5'] - _Z['offensive.avgPoints']
    for k, d in (('hot', _Z.nlargest(15, 'diff')), ('cold', _Z.nsmallest(15, 'diff'))):
        x = d[['Joueur', 'Équipe', 'offensive.avgPoints', 'PTS L5', 'diff']].round(1)
        x.columns = ['j', 'e', 'saison', 'l5', 'diff']
        _forme[k] = _clean(x)
except Exception:
    pass

_teams = []
for ab, t in Tx.iterrows():
    r = RES.get(ab, [])
    l10 = r[:10]
    top = M[M['Équipe'] == ab].nlargest(5, 'offensive.avgPoints')
    _teams.append({'ab': ab, 'name': t['Équipe'], 'conf': t['Conf.'], 'V': int(t.V), 'D': int(t.D), 'pf': float(t['Pts marqués']), 'pa': float(t['Pts encaissés']),
                   'dom': t['Domicile'], 'ext': t['Extérieur'], 'l10': t['10 derniers'], 'serie': t['Série'],
                   'res': [{k: v for k, v in x.items() if k != 'iso'} for x in r[:15]],
                   'l10pf': round(sum(x['pf'] for x in l10) / len(l10), 1) if l10 else None, 'l10pa': round(sum(x['pa'] for x in l10) / len(l10), 1) if l10 else None,
                   'best': max((x['pf'] - x['pa'] for x in r), default=None), 'worst': min((x['pf'] - x['pa'] for x in r), default=None),
                   'inj': [{'j': i_.Joueur, 's': {'Out': 'Absent'}.get(i_.Statut, 'Incertain')} for i_ in I[I.Abr == ab].itertuples()][:8],
                   'top': [{'j': q.Joueur, 'pts': round(q._asdict()['_7'], 1) if False else None} for q in []]})
    _teams[-1]['top'] = [{'j': row['Joueur'], 'pts': round(float(row['offensive.avgPoints']), 1), 'reb': round(float(row['general.avgRebounds']), 1), 'ast': round(float(row['offensive.avgAssists']), 1)} for _, row in top.iterrows()]

_picks = []
if len(PK):
    _picks = json.loads(PK.drop(columns=['_score'], errors='ignore').to_json(orient='records', force_ascii=False))
_best = {k_: json.loads(v_.drop(columns=['_score'], errors='ignore').to_json(orient='records', force_ascii=False)) for k_, v_ in BEST.items() if len(v_)}
DATA = {'odds_ok': bool(OD), 'hist': HIST, 'day': f'{us_day:%d/%m/%Y}', 'stamp': stamp, 'picks': _picks, 'best': _best, 'games': _games, 'teams': _teams, 'forme': _forme, 'players': _clean(_pl)}
_blob = _json.dumps(DATA, ensure_ascii=False, default=str).replace('</', '<\\/')

TEMPLATE = r'''<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#0b1020"><meta name="apple-mobile-web-app-capable" content="yes">
<title>Picks NBA</title>
<style>
:root{--bg:#0b1020;--card:#151b30;--card2:#1c2440;--tx:#eef1fb;--mut:#9aa4c4;--acc:#ff7a1a;--ok:#2ee59d;--mid:#ffc83d;--lo:#7d89b0;--bad:#ff5d73}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{margin:0;background:radial-gradient(1200px 500px at 10% -10%,#26357a55,transparent),radial-gradient(900px 500px at 100% 0,#ff7a1a30,transparent),var(--bg);color:var(--tx);font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;padding-bottom:84px;min-height:100vh}
header{padding:18px 16px 4px;max-width:860px;margin:auto}
h1{margin:0;font-size:1.6rem;font-weight:800;letter-spacing:-.5px}h1 span{background:linear-gradient(90deg,var(--acc),#ff3d81);-webkit-background-clip:text;color:transparent}
.sub{color:var(--mut);font-size:.76rem;margin-top:3px}
main{max-width:860px;margin:auto;padding:8px 14px}
.chips{display:flex;gap:8px;overflow-x:auto;padding:6px 0 10px;scrollbar-width:none}.chips::-webkit-scrollbar{display:none}
.chip{border:1px solid #2b3560;background:var(--card);color:var(--tx);padding:8px 13px;border-radius:99px;font-size:.85rem;white-space:nowrap;cursor:pointer;font-weight:600}
.chip.on{background:linear-gradient(90deg,var(--acc),#ff3d81);border-color:transparent;color:#fff}
.chip.tm{border-left:4px solid var(--c)}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:4px 0 8px}
.stat{background:var(--card);border-radius:14px;padding:9px 4px;text-align:center}.stat b{display:block;font-size:1.25rem}.stat small{color:var(--mut);font-size:.68rem}
.card{background:var(--card);border-radius:16px;margin-bottom:10px;border-left:5px solid var(--c,#555);overflow:hidden;cursor:pointer;transition:transform .15s,background .15s;animation:in .35s both}
.card:active{transform:scale(.99)}.card.open{background:var(--card2)}
@keyframes in{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
.in{padding:13px 14px}.row{display:flex;justify-content:space-between;align-items:center;gap:10px}
.tag{font-size:.68rem;font-weight:700;color:var(--mut);text-transform:uppercase;letter-spacing:.6px}
.match{font-size:.82rem;color:var(--mut)}
.pick{font-size:1.1rem;font-weight:800;margin:4px 0;line-height:1.25}
.badge{font-size:.7rem;font-weight:800;padding:3px 9px;border-radius:99px;color:#0b1020;display:inline-block}
.b-Élevée{background:var(--ok)}.b-Moyenne{background:var(--mid)}.b-Faible{background:var(--lo);color:#fff}
.edge{font-size:.7rem;font-weight:700;padding:3px 8px;border-radius:99px;background:#0b1020;margin-left:6px}
.ring{--p:50;--rc:var(--ok);width:62px;height:62px;border-radius:50%;background:conic-gradient(var(--rc) calc(var(--p)*1%),#0b1020 0);display:grid;place-items:center;flex:none;position:relative}
.ring::before{content:"";position:absolute;inset:6px;background:var(--card);border-radius:50%}.open .ring::before{background:var(--card2)}
.ring b{position:relative;font-size:.98rem}.ring small{position:relative;display:block;font-size:.55rem;color:var(--mut);text-align:center;margin-top:-2px}
.ring>div{position:relative;text-align:center;line-height:1.05}
.tiles{display:none;grid-template-columns:1fr 1fr;gap:8px;margin-top:12px}.open .tiles,.tiles.show{display:grid}
.tile{background:#0b1020;border-radius:12px;padding:9px 10px}.tile small{display:block;color:var(--mut);font-size:.66rem;line-height:1.2;min-height:1.6em}
.tile b{font-size:1.08rem}.tile em{display:block;font-style:normal;color:var(--mut);font-size:.66rem;margin-top:2px}
.tile.g b{color:var(--ok)}.tile.b b{color:var(--bad)}
.meter{height:5px;border-radius:9px;background:#222b4d;overflow:hidden;margin-top:6px}.meter i{display:block;height:100%;border-radius:9px}
.why{display:none;color:#cdd4ee;font-size:.84rem;line-height:1.45;margin-top:10px}.open .why{display:block}
.more{color:var(--mut);font-size:.7rem;margin-top:8px;text-align:right}
.hero{background:linear-gradient(135deg,#27337a,#5a1f4d 60%,#ff7a1a55);border:1px solid #ffffff22;border-left:5px solid var(--c);cursor:default}
.hero .crown{font-size:.72rem;font-weight:800;letter-spacing:1px;color:#ffd36b}
.hero .pick{font-size:1.4rem}.hero .ring{width:84px;height:84px}.hero .ring::before{background:#1d1a45}.hero .ring b{font-size:1.3rem}
.hero .tile{background:#0b1020bb}
.btn{margin-top:10px;width:100%;border:0;border-radius:12px;padding:10px;background:#ffffff1a;color:#fff;font-weight:700;cursor:pointer}
.combo{background:var(--card);border:1px dashed #3a4780;border-radius:16px;padding:13px 14px;margin-bottom:12px}
.combo .l{display:flex;justify-content:space-between;font-size:.88rem;padding:5px 0;border-bottom:1px solid #222b4d}.combo .l:last-of-type{border:0}
.star{background:none;border:0;font-size:1.3rem;cursor:pointer;color:var(--mut);padding:2px 4px}.star.on{color:var(--mid)}
.game{padding:14px}.vs{display:flex;align-items:center;justify-content:space-between;font-weight:800;font-size:1.25rem}
.t{display:flex;align-items:center;gap:8px;cursor:pointer}.dot{width:12px;height:12px;border-radius:50%;background:var(--c);display:inline-block}
.gm{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}.pill{background:#0b1020;border-radius:99px;padding:5px 11px;font-size:.78rem;color:var(--mut)}.pill b{color:var(--tx)}.pill.warn{color:var(--mid)}
.pbar{display:flex;height:9px;border-radius:9px;overflow:hidden;margin-top:12px;background:#0b1020}.pbar i{display:block;height:100%}
.pl2{display:flex;justify-content:space-between;font-size:.74rem;color:var(--mut);margin-top:4px}
.tbl{background:var(--card);border-radius:16px;overflow:hidden}
.tr{display:grid;grid-template-columns:28px 1fr 56px 52px 46px;gap:6px;align-items:center;padding:10px 12px;border-bottom:1px solid #222b4d;font-size:.88rem}
.tr:last-child{border:0}.tr.h{color:var(--mut);font-size:.7rem;text-transform:uppercase}.tr .n{font-weight:700;display:flex;align-items:center;gap:8px;cursor:pointer}
.W{color:var(--ok)}.L{color:var(--bad)}
.pbar2{height:5px;border-radius:9px;background:#0b1020;margin-top:3px}.pbar2 i{display:block;height:100%;background:linear-gradient(90deg,var(--acc),#ff3d81);border-radius:9px}
.hl{font-size:1rem;font-weight:800;margin:16px 0 8px}
.fr{display:flex;align-items:center;justify-content:space-between;padding:11px 14px}.fr .d{font-weight:800;font-size:1.05rem}.fr small{color:var(--mut)}
.search{width:100%;padding:13px 16px;border-radius:14px;border:1px solid #2b3560;background:var(--card);color:var(--tx);font-size:1rem;margin-bottom:6px}
.pl{padding:11px 14px}.pn{font-weight:700}.nums{display:flex;gap:12px;font-size:.88rem}.nums span{color:var(--mut)}.nums b{color:var(--tx)}
.det{max-height:0;overflow:hidden;transition:max-height .25s;font-size:.84rem;color:#cdd4ee}.open .det{max-height:900px;margin-top:8px}.lg{display:grid;grid-template-columns:repeat(auto-fill,minmax(105px,1fr));gap:6px;margin-top:8px}.lg div{background:#0f1428;border-radius:9px;padding:6px 8px}.lg small{display:block;color:var(--mut);font-size:.68rem}.lg b{font-size:.95rem}.lg i{font-style:normal;font-size:.7rem;margin-left:5px}.lg .t1{color:var(--ok)}.lg .t2{color:#9ad}
.st{font-size:.66rem;padding:2px 7px;border-radius:9px;margin-left:6px}.st.A{background:var(--bad);color:#fff}.st.I{background:var(--mid);color:#0b1020}
.tp{cursor:default;border-left:5px solid var(--c)}.tp h2{margin:0;font-size:1.3rem}
.dots{display:flex;gap:5px;margin:10px 0}.dots i{width:22px;height:22px;border-radius:7px;display:grid;place-items:center;font-style:normal;font-size:.7rem;font-weight:800;color:#0b1020}.dots .w{background:var(--ok)}.dots .l{background:var(--bad)}
.rs{display:grid;grid-template-columns:44px 1fr 74px 30px;gap:6px;align-items:center;padding:8px 0;border-bottom:1px solid #222b4d;font-size:.86rem}.rs:last-child{border:0}
.rs .sc{font-weight:700;text-align:right}.rs .wl{font-weight:800;text-align:center;border-radius:6px;color:#0b1020}.rs .wl.w{background:var(--ok)}.rs .wl.l{background:var(--bad)}
.rs .o{cursor:pointer}
nav{position:fixed;bottom:0;left:0;right:0;background:#0e1430ee;backdrop-filter:blur(12px);display:flex;justify-content:space-around;padding:8px 4px calc(8px + env(safe-area-inset-bottom));border-top:1px solid #222b4d;z-index:9}
nav button{background:none;border:0;color:var(--mut);display:flex;flex-direction:column;align-items:center;gap:2px;font-size:.68rem;padding:4px 9px;border-radius:12px;cursor:pointer}
nav button span{font-size:1.3rem}nav button.on{color:#fff;background:#ffffff14}
.cotes{display:flex;gap:6px;margin-top:8px;flex-wrap:wrap}.ck{background:#0b1020;border-radius:10px;padding:4px 9px;font-size:.78rem;display:flex;flex-direction:column;line-height:1.15;border:1px solid #2b3560}.ck small{color:var(--mut);font-size:.62rem}.ck b{font-size:.98rem}.ck em{font-style:normal;color:var(--mut);font-size:.6rem}.ck.best{border-color:var(--ok)}.ck.best b{color:var(--ok)}.cna{color:var(--mut);font-size:.7rem;margin-top:6px}
.empty{text-align:center;color:var(--mut);padding:30px 10px}
.foot{color:var(--mut);font-size:.72rem;padding:10px 4px 20px;line-height:1.5}.foot a{color:var(--acc)}
.seg{display:flex;background:var(--card);border-radius:12px;padding:4px;margin:6px 0 12px}.seg button{flex:1;border:0;background:none;color:var(--mut);padding:9px;border-radius:9px;font-weight:700;font-size:.9rem;cursor:pointer}.seg button.on{background:var(--card2);color:#fff}
.sec{color:var(--mut);font-size:.72rem;text-transform:uppercase;letter-spacing:.6px;margin:14px 0 6px;font-weight:700}
@media(min-width:620px){.tiles{grid-template-columns:repeat(3,1fr)}}
.plk{text-decoration:underline dotted;text-underline-offset:3px;cursor:pointer}
.pm{display:none;position:fixed;inset:0;background:#000b;z-index:50;align-items:flex-end;justify-content:center}.pm.on{display:flex}
.pmi{background:var(--card2);width:100%;max-width:640px;max-height:88vh;overflow:auto;border-radius:20px 20px 0 0;padding:16px 16px 28px}
.pmx{float:right;background:#ffffff14;border:0;color:#fff;border-radius:50%;width:32px;height:32px;font-size:1rem;cursor:pointer}
.rk{background:var(--acc);color:#0b1020;font-weight:800;border-radius:7px;padding:1px 7px;margin-right:6px;font-size:.72rem}
.bk{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:8px}.bk label{display:block;color:var(--mut);font-size:.7rem;margin-bottom:3px}
.bk input,.bq input{width:100%;padding:10px;border-radius:10px;border:1px solid #2b3560;background:var(--card);color:var(--tx);font-size:1rem}
.bq{display:flex;align-items:center;gap:8px}.bq input{width:78px;text-align:center}
.bm{font-size:1.15rem;font-weight:800;text-align:right;min-width:70px}

/* ---- polish ---- */
body{font-feature-settings:"tnum";letter-spacing:.1px}
header{padding:22px 16px 6px;position:sticky;top:0;z-index:8;background:linear-gradient(#0b1020f2 70%,#0b102000);backdrop-filter:blur(6px)}
h1{font-size:1.75rem}
.card{background:linear-gradient(160deg,#1a2240,#131a32);box-shadow:0 6px 20px #0006,inset 0 1px 0 #ffffff0d;border-radius:18px;border-left-width:6px}
.card:hover{transform:translateY(-1px);box-shadow:0 10px 26px #0008,inset 0 1px 0 #ffffff14}
.card.open{background:linear-gradient(160deg,#222c52,#171f3d)}
.hero{background:linear-gradient(135deg,#2b3a8c,#6a2160 60%,#ff7a1a77);box-shadow:0 12px 34px #ff7a1a33}
.chip{transition:all .15s;background:#151b30;box-shadow:0 2px 6px #0004}.chip:hover{border-color:var(--acc)}
.chip.on{box-shadow:0 4px 14px #ff7a1a55}
.stat{background:linear-gradient(160deg,#1a2240,#131a32);box-shadow:0 4px 12px #0004}
.stat b{background:linear-gradient(90deg,#fff,#c9d2ff);-webkit-background-clip:text;color:transparent}
.tile{background:#0a0f20;border:1px solid #ffffff0a}
.hl{display:flex;align-items:center;gap:8px;font-size:1.02rem;margin:20px 0 10px;padding-bottom:6px;border-bottom:1px solid #ffffff12}
.tbl{background:linear-gradient(160deg,#1a2240,#131a32);box-shadow:0 6px 20px #0005}
.tr:hover:not(.h){background:#ffffff08}
.pbar2 i,.meter i{box-shadow:0 0 8px #ff7a1a55}
.medal{display:inline-grid;place-items:center;width:24px;height:24px;border-radius:50%;background:#0b1020;color:var(--mut);font-size:.72rem;font-weight:800;margin-right:8px;vertical-align:middle}
.medal.m1{background:linear-gradient(135deg,#ffe27a,#f5a623);color:#3a2600}.medal.m2{background:linear-gradient(135deg,#f1f3f8,#aab2c5);color:#222}.medal.m3{background:linear-gradient(135deg,#f0b27a,#b8692b);color:#2d1500}
.fr .d{font-size:1.35rem;background:linear-gradient(90deg,var(--acc),#ff3d81);-webkit-background-clip:text;color:transparent}
.fr b{font-size:1rem}
nav{border-top:1px solid #ffffff14;box-shadow:0 -8px 24px #0008;max-width:100%}
nav button{transition:all .15s}nav button.on{background:linear-gradient(135deg,#ff7a1a33,#ff3d8133);color:#fff}
.seg{box-shadow:inset 0 2px 6px #0006;background:#0e1430}.seg button.on{background:linear-gradient(90deg,var(--acc),#ff3d81);box-shadow:0 3px 10px #ff7a1a55}
.star{transition:transform .15s}.star:active{transform:scale(1.3)}
.pmi{box-shadow:0 -10px 40px #000a;background:linear-gradient(180deg,#222c52,#151b30)}
.search:focus,.bk input:focus,.bq input:focus{outline:2px solid var(--acc);border-color:transparent}
::-webkit-scrollbar{width:8px;height:8px}::-webkit-scrollbar-thumb{background:#2b3560;border-radius:9px}
@media(min-width:900px){main,header{max-width:980px}.tiles{grid-template-columns:repeat(4,1fr)}}
</style></head><body>
<header><h1>🏀 Picks <span>NBA</span></h1><div class="sub" id="sub"></div></header>
<main id="app"></main>
<nav id="nav"></nav><div id="pm" class="pm" onclick="if(event.target===this)closePl()"><div class="pmi" id="pmi"></div></div>
<script>
const D=__DATA__;
const COL={ATL:'#e03a3e',BOS:'#2ea05a',BKN:'#9aa0a6',CHA:'#1d9bb5',CHI:'#ce1141',CLE:'#b3365a',DAL:'#2f7de1',DEN:'#fec524',DET:'#ed174c',GS:'#ffc72c',HOU:'#ce1141',IND:'#ffc633',LAC:'#ed174c',LAL:'#a05ed6',MEM:'#6f8fdc',MIA:'#f9423a',MIL:'#3f9c5e',MIN:'#3b8fd9',NO:'#c8a560',NY:'#f58426',OKC:'#2b9be0',ORL:'#3c8fe0',PHI:'#2c6bd6',PHX:'#ff6a1f',POR:'#e03a3e',SAC:'#9a63d9',SA:'#a5acaf',TOR:'#e0204a',UTAH:'#8b5fd4',WSH:'#e31837'};
const c=a=>COL[a]||'#667',$=s=>document.querySelector(s);
const esc=s=>String(s??'').replace(/[&<>"]/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[m]));
const TM=Object.fromEntries(D.teams.map(t=>[t.ab,t]));
$('#sub').textContent='Soirée du '+D.day+' · '+D.stamp.replace(' Source : ESPN (stats, blessures, lignes DraftKings).','');
const TABS=[['picks','🎯','Picks'],['games','📅','Matchs'],['rank','🏆','Classement'],['bank','💰','Bankroll'],['search','🔎','Recherche'],['form','🔥','Forme'],['hist','📊','Bilan']];
let tab=(location.hash||'#picks').slice(1);if(!TABS.some(t=>t[0]===tab))tab='picks';
let pf='Tous',pmin=0,conf='Est',q='',showAll=false;
const DAYKEY='fav_'+D.day;let FAV=[];try{FAV=JSON.parse(localStorage.getItem(DAYKEY)||'[]')}catch(e){}
const pid=p=>[p.Match,p.Type,(p.Meta||{}).k,(p.Meta||{}).team||'',(p.Meta||{}).name||'',(p.Meta||{}).col||'',(p.Meta||{}).over].join('|');
function toggleFav(id,ev){ev.stopPropagation();FAV=FAV.includes(id)?FAV.filter(x=>x!==id):[...FAV,id];try{localStorage.setItem(DAYKEY,JSON.stringify(FAV))}catch(e){}render()}
function nav(){$('#nav').innerHTML=TABS.map(t=>`<button class="${t[0]===tab?'on':''}" onclick="go('${t[0]}')"><span>${t[1]}</span>${t[2]}</button>`).join('')}
function go(t){tab=t;location.hash=t;nav();render();scrollTo(0,0)}
function openTeam(ab){q=ab;showAll=false;go('search')}
function tg(el){el.classList.toggle('open')}
const pcol=p=>p>=65?'var(--ok)':p>=52?'var(--mid)':'var(--bad)';
function ring(p,lab){return `<div class="ring" style="--p:${p};--rc:${pcol(p)}"><div><b>${p}%</b><small>${lab||'proba'}</small></div></div>`}
function tiles(P,show){return `<div class="tiles ${show?'show':''}">`+P.Stats.map(s=>{const tone=s.t||(s.p!=null?(s.p>=65?'g':s.p<45?'b':''):'');return `<div class="tile ${tone==='n'?'':tone}"><small>${esc(s.l)}</small><b>${esc(s.v)}</b>${s.p!=null?`<div class="meter"><i style="width:${s.p}%;background:${pcol(s.p)}"></i></div>`:''}${s.s?`<em>${esc(s.s)}</em>`:''}</div>`}).join('')+'</div>'}
function cotes(p){
 if(p.Cotes&&p.Cotes.length){const best=Math.max(...p.Cotes.map(x=>x.o));return `<div class="cotes">${p.Cotes.map(x=>`<span class="ck ${x.o===best?'best':''}"><small>${esc(x.b)}</small><b>${x.o.toFixed(2)}</b>${x.pt!=null?`<em>ligne ${x.pt}</em>`:''}</span>`).join('')}</div>`}
 if(p.Type==='Stat joueur')return '<div class="cna">Cote joueur non trouvée : à vérifier dans ton appli</div>';
 return D.odds_ok?'':'<div class="cna">Cotes Winamax / Betclic / Unibet non chargées</div>'}
function pickTeam(p){const m=p.Match.split(' @ '),k=p.Meta&&p.Meta.k;return (k==='w'||k==='s'||k==='tt')?p.Meta.team:m[1]}
function edgeTag(p){return p.Edge==null?'':`<span class="edge" style="color:${p.Edge>2?'var(--ok)':p.Edge<-2?'var(--bad)':'var(--mut)'}">value ${p.Edge>0?'+':''}${p.Edge}</span>`}
const sorted=()=>[...D.picks].sort((a,b)=>b.Score-a.Score);const allp=()=>{const s=new Set(D.picks.map(pid));return [...D.picks,...Object.values(D.best||{}).flat().filter(p=>!s.has(pid(p))&&s.add(pid(p)))].sort((a,b)=>b.Score-a.Score)};
function card(p,i,rk){const id=pid(p),f=FAV.includes(id);
 return `<div class="card" style="--c:${c(pickTeam(p))};animation-delay:${i*35}ms" onclick="tg(this)"><div class="in"><div class="row"><div style="min-width:0"><div class="tag">${rk?`<span class="rk">#${rk}</span>`:''}${esc(p.Type)} <span class="badge b-${p.Confiance}" style="margin-left:4px">${esc(p.Confiance)}</span>${edgeTag(p)}</div><div class="pick">${esc(p.Pick)}</div><div class="match">${esc(p.Match)}</div>${cotes(p)}</div><div style="display:flex;align-items:center;gap:4px"><button class="star ${f?'on':''}" onclick="toggleFav('${esc(id).replace(/'/g,"\\'")}',event)">${f?'★':'☆'}</button>${ring(p.Proba)}</div></div>${tiles(p)}<div class="why">${esc(p.Pourquoi)}</div><div class="more">Touche pour les ${p.Stats.length} indicateurs ▾</div></div></div>`}
function picks(){
 if(!D.picks.length)return '<div class="empty">Aucun pick ce soir (pas de match ou aucun signal assez fort).</div>';
 const S=sorted(),best=S[0];
 const n=k=>D.picks.filter(p=>p.Confiance===k).length,avg=Math.round(D.picks.reduce((a,p)=>a+p.Proba,0)/D.picks.length);
 let h=`<div class="card hero" style="--c:${c(pickTeam(best))}"><div class="in"><div class="crown">⭐ PICK DU JOUR</div><div class="row" style="margin-top:8px"><div style="min-width:0"><div class="pick">${esc(best.Pick)}</div><div class="match" style="color:#d6dcf5">${esc(best.Match)} · ${esc(best.Type)}</div>${cotes(best)}<div style="margin-top:8px"><span class="badge b-${best.Confiance}">Confiance ${esc(best.Confiance)}</span>${edgeTag(best)}</div></div>${ring(best.Proba,'probabilité')}</div>${tiles({Stats:best.Stats.slice(0,4)},true)}<button class="btn" onclick="this.nextElementSibling.classList.toggle('show');this.textContent=this.nextElementSibling.classList.contains('show')?'Masquer l’analyse':'Voir toute l’analyse (${best.Stats.length} indicateurs)'">Voir toute l'analyse (${best.Stats.length} indicateurs)</button><div class="tiles">${best.Stats.slice(4).map(s=>`<div class="tile ${s.t==='n'?'':s.t||''}"><small>${esc(s.l)}</small><b>${esc(s.v)}</b>${s.p!=null?`<div class="meter"><i style="width:${s.p}%;background:${pcol(s.p)}"></i></div>`:''}${s.s?`<em>${esc(s.s)}</em>`:''}</div>`).join('')}</div><div class="why" style="display:block">${esc(best.Pourquoi)}</div></div></div>`;
 const used=new Set(),combo=[];for(const p of S){const m=p.Match;if(!used.has(m)&&p.Proba>=60){used.add(m);combo.push(p)}if(combo.length===3)break}
 if(combo.length>=2){const pr=combo.reduce((a,p)=>a*p.Proba/100,1);h+=`<div class="combo"><div class="tag">🧩 Combiné du soir · ${combo.length} picks de matchs différents</div>${combo.map(p=>`<div class="l"><span>${esc(p.Pick)}</span><b style="color:${pcol(p.Proba)}">${p.Proba}%</b></div>`).join('')}<div class="row" style="margin-top:8px"><span class="match">Probabilité que tout passe (si indépendants)</span><b style="font-size:1.2rem;color:${pcol(pr*100)}">${Math.round(pr*100)}%</b></div></div>`}
 h+=`<div class="stats"><div class="stat"><b>${D.picks.length}</b><small>picks</small></div><div class="stat"><b style="color:var(--ok)">${n('Élevée')}</b><small>confiance élevée</small></div><div class="stat"><b>${avg}%</b><small>proba moyenne</small></div><div class="stat"><b>${D.games.length}</b><small>matchs</small></div></div>`;
 const CATS={'Moneyline':'💵 Moneyline','Points joueurs':'🏀 Points','Rebonds joueurs':'🔄 Rebonds','Passes joueurs':'🎯 Passes','Points par équipe':'📊 Pts équipe'};const types=['Tous','Équipes','Joueurs','★',...Object.keys(CATS).filter(k=>D.best&&D.best[k])],lab={Tous:'Tous','Équipes':'🏆 Top 5 équipes','Joueurs':'👤 Top 10 joueurs','★':'⭐ Favoris',...CATS};
 h+=`<div class="chips">${types.map(t=>`<button class="chip ${t===pf?'on':''}" onclick="pf='${t}';render()">${lab[t]}</button>`).join('')}</div>`;
 h+=`<div class="chips">${[[0,'Toutes probas'],[60,'≥ 60 %'],[70,'≥ 70 %'],[75,'≥ 75 %']].map(x=>`<button class="chip ${pmin===x[0]?'on':''}" onclick="pmin=${x[0]};render()">${x[1]}</button>`).join('')}</div>`;
 if(CATS[pf]){const F=((D.best||{})[pf]||[]).filter(p=>p.Proba>=pmin);h+=`<div class="hl">${CATS[pf]} · meilleures probabilités</div>`+(F.length?F.map((p,i)=>card(p,i,i+1)).join(''):'<div class="empty">Aucun pick pour ce filtre.</div>');return h+'<div class="foot">Classé par probabilité du modèle.</div>'}
 const isEq=p=>p.Type!=='Stat joueur',okp=p=>p.Proba>=pmin&&(pf!=='★'||FAV.includes(pid(p)));
 const E=S.filter(p=>isEq(p)&&okp(p)),J=S.filter(p=>!isEq(p)&&okp(p));
 const sec=(t,L)=>L.length?`<div class="hl">${t}</div>`+L.map((p,i)=>card(p,i,i+1)).join(''):'';
 if(pf!=='Joueurs')h+=sec(`🏆 Top ${E.length} signaux équipes <small style="color:var(--mut);font-weight:400">vainqueur, handicap, totaux match et équipe</small>`,E);
 if(pf!=='Équipes')h+=sec(`👤 Top ${J.length} signaux joueurs <small style="color:var(--mut);font-weight:400">points, rebonds, passes, combinés, 3 points</small>`,J);
 if(!E.length&&!J.length)h+='<div class="empty">Aucun pick pour ce filtre.</div>';
 return h+'<div class="foot">Probabilités calculées par un modèle statistique simple (écart de points, forme, back-to-back, absences) : ce sont des estimations, pas des certitudes. Les lignes des stats joueurs viennent des bookmakers quand elles sont trouvées, sinon ce sont des références (moyennes arrondies).<br><a href="NBA_stats_picks.xlsx">Télécharger l\'Excel complet</a></div>'}
function games(){
 if(!D.games.length)return '<div class="empty">Pas de match ce soir.</div>';
 return D.games.map((g,i)=>{const m=g['Écart prévu (dom.)'],pd=g.p_dom,fav=m>0?g['Dom.']:g['Ext.'];
  return `<div class="card game" style="--c:${c(g['Dom.'])};animation-delay:${i*50}ms" onclick="tg(this)"><div class="tag">${esc(g['Heure (Budapest)'])} (Budapest)</div>
  <div class="vs" style="margin-top:8px"><div class="t" onclick="event.stopPropagation();openTeam('${g['Ext.']}')"><i class="dot" style="--c:${c(g['Ext.'])}"></i>${esc(g['Ext.'])}</div><span style="color:var(--mut);font-size:.9rem">@</span><div class="t" onclick="event.stopPropagation();openTeam('${g['Dom.']}')">${esc(g['Dom.'])}<i class="dot" style="--c:${c(g['Dom.'])}"></i></div></div>
  <div class="pbar"><i style="width:${100-pd}%;background:${c(g['Ext.'])}"></i><i style="width:${pd}%;background:${c(g['Dom.'])}"></i></div><div class="pl2"><span>${esc(g['Ext.'])} ${100-pd}%</span><span>probabilité de victoire (modèle)</span><span>${pd}% ${esc(g['Dom.'])}</span></div>
  <div class="gm"><span class="pill">Modèle : <b style="color:${c(fav)}">${esc(fav)} +${Math.abs(m).toFixed(1)}</b></span><span class="pill">Handicap <b>${esc(g['Handicap bookmaker']||'-')}</b></span><span class="pill">Total <b>${g['Total bookmaker']??'-'}</b> (prévu ${g['Total prévu']})</span>
  ${g.ml_ext!=null?`<span class="pill">Cotes ML <b>${esc(g['Ext.'])} ${g.ml_ext>0?'+':''}${g.ml_ext}</b> · <b>${esc(g['Dom.'])} ${g.ml_dom>0?'+':''}${g.ml_dom}</b></span>`:''}
  ${g['B2B ext.']?`<span class="pill warn">⚡ ${esc(g['Ext.'])} back-to-back</span>`:''}${g['B2B dom.']?`<span class="pill warn">⚡ ${esc(g['Dom.'])} back-to-back</span>`:''}
  ${g['Absents récents ext.']?`<span class="pill warn">🚑 ${esc(g['Ext.'])} : ${esc(g['Absents récents ext.'])}</span>`:''}${g['Absents récents dom.']?`<span class="pill warn">🚑 ${esc(g['Dom.'])} : ${esc(g['Absents récents dom.'])}</span>`:''}</div><div class="more">Touche pour les ${(g.Stats||[]).length} stats clés du match ▾</div>${tiles({Stats:g.Stats||[]})}<div class="why">${(()=>{const L=D.picks.filter(p=>p.Match===(g['Ext.']+' @ '+g['Dom.']));return L.length?'<b>Picks du soir sur ce match</b>'+L.map(p=>`<div class="rs" style="grid-template-columns:1fr 46px"><span>${esc(p.Pick)}<br><small style="color:var(--mut)">${esc(p.Type)}</small></span><b style="color:${pcol(p.Proba)}">${p.Proba}%</b></div>`).join(''):'Aucun pick sur ce match.'})()}</div></div>`}).join('')}
let rv='eq',rc='pts',tonight=false;
const RC=[['pts','Points',x=>x.pts,r=>r[3]],['ast','Passes',x=>x.ast,r=>r[5]],['reb','Rebonds',x=>x.reb,r=>r[4]],['tpm','3 points',x=>x.tpm,r=>r[6]],['pra','PRA (pts+reb+ast)',x=>x.pts+x.reb+x.ast,r=>r[3]+r[4]+r[5]],['pr','PR (pts+reb)',x=>x.pts+x.reb,r=>r[3]+r[4]],['pa','PA (pts+ast)',x=>x.pts+x.ast,r=>r[3]+r[5]],['ra','RA (reb+ast)',x=>x.reb+x.ast,r=>r[4]+r[5]]];
function rank(){
 const sw=`<div class="seg"><button class="${rv==='eq'?'on':''}" onclick="rv='eq';render()">Équipes</button><button class="${rv==='jo'?'on':''}" onclick="rv='jo';render()">Meilleurs joueurs</button></div>`;
 return sw+(rv==='eq'?rankConf():rankJo())}
function rankJo(){
 const C=RC.find(x=>x[0]===rc)||RC[0],mx=Math.max(...D.players.map(p=>p.mj||0)),TN=new Set(D.games.flatMap(g=>[g['Ext.'],g['Dom.']])),L=D.players.filter(p=>p.mj>=mx*.5&&p.g10&&p.g10.length&&(!tonight||(TN.has(p['Équipe'])&&p.Statut!=='Absent'))).map(p=>({p,v:C[2](p)})).sort((a,b)=>b.v-a.v).slice(0,25);
 let h=`<div class="chips"><button class="chip ${tonight?'on':''}" onclick="tonight=!tonight;render()">🌙 Joue ce soir (18h-5h)</button></div><div class="chips">${RC.map(x=>`<button class="chip ${x[0]===rc?'on':''}" onclick="rc='${x[0]}';render()">${x[1]}</button>`).join('')}</div><div class="hl">Top ${L.length} · ${C[1]} par match (saison)${tonight?' · joueurs de ce soir':''}</div>`;if(!L.length)h+='<div class="empty">Aucun joueur ne joue ce soir.</div>';
 h+=L.map(({p,v},i)=>{const l5=p.g10.slice(0,5).map(C[3]),m5=l5.reduce((a,b)=>a+b,0)/l5.length,d=m5-v;
  return `<div class="card" style="--c:${c(p.Équipe)}" onclick="tg(this)"><div class="fr"><div><span class="medal m${i<3?i+1:0}">${i+1}</span><b>${esc(p.Joueur)}</b> <small>${esc(p.Équipe)}${p.Statut?' · '+esc(p.Statut):''}</small><br><small>5 derniers : ${m5.toFixed(1)} (${d>=0?'+':''}${d.toFixed(1)} vs saison)</small></div><div class="d">${v.toFixed(1)}</div></div><div class="more">Touche pour les 5 derniers matchs ▾</div><div class="why"><b>${C[1]} sur les 5 derniers matchs</b>${p.g10.slice(0,5).map(r=>`<div class="rs" style="grid-template-columns:50px 1fr 54px"><span>${esc(r[0])}</span><span>vs ${esc(r[1])} · ${r[2]!=null?Math.round(r[2]):'-'} min</span><b style="color:${C[3](r)>=v?'var(--ok)':'var(--bad)'}">${C[3](r)}</b></div>`).join('')}</div></div>`}).join('');
 return h+'<div class="foot">Joueurs ayant disputé au moins la moitié des matchs. Vert : au-dessus de sa moyenne saison.</div>'}
function rankConf(){
 const L=D.teams.filter(t=>t.conf===conf).sort((a,b)=>b.V/(b.V+b.D)-a.V/(a.V+a.D)||b.V-a.V);
 let h=`<div class="seg"><button class="${conf==='Est'?'on':''}" onclick="conf='Est';render()">Est</button><button class="${conf==='Ouest'?'on':''}" onclick="conf='Ouest';render()">Ouest</button></div><div class="tbl"><div class="tr h"><span>#</span><span>Équipe</span><span>V-D</span><span>10 dern.</span><span>Série</span></div>`;
 h+=L.map((t,i)=>{const p=t.V/(t.V+t.D)*100,s=String(t.serie||'');return `<div class="tr" style="${i<6?'border-left:3px solid var(--ok)':i<10?'border-left:3px solid var(--mid)':''}"><span style="color:var(--mut)">${i+1}</span><span><span class="n" onclick="openTeam('${t.ab}')"><i class="dot" style="--c:${c(t.ab)}"></i>${esc(t.ab)}</span><div class="pbar2"><i style="width:${p}%"></i></div></span><span>${t.V}-${t.D}</span><span>${esc(t.l10)}</span><span class="${s[0]}">${esc(s)}</span></div>`}).join('')+'</div>';
 return h+'<div class="foot">Touche une équipe pour voir sa fiche. Vert : qualifié direct (1-6). Jaune : barrages (7-10).</div>'}
function form(){
 const row=(p,hot)=>`<div class="card" style="--c:${c(p.e)};cursor:default"><div class="fr"><div><b>${esc(p.j)}</b> <small>${esc(p.e)}</small><br><small>Saison ${p.saison} → 5 derniers ${p.l5} pts</small></div><div class="d" style="color:${hot?'var(--ok)':'var(--bad)'}">${hot?'▲ +':'▼ '}${p.diff.toFixed(1)}</div></div></div>`;
 return `<div class="hl">🔥 En forme (points, 5 derniers matchs)</div>${D.forme.hot.map(p=>row(p,1)).join('')}<div class="hl">❄️ En baisse</div>${D.forme.cold.map(p=>row(p,0)).join('')}`}
function tile(l,v,p,t,s){return `<div class="tile ${t||''}"><small>${l}</small><b>${v}</b>${p!=null?`<div class="meter"><i style="width:${p}%;background:${pcol(p)}"></i></div>`:''}${s?`<em>${s}</em>`:''}</div>`}
function teamPanel(t){
 const r=t.res,n=Math.min(r.length,showAll?15:10),R=r.slice(0,n),w=R.filter(x=>x.w).length,gp=t.V+t.D,wp=Math.round(t.V/gp*100);
 const conf_=D.teams.filter(x=>x.conf===t.conf).sort((a,b)=>b.V/(b.V+b.D)-a.V/(a.V+a.D)),rk=conf_.findIndex(x=>x.ab===t.ab)+1;
 const g=D.games.find(x=>x['Ext.']===t.ab||x['Dom.']===t.ab),tp=D.picks.filter(p=>p.Match.split(' @ ').includes(t.ab));
 const d=t.pf-t.pa,l10d=t.l10pf!=null?t.l10pf-t.l10pa:null,tot=R.length?R.reduce((a,x)=>a+x.pf+x.pa,0)/R.length:null;
 let h=`<div class="card tp" style="--c:${c(t.ab)}"><div class="in"><div class="row"><div><h2>${esc(t.name)}</h2><div class="match">${t.conf} · ${rk}ᵉ de la conférence · ${t.V}-${t.D}</div></div>${ring(wp,'victoires')}</div>
 <div class="dots">${R.slice(0,10).reverse().map(x=>`<i class="${x.w?'w':'l'}">${x.w?'V':'D'}</i>`).join('')}</div>
 <div class="tiles show">${tile('Points marqués / match',t.pf.toFixed(1),null,'')}${tile('Points encaissés / match',t.pa.toFixed(1),null,'')}${tile('Écart moyen (saison)',(d>0?'+':'')+d.toFixed(1),null,d>0?'g':'b')}
 ${tile('% de victoires',wp+'%',wp)}${tile('À domicile',esc(t.dom),null,'')}${tile('À l’extérieur',esc(t.ext),null,'')}
 ${tile('Marqués (10 derniers)',t.l10pf??'-',null,t.l10pf>t.pf?'g':'b','saison '+t.pf.toFixed(1))}${tile('Encaissés (10 derniers)',t.l10pa??'-',null,t.l10pa<t.pa?'g':'b','saison '+t.pa.toFixed(1))}${tile('Écart (10 derniers)',l10d!=null?(l10d>0?'+':'')+l10d.toFixed(1):'-',null,l10d>0?'g':'b')}
 ${tile('Total moyen des matchs',tot?tot.toFixed(1):'-',null,'','sur les '+R.length+' derniers')}${tile('Série en cours',esc(t.serie),null,String(t.serie)[0]==='W'?'g':'b')}${tile('Plus large victoire / défaite',t.best!=null?'+'+t.best.toFixed(0)+' / '+t.worst.toFixed(0):'-',null,'','sur '+t.res.length+' matchs')}</div></div></div>`;
 if(g){const m=g['Écart prévu (dom.)'];h+=`<div class="combo"><div class="tag">🕒 Ce soir · ${esc(g['Heure (Budapest)'])}</div><div class="l" style="padding-top:6px"><b>${esc(g['Ext.'])} @ ${esc(g['Dom.'])}</b><span>Handicap ${esc(g['Handicap bookmaker']||'-')} · Total ${g['Total bookmaker']??'-'}</span></div><div class="match" style="margin-top:4px">Modèle : ${esc(m>0?g['Dom.']:g['Ext.'])} +${Math.abs(m).toFixed(1)} · probabilité ${esc(g['Dom.'])} ${g.p_dom}%</div></div>`}
 if(tp.length)h+=`<div class="sec">Picks du soir pour ${esc(t.ab)}</div>`+tp.sort((a,b)=>b.Score-a.Score).map(card).join('');
 h+=`<div class="sec">${n} derniers résultats</div><div class="tbl" style="padding:2px 14px">${R.map(x=>`<div class="rs"><span style="color:var(--mut)">${x.d}</span><span class="o" onclick="openTeam('${x.opp}')">${x.h?'vs':'@'} <b>${esc(x.opp)}</b></span><span class="sc">${x.pf.toFixed(0)}-${x.pa.toFixed(0)} <span style="color:var(--mut);font-weight:400">(${x.pf-x.pa>0?'+':''}${(x.pf-x.pa).toFixed(0)})</span></span><span class="wl ${x.w?'w':'l'}">${x.w?'V':'D'}</span></div>`).join('')||'<div class="empty">Pas de résultats.</div>'}</div>`;
 if(r.length>10)h+=`<button class="btn" onclick="showAll=!showAll;render()">${showAll?'Voir seulement 10':'Voir les 15 derniers'}</button>`;
 if(t.top.length)h+=`<div class="sec">Meilleurs joueurs</div><div class="tbl">${t.top.map(p=>`<div class="tr" style="grid-template-columns:1fr auto"><b>${esc(p.j)}</b><span class="nums"><span><b>${p.pts}</b> PTS</span><span><b>${p.reb}</b> REB</span><span><b>${p.ast}</b> AST</span></span></div>`).join('')}</div>`;
 if(t.inj.length)h+=`<div class="sec">Blessures</div><div class="tbl">${t.inj.map(p=>`<div class="tr" style="grid-template-columns:1fr auto"><span>${esc(p.j)}</span><span class="st ${p.s==='Absent'?'A':'I'}">${p.s}</span></div>`).join('')}</div>`;
 return h}
function search(){
 const ql=q.trim().toLowerCase();let h=`<input class="search" id="q" placeholder="Rechercher une équipe ou un joueur (ex : Celtics, BOS, Jokic)" value="${esc(q)}" oninput="q=this.value;showAll=false;renderSearch()"><div id="sr">${sres(ql)}</div>`;return h}
function sres(ql){
 if(!ql)return `<div class="sec">Équipes</div><div class="chips" style="flex-wrap:wrap;overflow:visible">${[...D.teams].sort((a,b)=>a.name.localeCompare(b.name)).map(t=>`<button class="chip tm" style="--c:${c(t.ab)}" onclick="openTeam('${t.ab}')">${esc(t.ab)}</button>`).join('')}</div><div class="empty">Touche une équipe ou tape un nom pour voir ses 10 derniers matchs, ses statistiques et ses joueurs.</div>`;
 const T=D.teams.filter(t=>t.ab.toLowerCase()===ql||t.name.toLowerCase().includes(ql)||(ql.length>=3&&t.ab.toLowerCase().startsWith(ql)));
 const L=D.players.filter(p=>p.Joueur.toLowerCase().includes(ql)||(p['Équipe']||'').toLowerCase()===ql).slice(0,40);
 let h='';
 if(T.length>1)h+=`<div class="chips">${T.map(t=>`<button class="chip tm" style="--c:${c(t.ab)}" onclick="openTeam('${t.ab}')">${esc(t.name)}</button>`).join('')}</div>`;
 if(T.length)h+=teamPanel(T[0]);
 if(L.length)h+=`<div class="sec">Joueurs (${L.length}${L.length===40?'+':''})</div>`+plist(L);
 if(!T.length&&!L.length)h='<div class="empty">Aucun résultat.</div>';return h}
function plist(L){return L.map(p=>`<div class="card" style="--c:${c(p['Équipe'])}" onclick="tg(this)"><div class="pl"><div class="row"><div><span class="pn">${esc(p.Joueur)}</span>${p.Statut?`<span class="st ${p.Statut==='Absent'?'A':'I'}">${esc(p.Statut)}</span>`:''}<div class="match"><span style="cursor:pointer;text-decoration:underline" onclick="event.stopPropagation();openTeam('${p['Équipe']}')">${esc(p['Équipe'])}</span> · ${esc(p.Poste||'')}</div></div><div class="nums"><div><b>${p.pts}</b><span> PTS</span></div><div><b>${p.reb}</b><span> REB</span></div><div><b>${p.ast}</b><span> AST</span></div></div></div><div class="det">${p.mj} matchs · ${p.min} min · 3PM ${p.tpm} · INT ${p.stl} · CTR ${p.blk}<br>5 derniers : ${p['PTS L5']??'-'} pts, ${p['REB L5']??'-'} reb, ${p['AST L5']??'-'} ast · 10 derniers : ${p['PTS L10']??'-'} pts<div class="sec" style="margin:10px 0 0">Stats saison NBA (par match)</div><div class="lg">${(p.lg||[]).map(x=>`<div><small>${esc(x[0])}</small><b>${x[1]}</b>${x[2]?`<i class="${x[2]<=10?'t1':x[2]<=40?'t2':''}">#${x[2]}/${x[3]}</i>`:''}</div>`).join('')}</div><div class="foot" style="margin:6px 0 0">Rang parmi les joueurs ayant disputé au moins la moitié des matchs.</div></div></div></div>`).join('')}
function hist(){
 const H=D.hist.filter(e=>e.day<D.day.split('/').reverse().join('-')||true);
 const all=[];H.forEach(e=>e.picks.forEach(p=>{if(p.res&&p.res.r!=='P')all.push({...p,day:e.day})}));
 if(!all.length)return `<div class="card" style="cursor:default;--c:var(--acc)"><div class="in"><div class="pick">📊 Bilan des picks</div><div class="why" style="display:block">L'historique démarre aujourd'hui. Chaque matin, le site note automatiquement les picks de la veille (gagné ou perdu) et affiche ici le taux de réussite, par type et par niveau de confiance. Reviens demain.</div></div></div>`;
 const rate=a=>a.length?Math.round(a.filter(p=>p.res.r==='W').length/a.length*100):null;
 const tr=rate(all),avgp=Math.round(all.reduce((a,p)=>a+p.Proba,0)/all.length);
 let h=`<div class="stats"><div class="stat"><b>${all.length}</b><small>picks notés</small></div><div class="stat"><b style="color:${pcol(tr)}">${tr}%</b><small>réussite</small></div><div class="stat"><b>${avgp}%</b><small>proba annoncée</small></div><div class="stat"><b>${all.filter(p=>p.res.r==='W').length}-${all.filter(p=>p.res.r==='L').length}</b><small>V-D</small></div></div>`;
 const grp=(k,vals)=>vals.map(v=>{const a=all.filter(p=>p[k]===v);return a.length?`<div class="tile"><small>${esc(v)} (${a.length})</small><b>${rate(a)}%</b><div class="meter"><i style="width:${rate(a)}%;background:${pcol(rate(a))}"></i></div></div>`:''}).join('');
 h+=`<div class="sec">Par type</div><div class="tiles show">${grp('Type',['Vainqueur','Handicap','Total du match','Total équipe','Stat joueur'])}</div><div class="sec">Par confiance</div><div class="tiles show">${grp('Confiance',['Élevée','Moyenne','Faible'])}</div>`;
 h+=`<div class="foot">Si la réussite est proche de la probabilité annoncée, le modèle est bien calibré. Un écart durable signifie qu'il faut le corriger. Un petit échantillon ne prouve rien.</div>`;
 h+='<div class="sec">Derniers jours</div>';
 [...H].reverse().forEach(e=>{const g=e.picks.filter(p=>p.res);if(!g.length)return;const w=g.filter(p=>p.res.r==='W').length;
  h+=`<div class="card" style="cursor:default;--c:${w*2>=g.length?'var(--ok)':'var(--bad)'}"><div class="in"><div class="row"><b>${e.day.split('-').reverse().join('/')}</b><span class="badge ${w*2>=g.length?'b-Élevée':'b-Faible'}">${w}/${g.length}</span></div>${g.map(p=>`<div class="rs" style="grid-template-columns:1fr 30px"><span>${esc(p.Pick)}<br><small style="color:var(--mut)">${esc(p.Match)} · ${esc(p.res.x)} · prévu ${p.Proba}%</small></span><span class="wl ${p.res.r==='W'?'w':p.res.r==='L'?'l':''}" style="${p.res.r==='P'?'background:var(--lo)':''}">${p.res.r==='W'?'V':p.res.r==='L'?'D':'='}</span></div>`).join('')}</div></div>`});
 return h}
function renderSearch(){$('#sr').innerHTML=sres(q.trim().toLowerCase());linkify($('#sr'))}
const PBN=Object.fromEntries(D.players.map(p=>[p.Joueur,p])),NAMES=D.players.map(p=>p.Joueur).sort((a,b)=>b.length-a.length);
function linkify(root){
 const w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,{acceptNode:n=>{const p=n.parentElement;return(p&&n.nodeValue.length>=6&&!p.closest('.pn,.plk,input,script,style,button'))?NodeFilter.FILTER_ACCEPT:NodeFilter.FILTER_REJECT}});
 const ns=[];while(w.nextNode())ns.push(w.currentNode);
 const isL=ch=>!!ch&&/[A-Za-zÀ-ÿ]/.test(ch);
 ns.forEach(n=>{let t=n.nodeValue,pos=0,found=[];
  while(pos<t.length){let bi=-1,bn=null;for(const nm of NAMES){const i=t.indexOf(nm,pos);if(i>=0&&!isL(t[i-1])&&!isL(t[i+nm.length])&&(bi<0||i<bi)){bi=i;bn=nm}}
   if(bi<0)break;found.push([bi,bn]);pos=bi+bn.length}
  if(!found.length)return;
  const fr=document.createDocumentFragment();let last=0;
  found.forEach(([i,nm])=>{if(i>last)fr.appendChild(document.createTextNode(t.slice(last,i)));const sp=document.createElement('span');sp.className='plk';sp.dataset.n=nm;sp.textContent=nm;fr.appendChild(sp);last=i+nm.length});
  if(last<t.length)fr.appendChild(document.createTextNode(t.slice(last)));
  n.parentNode.replaceChild(fr,n)})}
function lgGrid(p){return `<div class="lg">${(p.lg||[]).map(x=>`<div><small>${esc(x[0])}</small><b>${x[1]}</b>${x[2]?`<i class="${x[2]<=10?'t1':x[2]<=40?'t2':''}">#${x[2]}/${x[3]}</i>`:''}</div>`).join('')}</div>`}
function openPl(name){const p=PBN[name];if(!p)return;
 const mine=D.picks.filter(x=>x.Meta&&x.Meta.name===name);
 let h=`<button class="pmx" onclick="closePl()">✕</button><div style="font-size:1.2rem;font-weight:800">${esc(p.Joueur)}</div><div class="match"><span style="cursor:pointer;text-decoration:underline" onclick="closePl();openTeam('${p['Équipe']}')">${esc(p['Équipe'])}</span> · ${esc(p.Poste||'')}${p.Statut?`<span class="st ${p.Statut==='Absent'?'A':'I'}">${esc(p.Statut)}</span>`:''}</div>
 <div class="nums" style="margin:10px 0"><div><b>${p.pts}</b><span> PTS</span></div><div><b>${p.reb}</b><span> REB</span></div><div><b>${p.ast}</b><span> AST</span></div><div><b>${p.min}</b><span> MIN</span></div></div>
 <div class="det" style="max-height:none;margin:0;color:#cdd4ee">${p.mj} matchs · 3PM ${p.tpm} · INT ${p.stl} · CTR ${p.blk}<br>5 derniers : ${p['PTS L5']??'-'} pts, ${p['REB L5']??'-'} reb, ${p['AST L5']??'-'} ast · 10 derniers : ${p['PTS L10']??'-'} pts</div>`;
 if(mine.length)h+=`<div class="sec">Picks du soir</div>`+mine.map(x=>`<div class="rs" style="grid-template-columns:1fr 46px"><span>${esc(x.Pick)}<br><small style="color:var(--mut)">${esc(x.Match)}</small></span><b style="color:${pcol(x.Proba)}">${x.Proba}%</b></div>`).join('');
 h+=`<div class="sec">Stats saison NBA (par match) et rang dans la ligue</div>${lgGrid(p)}<div class="foot" style="padding:6px 0">Rang parmi les joueurs ayant disputé au moins la moitié des matchs.</div>`;
 if(p.g10&&p.g10.length)h+=`<div class="sec">10 derniers matchs</div><div class="rs" style="grid-template-columns:44px 1fr repeat(5,34px);color:var(--mut);font-size:.7rem"><span>date</span><span>adv.</span><span>min</span><span>pts</span><span>reb</span><span>ast</span><span>3pm</span></div>`+p.g10.map(r=>`<div class="rs" style="grid-template-columns:44px 1fr repeat(5,34px)"><span style="color:var(--mut)">${r[0]}</span><span>${esc(r[1]||'')}</span>${r.slice(2).map(v=>`<b style="font-weight:600">${v??'-'}</b>`).join('')}</div>`).join('');
 $('#pmi').innerHTML=h;$('#pm').classList.add('on')}
function closePl(){$('#pm').classList.remove('on')}
document.addEventListener('click',e=>{const s=e.target.closest&&e.target.closest('.plk');if(s){e.stopPropagation();e.preventDefault();openPl(s.dataset.n)}},true);
let BK=parseFloat(localStorage.getItem('bk'))||100,BKM=localStorage.getItem('bkm')||'q',BKX=parseFloat(localStorage.getItem('bkx'))||25,ODDO={};try{ODDO=JSON.parse(localStorage.getItem('bko_'+D.day)||'{}')}catch(e){}
function saveBk(){try{localStorage.setItem('bk',BK);localStorage.setItem('bkm',BKM);localStorage.setItem('bkx',BKX);localStorage.setItem('bko_'+D.day,JSON.stringify(ODDO))}catch(e){}}
const bestOdd=p=>p.Cotes&&p.Cotes.length?Math.max(...p.Cotes.map(x=>x.o)):null;
function addValue(){const ids=allp().filter(p=>p.EV!=null&&p.EV>0).map(pid);FAV=[...new Set([...FAV,...ids])];try{localStorage.setItem(DAYKEY,JSON.stringify(FAV))}catch(e){}render()}
function bank(){
 const L=allp().filter(p=>FAV.includes(pid(p)));
 let h=`<div class="hl">💰 Gestion de bankroll</div><div class="bk"><div><label>Ma bankroll (crédits)</label><input type="number" min="0" step="any" value="${BK}" onchange="BK=Math.max(0,parseFloat(this.value)||0);saveBk();render()"></div><div><label>Exposition maximale du soir (% de la bankroll)</label><input type="number" min="1" max="100" step="1" value="${BKX}" onchange="BKX=Math.min(100,Math.max(1,parseFloat(this.value)||25));saveBk();render()"></div></div>
 <div class="chips">${[['q','Kelly ¼ (prudent)'],['h','Kelly ½'],['e','Mises égales']].map(x=>`<button class="chip ${BKM===x[0]?'on':''}" onclick="BKM='${x[0]}';saveBk();render()">${x[1]}</button>`).join('')}</div>
 <div class="chips"><button class="chip" onclick="addValue()">➕ Ajouter les picks à value positive</button><button class="chip" onclick="FAV=[];try{localStorage.setItem(DAYKEY,'[]')}catch(e){}render()">Tout retirer</button></div>`;
 if(!L.length)return h+'<div class="empty">Étoile (☆) les picks que tu prends dans l\'onglet Picks, ou touche « Ajouter les picks à value positive ». La répartition des mises apparaît ici.</div>';
 const fr=BKM==='h'?0.5:0.25;
 let rows=L.map(p=>{const id=pid(p),o=ODDO[id]!=null?ODDO[id]:bestOdd(p),pr=p.Proba/100;const k=o&&o>1?(pr*o-1)/(o-1):0;return{p,id,o,pr,k,ev:o?pr*o-1:null}});
 if(BKM==='e'){const el=rows.filter(r=>r.o>1);rows.forEach(r=>r.f=r.o>1?(BKX/100)/el.length:0)}
 else{rows.forEach(r=>r.f=Math.min(Math.max(r.k,0)*fr,0.05));const sm=rows.reduce((a,r)=>a+r.f,0);if(sm>BKX/100)rows.forEach(r=>r.f*=BKX/100/sm)}
 rows.forEach(r=>r.s=BK*r.f);
 const tot=rows.reduce((a,r)=>a+r.s,0),eg=rows.reduce((a,r)=>a+(r.o?r.s*(r.pr*r.o-1):0),0),mx=rows.reduce((a,r)=>a+(r.o?r.s*(r.o-1):0),0);
 h+=`<div class="stats"><div class="stat"><b>${tot.toFixed(1)}</b><small>total misé (${BK?(tot/BK*100).toFixed(0):0} %)</small></div><div class="stat"><b style="color:${eg>=0?'var(--ok)':'var(--bad)'}">${eg>=0?'+':''}${eg.toFixed(1)}</b><small>gain espéré</small></div><div class="stat"><b>+${mx.toFixed(1)}</b><small>gain si tout passe</small></div><div class="stat"><b>${(BK-tot).toFixed(1)}</b><small>bankroll restante</small></div></div>`;
 h+=rows.map(r=>`<div class="card" style="--c:${c(pickTeam(r.p))};cursor:default"><div class="in"><div class="row"><div style="min-width:0"><div class="pick">${esc(r.p.Pick)}</div><div class="match">${esc(r.p.Match)} · proba ${r.p.Proba}%</div><div class="bq" style="margin-top:8px"><small style="color:var(--mut)">cote</small><input type="number" step="0.01" min="1" value="${r.o?r.o.toFixed(2):''}" placeholder="?" onchange="ODDO['${esc(r.id).replace(/'/g,"\\'")}']=parseFloat(this.value)||null;saveBk();render()">${r.ev!=null?`<span class="edge" style="color:${r.ev>0?'var(--ok)':'var(--bad)'}">EV ${r.ev>0?'+':''}${(r.ev*100).toFixed(0)} %</span>`:''}</div></div><div class="bm" style="color:${r.s>0?'var(--ok)':'var(--mut)'}">${r.s>0?r.s.toFixed(1):'0'}<div style="font-size:.65rem;font-weight:400;color:var(--mut)">${r.s>0?(r.f*100).toFixed(1)+' % BK':!r.o?'saisis la cote':'pas de value'}</div></div></div></div></div>`).join('');
 return h+'<div class="foot">Répartition par critère de Kelly fractionné : plus la probabilité du modèle dépasse celle de la cote, plus la mise est grande. Plafond de 5 % de la bankroll par pick et exposition totale limitée. Un pick sans value (EV négatif) reçoit 0. Les probabilités sont des estimations : garde des mises faibles. Tu peux corriger la cote de chaque pick.</div>'}
function render(){$('#app').innerHTML=({picks,games,bank,rank,form,search,hist})[tab]();linkify($('#app'))}
nav();render();
</script></body></html>'''
page = TEMPLATE.replace('__DATA__', _blob)
open(os.path.join(ROOT, 'docs', 'index.html'), 'w', encoding='utf-8').write(page)
PK.drop(columns=['_score'], errors='ignore').to_json(os.path.join(ROOT, 'docs', 'picks.json'), orient='records', force_ascii=False)
