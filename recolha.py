#!/usr/bin/env python3
"""Recolhe ondas, vento e mares para os sitios da app "Ajudante de Pesca" e escreve previsao.json.
Uso: pip install eccodes numpy ; python3 recolha.py previsao.json [--windguru]
--windguru: nos sitios de WG, usa a API do Windguru (plano Personal: 10 sitios por dia). A chave e junta pela rede
do ambiente, nunca fica aqui. As regras do Windguru proibem redistribuir: so se a pagina da app for privada.
Vento: NOAA GFS 0.25 graus (dados abertos na AWS). Ondas e mares: Open-Meteo Marine.
Termina com erro, sem escrever nada, se os dados vierem incompletos."""
import sys,json,math,time,urllib.request,urllib.error,datetime as D
from concurrent.futures import ThreadPoolExecutor
import numpy as np,eccodes as ec
SITES=[
["Estuário do Sado, Setúbal", "ria", 38.519, -8.893],
["Tróia, lado do Sado", "ria", 38.49, -8.895],
["Tróia, praia", "praia", 38.482, -8.91],
["Praia da Comporta", "praia", 38.38, -8.803],
["Porto de Sesimbra", "porto", 38.436, -9.113],
["Cabo Espichel", "rocha", 38.415, -9.217],
["Praia do Meco", "praia", 38.482, -9.19],
["Lagoa de Albufeira, praia", "praia", 38.508, -9.18],
["Fonte da Telha", "praia", 38.57, -9.195],
["Costa da Caparica", "praia", 38.64, -9.24],
["Cova do Vapor", "porto", 38.667, -9.254],
["Trafaria", "ria", 38.674, -9.232],
["Belém, Lisboa", "ria", 38.693, -9.205],
["Paço de Arcos", "porto", 38.692, -9.29],
["Praia de Carcavelos", "praia", 38.678, -9.335],
["São Pedro do Estoril", "rocha", 38.693, -9.37],
["Cascais, Boca do Inferno", "rocha", 38.691, -9.43],
["Cabo Raso, Cascais", "rocha", 38.71, -9.486],
["Praia do Guincho", "praia", 38.732, -9.474],
["Cabo da Roca", "rocha", 38.781, -9.5],
["Praia Grande, Sintra", "praia", 38.814, -9.478],
["Praia das Maçãs", "praia", 38.826, -9.471],
["Azenhas do Mar", "rocha", 38.84, -9.463],
["Praia do Magoito", "praia", 38.864, -9.449],
["Praia de São Julião", "praia", 38.932, -9.421],
["Praia da Foz do Lizandro", "praia", 38.942, -9.416],
["Porto da Ericeira", "porto", 38.964, -9.419],
["Ribeira d'Ilhas", "rocha", 38.988, -9.42],
["Praia de Santa Cruz", "praia", 39.135, -9.383],
["Praia de Porto Novo", "praia", 39.187, -9.358],
["Porto das Barcas, Lourinhã", "porto", 39.232, -9.341],
["Praia da Areia Branca", "praia", 39.267, -9.337],
["Consolação, Peniche", "rocha", 39.324, -9.361],
["Praia dos Supertubos", "praia", 39.344, -9.364],
["Porto de Peniche", "porto", 39.352, -9.374],
["Cabo Carvoeiro, Peniche", "rocha", 39.36, -9.408],
["Papoa, Peniche", "rocha", 39.37, -9.378],
["Praia do Baleal", "praia", 39.373, -9.34],
["Molhe de Leixões", "porto", 41.18, -8.71],
["Ria de Aveiro", "ria", 40.64, -8.74],
["Praia da Vieira", "praia", 39.87, -8.97],
["Barragem de Castelo do Bode", "doce", 39.545, -8.32],
["Barragem do Alqueva", "doce", 38.2, -7.49],
["Sagres", "rocha", 37.005, -8.945],
["Praia de Faro", "praia", 37.005, -7.99],
["Ria Formosa, Olhão", "ria", 37.02, -7.84]]
WG=['Porto de Sesimbra','Cabo Espichel','Praia do Meco','Lagoa de Albufeira, praia','Fonte da Telha','Costa da Caparica','Cova do Vapor','Trafaria']
USEWG='--windguru' in sys.argv;_a=[a for a in sys.argv[1:] if not a.startswith('--')];OUT=_a[0] if _a else 'previsao.json'
DAYS=10;UTC=D.timezone.utc
def get(u,rng=None,n=4):
    for i in range(n):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'Range':rng} if rng else {}),timeout=40) as r:return r.read()
        except urllib.error.HTTPError as e:
            if e.code in(400,404,429) or i==n-1:raise
        except Exception:
            if i==n-1:raise
        time.sleep(2**i)
