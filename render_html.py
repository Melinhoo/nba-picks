import html as H
def esc(x): return H.escape(str(x))
cls = {'Élevée': 'hi', 'Moyenne': 'mid', 'Faible': 'lo'}
groups = [('Vainqueur', 'Vainqueurs'), ('Stat joueur', 'Stats joueurs'), ('Total du match', 'Totaux (plus / moins)')]
parts = []
for key, lab in groups:
    sub_ = PK[PK.Type == key] if len(PK) else PK
    if not len(sub_): continue
    parts.append(f'<h2>{lab}</h2>')
    for _, p in sub_.iterrows():
        parts.append(f'<div class="card"><div class="top"><span class="m">{esc(p.Match)}</span><span class="b {cls.get(p.Confiance,"lo")}">{esc(p.Confiance)}</span></div><div class="pick">{esc(p.Pick)}</div><div class="why">{esc(p.Pourquoi)}</div></div>')
if not parts:
    parts.append('<p>Aucun pick ce soir (pas de match ou aucun signal assez fort).</p>')
games = ''
if len(G):
    MG2 = pd.concat([G.reset_index(drop=True), GT.drop(columns='Match')], axis=1)
    games = '<h2>Matchs du soir</h2><div class="scroll"><table><tr><th>Heure</th><th>Match</th><th>Handicap</th><th>Total</th><th>Écart prévu</th><th>Total prévu</th></tr>' + ''.join(
        f"<tr><td>{esc(r['Heure (Budapest)'])}</td><td>{esc(r['Ext.'])} @ {esc(r['Dom.'])}{' (B2B ext.)' if r['B2B ext.'] else ''}{' (B2B dom.)' if r['B2B dom.'] else ''}</td><td>{esc(r['Handicap bookmaker'])}</td><td>{esc(r['Total bookmaker'])}</td><td>{r['Écart prévu (dom.)']:+.1f}</td><td>{r['Total prévu']}</td></tr>" for _, r in MG2.iterrows()) + '</table></div>'
page = f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Picks NBA</title><meta name="theme-color" content="#1D428A"><style>
body{{font-family:system-ui,sans-serif;margin:0;background:#f4f5f7;color:#1a1a1a}}
header{{background:#1D428A;color:#fff;padding:16px}}header h1{{margin:0;font-size:1.3rem}}header small{{opacity:.85}}
main{{padding:12px;max-width:760px;margin:auto}}h2{{color:#C8102E;font-size:1.05rem;margin:20px 0 8px}}
.card{{background:#fff;border-radius:10px;padding:12px;margin-bottom:10px;box-shadow:0 1px 3px #0002}}
.top{{display:flex;justify-content:space-between;font-size:.85rem;color:#555}}.pick{{font-weight:700;font-size:1.05rem;margin:4px 0}}.why{{font-size:.88rem;color:#444}}
.b{{border-radius:8px;padding:1px 8px;font-size:.78rem}}.hi{{background:#C6EFCE;color:#006100}}.mid{{background:#FFEB9C;color:#9C5700}}.lo{{background:#eee}}
.scroll{{overflow-x:auto}}table{{border-collapse:collapse;background:#fff;font-size:.85rem;width:100%}}th,td{{border:1px solid #ddd;padding:5px 7px;white-space:nowrap}}th{{background:#1D428A;color:#fff}}
footer{{font-size:.78rem;color:#666;padding:16px 12px}}a{{color:#1D428A}}
</style></head><body><header><h1>Picks NBA – soirée du {us_day:%d/%m/%Y}</h1><small>{esc(stamp)}</small></header><main>
{''.join(parts)}{games}
<p><a href="NBA_stats_picks.xlsx">Télécharger le fichier Excel complet</a></p></main>
<footer>Analyses statistiques, pas des certitudes. Compare avec la ligne réelle de ton site et ne mise que ce que tu peux perdre. Aide : Joueurs Info Service 09 74 75 13 13.</footer></body></html>'''
open(os.path.join(ROOT, 'docs', 'index.html'), 'w', encoding='utf-8').write(page)
PK.to_json(os.path.join(ROOT, 'docs', 'picks.json'), orient='records', force_ascii=False)
