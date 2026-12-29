"""Skład Nasdaq-100 z archiwalnych wersji strony Wikipedii (API revisions) -> ndx_sklad.csv; uruchamiać w katalogu z pobranymi wiki/*.json."""
import json,re,csv
R=json.load(open('wiki/rev.json')); R['2026-01-28']=json.load(open('wiki/r26.json')); o=[]
for d,j in sorted(R.items()):
    if isinstance(j,str) or not (r:=list(j['query']['pages'].values())[0].get('revisions')) : continue
    t=r[0]['slots']['main']['*']; ts=r[0]['timestamp'][:10]
    a=re.findall(r'\n#[^\n]*?\(([A-Z]{1,5}(?:[.-][A-Z])?)(?:,[^)]*)?\)',t); b=re.findall(r'\n\|\s*\[\[[^\n]*?\]\][^|\n]*\|\|\s*(?:\{\{[^|]*\|)?([A-Z]{1,5})\b',t); e=re.findall(r'\n\|\s*([A-Z]{1,5})\s*\|\|\s*\[\[',t)
    z=max((a,b,e),key=lambda x:min(len(x),110)-(50 if len(x)>125 else 0)); z=list(dict.fromkeys(z)); print(d,ts,len(a),len(b),len(e),'->',len(z))
    if len(z)>=90: o+=[(d[:7],x) for x in z]
csv.writer(open('ndx.csv','w')).writerows([('miesiac','ticker'),*o])
