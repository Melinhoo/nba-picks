import json as _json

def _clean(df):
    return df.astype(object).where(pd.notna(df), None).to_dict('records')

_games = []
if len(G):
    _mg = pd.concat([G.reset_index(drop=True), GT.drop(columns='Match')], axis=1)
    _mg['B2B ext.'] = _mg['B2B ext.'].astype(bool); _mg['B2B dom.'] = _mg['B2B dom.'].astype(bool)
    _games = _clean(_mg)
_pl = M.copy()
_pl['Statut'] = _pl['Joueur'].map(lambda j: 'Absent' if j in out_set else ('Incertain' if j in dtd_set else ''))
_pl = _pl.rename(columns={'offensive.avgPoints': 'pts', 'general.avgRebounds': 'reb', 'offensive.avgAssists': 'ast', 'general.avgMinutes': 'min',
                          'offensive.avgThreePointFieldGoalsMade': 'tpm', 'general.gamesPlayed': 'mj', 'defensive.avgSteals': 'stl', 'defensive.avgBlocks': 'blk'})
_pl = _pl[['Joueur', 'Équipe', 'Poste', 'mj', 'min', 'pts', 'reb', 'ast', 'tpm', 'stl', 'blk', 'PTS L5', 'REB L5', 'AST L5', 'PTS L10', 'Statut']].sort_values('pts', ascending=False)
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
_T = T.copy()
DATA = {'day': f'{us_day:%d/%m/%Y}', 'stamp': stamp, 'picks': _clean(PK.drop(columns='_score', errors='ignore')) if len(PK) else [],
        'games': _games, 'teams': _clean(_T), 'forme': _forme, 'players': _clean(_pl)}
_blob = _json.dumps(DATA, ensure_ascii=False, default=str).replace('</', '<\\/')