now=D.datetime.now(UTC);t0=now.replace(hour=0,minute=0,second=0,microsecond=0);N=DAYS*24
# --- vento
def url(r,h):return f"https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{r:%Y%m%d}/{r:%H}/atmos/gfs.t{r:%H}z.pgrb2.0p25.f{h:03d}"
run=now.replace(hour=now.hour//6*6,minute=0,second=0,microsecond=0)
for _ in range(6):
    try:get(url(run,240)+'.idx');break
    except urllib.error.HTTPError:run-=D.timedelta(hours=6)
else:sys.exit('sem corrida do GFS')
def field(buf):
    g=ec.codes_new_from_message(buf);v=ec.codes_get_values(g).reshape(721,1440)
    ok=ec.codes_get(g,'shortName') in('10u','10v') and ec.codes_get(g,'latitudeOfFirstGridPointInDegrees')==90 and ec.codes_get(g,'longitudeOfFirstGridPointInDegrees')==0
    n=ec.codes_get(g,'shortName');ec.codes_release(g);assert ok,n
    r=[]
    for _,_,la,lo in SITES:
        y=(90-la)*4;x=(lo%360)*4;i,j=int(y),int(x);a,b=y-i,x-j;k=(j+1)%1440
        r.append(v[i,j]*(1-a)*(1-b)+v[i,k]*(1-a)*b+v[i+1,j]*a*(1-b)+v[i+1,k]*a*b)
    return n,r
def step(h):
    L=get(url(run,h)+'.idx').decode().splitlines();o={}
    for i,l in enumerate(L):
        p=l.split(':')
        if p[3] in('UGRD','VGRD') and p[4]=='10 m above ground':
            n,r=field(get(url(run,h),f"bytes={p[1]}-{int(L[i+1].split(':')[1])-1}"));o[n]=r
    return h,o['10u'],o['10v']
with ThreadPoolExecutor(6) as e:W=sorted(e.map(step,range(0,241,3)))
base=(run-t0).total_seconds()/3600;X=[base+w[0] for w in W];H=np.arange(N)
U=np.array([w[1] for w in W]);V=np.array([w[2] for w in W])
# --- ondas e mares
sea=[s for s in SITES if s[1]!='doce']
q='https://marine-api.open-meteo.com/v1/marine?latitude=%s&longitude=%s&timezone=UTC&forecast_days=%d&hourly=wave_height,wave_period,sea_level_height_msl'%(','.join(str(s[2]) for s in sea),','.join(str(s[3]) for s in sea),DAYS)
M={s[0]:m['hourly'] for s,m in zip(sea,json.loads(get(q)))}
def tides(l):
    r=[]
    for i in range(1,len(l)-1):
        p,c,n=l[i-1:i+2]
        if None in(p,c,n):continue
        if(c>p and c>=n)or(c<p and c<=n):r.append([round(i+(p-n)/(2*(p-2*c+n)),2),1 if c>p else 0])
    return r
# --- Windguru: vento do WG Mix, ondas do GFS-Wave 16 km (o unico que cobre os 8 sitios) e mares (7 dias; os restantes ficam do Open-Meteo)
def wg(path):
    for i in range(3):
        try:
            with urllib.request.urlopen('https://api.windguru.cz/v1/'+path,timeout=40) as r:j=json.loads(r.read())
            if j.get('meta',{}).get('test_data'):raise ValueError('chave de teste')
            return j
        except urllib.error.HTTPError as e:
            if e.code not in(429,503) or i==2:raise
            time.sleep(min(60,int(e.headers.get('Retry-After') or 20)))
def hrs(t):return (D.datetime.fromisoformat(t.replace('Z','+00:00'))-t0).total_seconds()/3600
def ser(f,k):
    q=[(hrs(t),v) for t,v in zip(f['time'],f[k]) if v is not None]
    return [a for a,_ in q],np.array([b for _,b in q],float)
def at(x,y):return np.interp(H,x,y,left=np.nan,right=np.nan)
def windguru(row,la,lo):
    q=f'lat={la:.2f}&lon={lo:.2f}';j=wg(f'forecast/point/mix?{q}&hours=264&vars=WINDSPD,WINDDIR');f=j['forecasts'][0];assert j['units']['wind']=='kt'
    x,sp=ser(f,'WINDSPD');xd,dr=ser(f,'WINDDIR');sp=at(x,sp*1.852);a=np.radians(dr);d=(np.degrees(np.arctan2(at(xd,np.sin(a)),at(xd,np.cos(a))))+360)%360
    w=wg(f'forecast/point?{q}&hours=264&models=gfswh&vars=HTSGW,PERPW')['forecasts'][0];o=at(*ser(w,'HTSGW'));pe=at(*ser(w,'PERPW'))
    c=lambda l,n=0:[None if math.isnan(z) else (round(float(z),n) if n else round(float(z))) for z in l]
    new=dict(v=c(sp),d=c(d),o=c(o,1),p=c(pe))
    for k in new:assert sum(z is not None for z in new[k])>=N-30,k+' incompleto'
    assert max(z for z in new['o'] if z is not None)<20 and max(z for z in new['v'] if z is not None)<200
    try:
        e=[(hrs(z['time']),z['type']) for z in wg(f'tides/point?{q}&from={t0:%Y-%m-%d}&days=7')['extremes']];assert len(e)>=24
        m=[[round(h,2),1 if t=='high' else 0] for h,t in e]
        new['m']=m+[z for z in row['m'] if z[0]>m[-1][0]+3]
    except Exception as x:print('mares do Windguru falharam em',row['n'],type(x).__name__,x)
    row.update(new);row['w']=1
rows=[]
for k,(name,typ,_,_) in enumerate(SITES):
    u=np.interp(H,X,U[:,k],left=np.nan,right=np.nan);v=np.interp(H,X,V[:,k],left=np.nan,right=np.nan)
    sp=np.interp(H,X,np.hypot(U[:,k],V[:,k]),left=np.nan,right=np.nan)*3.6;d=(np.degrees(np.arctan2(-u,-v))+360)%360
    row={'n':name,'v':[None if math.isnan(a) else round(float(a)) for a in sp],'d':[None if math.isnan(a) else round(float(a)) for a in d]}
    if typ!='doce':
        m=M[name];assert m['time'][0]==f'{t0:%Y-%m-%dT%H:%M}',m['time'][0]
        row.update(o=[None if a is None else round(a,1) for a in m['wave_height'][:N]],p=[None if a is None else round(a) for a in m['wave_period'][:N]],m=tides(m['sea_level_height_msl']))
        assert sum(a is not None for a in row['o'])>=N-30 and len(row['m'])>=DAYS*3,name+': mar incompleto'
        assert max(a for a in row['o'] if a is not None)<20
    assert sum(a is not None for a in row['v'])>=N-30 and max(a for a in row['v'] if a is not None)<200,name+': vento incompleto'
    rows.append(row)
if USEWG:
    for row,(name,typ,la,lo) in zip(rows,SITES):
        if name in WG:
            try:windguru(row,la,lo)
            except Exception as x:print('Windguru falhou em',name,type(x).__name__,x)
head={'inicio':int(t0.timestamp()*1000),'recolhido':int(now.timestamp()*1000),'horas':N,'gfs':f'{run:%Y-%m-%dT%HZ}'}
open(OUT,'w').write('[\n'+',\n'.join(json.dumps(x,ensure_ascii=False,separators=(',',':')) for x in [head]+rows)+'\n]\n')
print('ok',OUT,head,len(rows),'sitios, do Windguru:',sum('w' in x for x in rows))
