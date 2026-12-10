import pickle,json,math,statistics as S,datetime as D,os
SP='/tmp/claude-0/s/767302081588/scratchpad/'
P=pickle.load(open(SP+'r127.pkl','rb'))['USA']
FZ=["zysk_gotowka","cfo_rosnie","fcf","dlug_kapital","plynnosc","wyplaty_fcf","roce","zysk_lata","fcf_lata","marza_netto","marza_fcf","naleznosci","sbc","pokrycie_odsetek","dlug_netto_ebit","dlug_krotki","przejecia"]
cards={}
for f in os.listdir('docs/data/spolki'):
    if f.endswith('.json'): cards[f[:-5]]=json.load(open('docs/data/spolki/'+f))
DATY=['2021-12-31','2022-12-31','2023-12-31']
def cena_cechy(d,c,dzien):
    i=max((j for j,x in enumerate(d) if x<=dzien),default=None)
    if i is None or i<60: return {}
    c0=c[:i+1]; r=[math.log(c0[j]/c0[j-1]) for j in range(max(1,i-51),i+1)]
    vol=S.pstdev(r)*math.sqrt(52)
    pk=max(c0[-156:]); dd3=min(c0[j]/max(c0[max(0,j-156):j+1])-1 for j in range(max(0,i-156),i+1))
    return dict(ret12=c0[-1]/c0[-53]-1 if i>=53 else None, ret3=c0[-1]/c0[-157]-1 if i>=157 else None, vol52=vol, dd3=dd3, od_max=c0[-1]/max(c0[-53:])-1, sma=c0[-1]/(sum(c0[-40:])/40)-1)
def etykieta(k,dzien):
    d,c=k['ceny']['d'],k['ceny']['c']; i0=max((j for j,x in enumerate(d) if x<=dzien),default=None)
    if i0 is None: return None
    d,c=d[i0:],c[i0:]; yrs=(D.date.fromisoformat(d[-1])-D.date.fromisoformat(d[0])).days/365.25
    if yrs<2.5: return None
    pk=c[0];dd=0
    for x in c: pk=max(pk,x); dd=min(dd,x/pk-1)
    ye={}
    for x,y in zip(d,c): ye[x[:4]]=y
    ys=sorted(ye); roc=[ye[ys[i]]/ye[ys[i-1]]-1 for i in range(1,len(ys))]
    ni=[r[2] for r in k['hist']['y'] if r[0]>dzien and r[2] is not None]; nitt=k['m'].get('ni_ttm')
    return dict(zw=c[-1]/c[0]-1,cagr=(c[-1]/c[0])**(1/yrs)-1,dd=dd,min_rok=min(roc) if roc else None,minusy=sum(x<0 for x in roc),nlat=len(roc),zysk=bool(nitt and nitt>0 and all(v>0 for v in ni)))
def liczby(a):
    wr,we=a['wr'] or [],a['we'] or []; f={}
    if len(wr)>=2 and wr[-1] and wr[0] and wr[0]>0: f['rev_cagr']=(wr[-1]/wr[0])**(1/(len(wr)-1))-1
    g=[wr[i]/wr[i-1]-1 for i in range(1,len(wr)) if wr[i-1] and wr[i-1]>0]
    if len(g)>=3: f['rev_min']=min(g); f['rev_std']=S.pstdev(g); f['rev_ost']=g[-1]
    m=[we[i]/wr[i] for i in range(min(len(we),len(wr))) if we[i] is not None and wr[i]]
    if len(m)>=3: f['marza_ebit']=m[-1]; f['marza_zm']=m[-1]-m[0]; f['marza_min']=min(m); f['marza_std']=S.pstdev(m)
    ge=[we[i]/we[i-1]-1 for i in range(1,len(we)) if we[i-1] and we[i-1]>0 and we[i] is not None]
    if len(ge)>=3: f['ebit_min']=min(ge); f['ebit_std']=S.pstdev(ge)
    f['rev']=a.get('rev'); f['ebit']=a.get('ebit'); f['wyp']=a.get('wyp'); f['cz']=a.get('cz') if a.get('cz') and a['cz']>0 else None
    f['mc_ln']=math.log(a['mc']) if a.get('mc') else None; f['pk']=a.get('pk')
    return f
rows=[]
for dz in DATY:
    for a in P[dz]:
        if a['sk'][2]!='ok': continue
        k=cards.get(a['t']); 
        if not k: continue
        e=etykieta(k,dz)
        if not e: continue
        f=liczby(a); f.update(cena_cechy(k['ceny']['d'],k['ceny']['c'],dz))
        for n,s in zip(["sk_przych","sk_ebit","sk_dyw"],[a['sk'][0],a['sk'][1],a['sk'][3]]): f[n]=s
        for n,s in zip(["h_przych","h_ebit","h_dzwignia","h_kurs"],a['h']): f[n]=s
        for n,s in zip(FZ,a['fz']): f[n]=s
        f['sz_dowozi'],f['sz_przewart']=a['sz'][0],a['sz'][1]; f['sektor']=a['s']; f['wd']=a['wd']; f['et']=a['et']; f['sm']=a.get('sm'); f['rc']=a.get('rc')
        f.update(t=a['t'],data=dz,**{'e_'+k2:v for k2,v in e.items()})
        rows.append(f)
for r in rows: r['kon']=int(r['e_zysk'] and r['e_zw']>0 and r['e_cagr']>=0.08 and r['e_dd']>=-0.35 and r['e_minusy']<=1)
pickle.dump(rows,open(SP+'r129.pkl','wb'))
for dz in DATY:
    L=[r for r in rows if r['data']==dz]; print(dz,len(L),'konie',sum(r['kon'] for r in L),f"{sum(r['kon'] for r in L)/len(L)*100:.1f}%")