TEMPLATE = r'''<!doctype html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#0b1020"><meta name="apple-mobile-web-app-capable" content="yes">
<title>Picks NBA</title>
<style>
:root{--bg:#0b1020;--card:#151b30;--card2:#1c2440;--tx:#eef1fb;--mut:#9aa4c4;--acc:#ff7a1a;--ok:#2ee59d;--mid:#ffc83d;--lo:#7d89b0;--bad:#ff5d73}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{margin:0;background:radial-gradient(1200px 500px at 10% -10%,#26357a55,transparent),radial-gradient(900px 500px at 100% 0,#ff7a1a30,transparent),var(--bg);color:var(--tx);font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;padding-bottom:84px;min-height:100vh}
header{padding:20px 16px 8px;max-width:820px;margin:auto}
h1{margin:0;font-size:1.7rem;font-weight:800;letter-spacing:-.5px}h1 span{background:linear-gradient(90deg,var(--acc),#ff3d81);-webkit-background-clip:text;color:transparent}
.sub{color:var(--mut);font-size:.78rem;margin-top:4px}
main{max-width:820px;margin:auto;padding:8px 14px}
.chips{display:flex;gap:8px;overflow-x:auto;padding:8px 0 12px;scrollbar-width:none}.chips::-webkit-scrollbar{display:none}
.chip{border:1px solid #2b3560;background:var(--card);color:var(--tx);padding:8px 14px;border-radius:99px;font-size:.88rem;white-space:nowrap;cursor:pointer;font-weight:600}
.chip.on{background:linear-gradient(90deg,var(--acc),#ff3d81);border-color:transparent;color:#fff}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:4px 0 8px}
.stat{background:var(--card);border-radius:14px;padding:10px;text-align:center}.stat b{display:block;font-size:1.4rem}.stat small{color:var(--mut);font-size:.72rem}
.card{background:var(--card);border-radius:16px;margin-bottom:10px;border-left:5px solid var(--c,#555);overflow:hidden;cursor:pointer;transition:transform .15s,background .15s;animation:in .35s both}
.card:active{transform:scale(.985)}.card.open{background:var(--card2)}
@keyframes in{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
.in{padding:13px 14px}.row{display:flex;justify-content:space-between;align-items:center;gap:8px}
.tag{font-size:.7rem;font-weight:700;color:var(--mut);text-transform:uppercase;letter-spacing:.6px}
.match{font-size:.82rem;color:var(--mut)}
.pick{font-size:1.15rem;font-weight:800;margin:6px 0 8px;line-height:1.25}
.badge{font-size:.72rem;font-weight:800;padding:3px 10px;border-radius:99px;color:#0b1020}
.b-Élevée{background:var(--ok)}.b-Moyenne{background:var(--mid)}.b-Faible{background:var(--lo);color:#fff}
.meter{height:6px;border-radius:9px;background:#0b1020;overflow:hidden}.meter i{display:block;height:100%;border-radius:9px}
.why{max-height:0;overflow:hidden;color:#cdd4ee;font-size:.88rem;line-height:1.45;transition:max-height .3s,margin .3s}
.open .why{max-height:400px;margin-top:10px}
.more{color:var(--mut);font-size:.72rem;margin-top:8px;text-align:right}
.game{padding:14px}.vs{display:flex;align-items:center;justify-content:space-between;font-weight:800;font-size:1.25rem}
.t{display:flex;align-items:center;gap:8px}.dot{width:12px;height:12px;border-radius:50%;background:var(--c)}
.gm{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}.pill{background:#0b1020;border-radius:99px;padding:5px 11px;font-size:.78rem;color:var(--mut)}.pill b{color:var(--tx)}
.pill.warn{color:var(--mid)}
.bar{display:flex;height:8px;border-radius:9px;overflow:hidden;margin-top:12px;background:#0b1020}.bar i{display:block;height:100%}
.tbl{background:var(--card);border-radius:16px;overflow:hidden}
.tr{display:grid;grid-template-columns:28px 1fr 56px 52px 46px;gap:6px;align-items:center;padding:10px 12px;border-bottom:1px solid #222b4d;font-size:.88rem}
.tr:last-child{border:0}.tr.h{color:var(--mut);font-size:.7rem;text-transform:uppercase}.tr .n{font-weight:700;display:flex;align-items:center;gap:8px}
.po{border-left:3px solid var(--ok)}.pi{border-left:3px solid var(--mid)}
.W{color:var(--ok)}.L{color:var(--bad)}
.pbar{height:5px;border-radius:9px;background:#0b1020;margin-top:3px}.pbar i{display:block;height:100%;background:linear-gradient(90deg,var(--acc),#ff3d81);border-radius:9px}
.hl{font-size:1rem;font-weight:800;margin:14px 0 8px}
.fr{display:flex;align-items:center;justify-content:space-between;padding:11px 14px}.fr .d{font-weight:800;font-size:1.05rem}.fr small{color:var(--mut)}
.search{width:100%;padding:13px 16px;border-radius:14px;border:1px solid #2b3560;background:var(--card);color:var(--tx);font-size:1rem;margin-bottom:6px}
.pl{padding:11px 14px}.pn{font-weight:700}.nums{display:flex;gap:14px;font-size:.9rem}.nums span{color:var(--mut)}.nums b{color:var(--tx);font-size:1rem}
.det{max-height:0;overflow:hidden;transition:max-height .25s;font-size:.84rem;color:#cdd4ee}.open .det{max-height:120px;margin-top:8px}
.st{font-size:.68rem;padding:2px 7px;border-radius:9px;margin-left:6px}.st.A{background:var(--bad);color:#fff}.st.I{background:var(--mid);color:#0b1020}
nav{position:fixed;bottom:0;left:0;right:0;background:#0e1430ee;backdrop-filter:blur(12px);display:flex;justify-content:space-around;padding:8px 4px calc(8px + env(safe-area-inset-bottom));border-top:1px solid #222b4d;z-index:9}
nav button{background:none;border:0;color:var(--mut);display:flex;flex-direction:column;align-items:center;gap:2px;font-size:.7rem;padding:4px 10px;border-radius:12px;cursor:pointer}
nav button span{font-size:1.35rem}nav button.on{color:#fff;background:#ffffff14}
.empty{text-align:center;color:var(--mut);padding:40px 10px}
.foot{color:var(--mut);font-size:.72rem;padding:10px 4px 20px;line-height:1.5}.foot a{color:var(--acc)}
.seg{display:flex;background:var(--card);border-radius:12px;padding:4px;margin:6px 0 12px}.seg button{flex:1;border:0;background:none;color:var(--mut);padding:9px;border-radius:9px;font-weight:700;font-size:.9rem;cursor:pointer}.seg button.on{background:var(--card2);color:#fff}
</style></head><body>
<header><h1>🏀 Picks <span>NBA</span></h1><div class="sub" id="sub"></div></header>
<main id="app"></main>
<nav id="nav"></nav>
<script>
const D=__DATA__;
const COL={ATL:'#e03a3e',BOS:'#2ea05a',BKN:'#9aa0a6',CHA:'#1d9bb5',CHI:'#ce1141',CLE:'#b3365a',DAL:'#2f7de1',DEN:'#fec524',DET:'#ed174c',GS:'#ffc72c',HOU:'#ce1141',IND:'#ffc633',LAC:'#ed174c',LAL:'#a05ed6',MEM:'#6f8fdc',MIA:'#f9423a',MIL:'#3f9c5e',MIN:'#3b8fd9',NO:'#c8a560',NY:'#f58426',OKC:'#2b9be0',ORL:'#3c8fe0',PHI:'#2c6bd6',PHX:'#ff6a1f',POR:'#e03a3e',SAC:'#9a63d9',SA:'#a5acaf',TOR:'#e0204a',UTAH:'#8b5fd4',WSH:'#e31837'};
const c=a=>COL[a]||'#667';
const $=s=>document.querySelector(s);
const esc=s=>String(s??'').replace(/[&<>"]/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[m]));
$('#sub').textContent='Soirée du '+D.day+' · '+D.stamp.replace(' Source : ESPN (stats, blessures, lignes DraftKings).','');
const TABS=[['picks','🎯','Picks'],['games','📅','Matchs'],['rank','🏆','Classement'],['form','🔥','Forme'],['players','👤','Joueurs']];
let tab=(location.hash||'#picks').slice(1);if(!TABS.some(t=>t[0]===tab))tab='picks';
let pf='Tous',conf='Est',q='',sortk='pts';
const conf_w={'Élevée':100,'Moyenne':62,'Faible':30},conf_c={'Élevée':'var(--ok)','Moyenne':'var(--mid)','Faible':'var(--lo)'};
function nav(){$('#nav').innerHTML=TABS.map(t=>`<button class="${t[0]===tab?'on':''}" onclick="go('${t[0]}')"><span>${t[1]}</span>${t[2]}</button>`).join('')}
function go(t){tab=t;location.hash=t;nav();render();scrollTo(0,0)}
function tg(el){el.classList.toggle('open')}
function pickTeam(p){const m=p.Match.split(' @ ');if(p.Type==='Vainqueur')return p.Pick.split(' ')[0];if(p.Type==='Stat joueur')return m[1];return m[1]}
function picks(){
 const types=['Tous','Vainqueur','Stat joueur','Total du match'],lab={Tous:'Tous','Vainqueur':'🏆 Vainqueurs','Stat joueur':'👤 Stats joueurs','Total du match':'📈 Totaux'};
 let L=D.picks.filter(p=>pf==='Tous'||p.Type===pf);
 const n=k=>D.picks.filter(p=>p.Confiance===k).length;
 let h=`<div class="stats"><div class="stat"><b>${D.picks.length}</b><small>picks</small></div><div class="stat"><b style="color:var(--ok)">${n('Élevée')}</b><small>confiance élevée</small></div><div class="stat"><b>${D.games.length}</b><small>matchs</small></div></div>`;
 h+=`<div class="chips">${types.map(t=>`<button class="chip ${t===pf?'on':''}" onclick="pf='${t}';render()">${lab[t]}</button>`).join('')}</div>`;
 if(!L.length)h+='<div class="empty">Aucun pick pour ce filtre.</div>';
 h+=L.map((p,i)=>`<div class="card" style="--c:${c(pickTeam(p))};animation-delay:${i*40}ms" onclick="tg(this)"><div class="in"><div class="row"><span class="tag">${esc(p.Type)}</span><span class="badge b-${p.Confiance}">${esc(p.Confiance)}</span></div><div class="pick">${esc(p.Pick)}</div><div class="match">${esc(p.Match)}</div><div class="meter" style="margin-top:10px"><i style="width:${conf_w[p.Confiance]||30}%;background:${conf_c[p.Confiance]}"></i></div><div class="why">${esc(p.Pourquoi)}</div><div class="more">Touche pour le détail ▾</div></div></div>`).join('');
 h+='<div class="foot">Analyses statistiques, pas des certitudes. Compare avec la ligne réelle de ton site et ne mise que ce que tu peux perdre. Aide : Joueurs Info Service 09 74 75 13 13.<br><a href="NBA_stats_picks.xlsx">Télécharger l\'Excel complet</a></div>';
 return h}
function games(){
 if(!D.games.length)return '<div class="empty">Pas de match ce soir.</div>';
 return D.games.map((g,i)=>{const m=g['Écart prévu (dom.)'],w=Math.min(50,Math.abs(m)*4);
  const fav=m>0?g['Dom.']:g['Ext.'];
  return `<div class="card game" style="--c:${c(g['Dom.'])};animation-delay:${i*50}ms;cursor:default"><div class="tag">${esc(g['Heure (Budapest)'])} (Budapest)</div>
  <div class="vs" style="margin-top:8px"><div class="t"><i class="dot" style="--c:${c(g['Ext.'])}"></i>${esc(g['Ext.'])}</div><span style="color:var(--mut);font-size:.9rem">@</span><div class="t">${esc(g['Dom.'])}<i class="dot" style="--c:${c(g['Dom.'])}"></i></div></div>
  <div class="bar"><i style="width:${50-(m>0?0:w)}%;background:${m>0?'#0b1020':c(g['Ext.'])}"></i><i style="width:${w*(m>0?0:1)}%"></i></div>
  <div class="gm"><span class="pill">Modèle : <b style="color:${c(fav)}">${esc(fav)} +${Math.abs(m).toFixed(1)}</b></span><span class="pill">Handicap <b>${esc(g['Handicap bookmaker']||'-')}</b></span><span class="pill">Total <b>${g['Total bookmaker']??'-'}</b> (prévu ${g['Total prévu']})</span>
  ${g['B2B ext.']?`<span class="pill warn">⚡ ${esc(g['Ext.'])} back-to-back</span>`:''}${g['B2B dom.']?`<span class="pill warn">⚡ ${esc(g['Dom.'])} back-to-back</span>`:''}
  ${g['Absents récents ext.']?`<span class="pill warn">🚑 ${esc(g['Ext.'])} : ${esc(g['Absents récents ext.'])}</span>`:''}${g['Absents récents dom.']?`<span class="pill warn">🚑 ${esc(g['Dom.'])} : ${esc(g['Absents récents dom.'])}</span>`:''}</div></div>`}).join('')}
function rank(){
 const L=D.teams.filter(t=>t['Conf.']===conf).sort((a,b)=>b.V/(b.V+b.D)-a.V/(a.V+a.D)||b.V-a.V);
 let h=`<div class="seg"><button class="${conf==='Est'?'on':''}" onclick="conf='Est';render()">Est</button><button class="${conf==='Ouest'?'on':''}" onclick="conf='Ouest';render()">Ouest</button></div><div class="tbl"><div class="tr h"><span>#</span><span>Équipe</span><span>V-D</span><span>10 dern.</span><span>Série</span></div>`;
 h+=L.map((t,i)=>{const p=t.V/(t.V+t.D)*100,s=String(t['Série']||'');return `<div class="tr" style="${i<6?'border-left:3px solid var(--ok)':i<10?'border-left:3px solid var(--mid)':''}"><span style="color:var(--mut)">${i+1}</span><span><span class="n"><i class="dot" style="--c:${c(t.Abr)}"></i>${esc(t.Abr)}</span><div class="pbar"><i style="width:${p}%"></i></div></span><span>${t.V}-${t.D}</span><span>${esc(t['10 derniers'])}</span><span class="${s[0]}">${esc(s)}</span></div>`}).join('')+'</div>';
 return h+'<div class="foot">Vert : qualifié direct (1-6). Jaune : barrages (7-10).</div>'}
function form(){
 const row=(p,hot)=>`<div class="card" style="--c:${c(p.e)};cursor:default"><div class="fr"><div><b>${esc(p.j)}</b> <small>${esc(p.e)}</small><br><small>Saison ${p.saison} → 5 derniers ${p.l5} pts</small></div><div class="d" style="color:${hot?'var(--ok)':'var(--bad)'}">${hot?'▲ +':'▼ '}${p.diff.toFixed(1)}</div></div></div>`;
 return `<div class="hl">🔥 En forme (points, 5 derniers matchs)</div>${D.forme.hot.map(p=>row(p,1)).join('')}<div class="hl">❄️ En baisse</div>${D.forme.cold.map(p=>row(p,0)).join('')}`}
function players(){
 const keys=[['pts','Points'],['reb','Rebonds'],['ast','Passes'],['tpm','3 pts']];
 const ql=q.toLowerCase();
 const L=D.players.filter(p=>!ql||p.Joueur.toLowerCase().includes(ql)||(p['Équipe']||'').toLowerCase()===ql).sort((a,b)=>(b[sortk]??-1)-(a[sortk]??-1)).slice(0,60);
 let h=`<input class="search" id="q" placeholder="Rechercher un joueur ou une équipe (ex : BOS)" value="${esc(q)}" oninput="q=this.value;pl()"><div class="chips">${keys.map(k=>`<button class="chip ${sortk===k[0]?'on':''}" onclick="sortk='${k[0]}';render()">Trier : ${k[1]}</button>`).join('')}</div><div id="pl">${plist(L)}</div>`;
 return h}
function plist(L){return L.length?L.map(p=>`<div class="card" style="--c:${c(p['Équipe'])}" onclick="tg(this)"><div class="pl"><div class="row"><div><span class="pn">${esc(p.Joueur)}</span>${p.Statut?`<span class="st ${p.Statut==='Absent'?'A':'I'}">${esc(p.Statut)}</span>`:''}<div class="match">${esc(p['Équipe'])} · ${esc(p.Poste||'')}</div></div><div class="nums"><div><b>${p.pts}</b><span> PTS</span></div><div><b>${p.reb}</b><span> REB</span></div><div><b>${p.ast}</b><span> AST</span></div></div></div><div class="det">${p.mj} matchs · ${p.min} min · 3PM ${p.tpm} · INT ${p.stl} · CTR ${p.blk}<br>5 derniers : ${p['PTS L5']??'-'} pts, ${p['REB L5']??'-'} reb, ${p['AST L5']??'-'} ast · 10 derniers : ${p['PTS L10']??'-'} pts</div></div></div>`).join(''):'<div class="empty">Aucun joueur trouvé.</div>'}
function pl(){const ql=q.toLowerCase();const L=D.players.filter(p=>!ql||p.Joueur.toLowerCase().includes(ql)||(p['Équipe']||'').toLowerCase()===ql).sort((a,b)=>(b[sortk]??-1)-(a[sortk]??-1)).slice(0,60);$('#pl').innerHTML=plist(L)}
function render(){$('#app').innerHTML=({picks,games,rank,form,players})[tab]();if(tab==='players'&&q){const i=$('#q');i.focus();i.setSelectionRange(q.length,q.length)}}
nav();render();
</script></body></html>'''
page = TEMPLATE.replace('__DATA__', _blob)
open(os.path.join(ROOT, 'docs', 'index.html'), 'w', encoding='utf-8').write(page)
PK.to_json(os.path.join(ROOT, 'docs', 'picks.json'), orient='records', force_ascii=False)
