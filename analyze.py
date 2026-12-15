import pandas as pd, json, sys, os
from datetime import timedelta
# Uso: python3 analyze.py export.xlsx <AAAA-MM-DD | AAAA-MM> <base> "<Negocio>" [salida.json]
#   AAAA-MM-DD = día en que toca el reporte: periodo = los 30 días anteriores (sin incluir ese día).
#   AAAA-MM    = modo anterior, mes calendario completo (sirve para validar contra reportes viejos).
#   <base>     = ingreso devengado estimado a la fecha (columna O del calendario de Conta).
src, corte, pagado, cliente = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
OUTJSON = sys.argv[5] if len(sys.argv) > 5 else 'metrics.json'
d=pd.read_excel(src); d['t']=pd.to_datetime(d['Created at'])
d['Operation']=d.Operation.str.strip(); d['cli']=d.Phone.astype(str)
d['nombre']=(d.Name.fillna('')+' '+d['Last name'].fillna('')).str.replace(r'\s+',' ',regex=True).str.strip()
MESES=['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre']
MES3=['ENE','FEB','MAR','ABR','MAY','JUN','JUL','AGO','SEP','OCT','NOV','DIC']
INI=['E','F','M','A','M','J','J','A','S','O','N','D']
H0=d.t.min()
if len(corte)==7:   # mes calendario
    M=pd.Period(corte); FIN=(M+1).start_time
    d['p']=(M.ordinal-d.t.dt.to_period('M').apply(lambda x:x.ordinal)).astype(int)
    start=lambda k:(M-k).start_time
    end=lambda k:(M-k+1).start_time
    label=MESES[M.month-1].upper()+' '+str(M.year)
    prev_txt=MESES[(M-1).month-1]; unidad='mes'
    tag=lambda k:str(M-k)
else:               # ventana de 30 días que termina el día anterior al reporte
    FIN=pd.Timestamp(corte); W=timedelta(days=30)
    d['p']=((FIN-d.t)//W).where(d.t<FIN,-1).astype(int)
    start=lambda k:FIN-W*(k+1)
    end=lambda k:FIN-W*k
    a,b=start(0),FIN-timedelta(days=1)
    label=f"{a.day} {MES3[a.month-1]} – {b.day} {MES3[b.month-1]} {b.year}"
    prev_txt='los 30 días anteriores'; unidad='periodo'
    tag=lambda k:f"{(end(k)-timedelta(days=1)).day}/{(end(k)-timedelta(days=1)).month}"
cut=d[(d.t<FIN)&(d.p>=0)]
# Periodos completos: el historial del cliente empieza antes (o a lo más 2 días después) del inicio del periodo.
completo=lambda k: H0<=start(k)+timedelta(days=2)
n_prev=sum(1 for k in (1,2,3) if completo(k) and all(completo(j) for j in range(1,k+1)))
v=cut[cut.Operation=='Visit logged'].sort_values('t').copy(); v['k']=v.groupby('cli').cumcount()
def vm(k): return v[v.p==k]
def ing(k): return float(vm(k)['Purchase sum'].sum())
def tick(k): x=vm(k); return float(x['Purchase sum'].mean()) if len(x) else 0
# Registros: primer movimiento de cada teléfono. Si FULL_EXCEL está definido (Excel con historial completo),
# se usa solo para saber quién es nuevo; las ventas siguen saliendo del Excel principal.
FULL=os.environ.get('FULL_EXCEL')
if FULL:
    df=pd.read_excel(FULL); df['t']=pd.to_datetime(df['Created at']); df['cli']=df.Phone.astype(str)
else: df=d
firstt=df[df.t<FIN].groupby('cli').t.min()
def nuevos(k): return int(((firstt>=start(k))&(firstt<end(k))).sum())
clientes_antes=int((firstt<start(0)).sum())
def lbl(k): return MES3[(M-k).month-1] if len(corte)==7 else f"{start(k).day} {MES3[start(k).month-1]}"
nuevos_hist=[dict(label=lbl(k),n=nuevos(k)) for k in range(n_prev,-1,-1)]
cashmask=d.Operation.str.contains('cashback',case=False)&d.Operation.str.contains('redeem|spent|used|withdraw',case=False)
def cash(k):
    x=cut[(cut.p==k)&((cut.Operation=='Points redeemed')|cashmask.reindex(cut.index))]; return float(x.Amount.sum())
def desc(k): x=cut[(cut.p==k)&(cut.Operation=='Discount amount')]; return float(x.Amount.sum())
HAS_CASH=bool(((d.Operation=='Points redeemed')|cashmask).any()); HAS_DESC=bool((d.Operation=='Discount amount').any())
MODE='both' if HAS_CASH and HAS_DESC else 'cashback' if HAS_CASH else 'descuento' if HAS_DESC else 'recompensas'
def cnt(k):
    x=cut[cut.p==k]; return int(x.Operation.isin(['Coupon redeemed','Rewards redeemed','Stamps redeemed']).sum())
def prim(k): return cash(k) if MODE in ('both','cashback') else desc(k) if MODE=='descuento' else cnt(k)
def canjes(k):
    x=cut[cut.p==k]; return int(x.Operation.isin(['Coupon redeemed','Points redeemed','Rewards redeemed','Stamps redeemed']).sum())
# Comparaciones solo contra periodos que existen completos
prev=lambda f: f(1) if n_prev>=1 else None
avg=lambda f: sum(f(k) for k in range(1,n_prev+1))/n_prev if n_prev>=2 else None
o=vm(0)
g=o.groupby('cli').agg(n=('t','size'),gasto=('Purchase sum','sum'),nom=('nombre','first'))
bg=g.sort_values('gasto',ascending=False).iloc[0]; bv=g.sort_values(['n','gasto'],ascending=False).iloc[0]
rep_acum=float(v[v.k>0]['Purchase sum'].sum()); tot_acum=float(v['Purchase sum'].sum())
ks=[k for k in range(5,-1,-1) if k==0 or completo(k)]
rep_mes={tag(k):float(vm(k)[vm(k).k>0]['Purchase sum'].sum()) for k in ks}
med=float(o['Purchase sum'].median())
big=o[o['Purchase sum']>5*med].sort_values('Purchase sum',ascending=False)
oo=o.sort_values(['cli','t']).copy(); oo['dt']=oo.groupby('cli').t.diff().dt.total_seconds()/60
dob=oo[oo.dt<=10].sort_values('dt')
def row(r): return dict(fecha=r.t.strftime('%d %b · %H:%M'),monto=float(r['Purchase sum']),nombre=r.nombre,dt=float(r.get('dt',0) or 0))
caida_doble = n_prev>=2 and ing(1)>0 and ing(2)>0 and ing(0)<ing(1)*0.8 and ing(1)<ing(2)*0.8
out=dict(cliente=cliente,corte=corte,unidad=unidad,mes=corte,mes_label=label,mes_prev=prev_txt,pagado=pagado,n_prev=n_prev,
 periodo_inicio=str(start(0).date()),periodo_fin=str((end(0)-timedelta(days=1)).date()),
 ing=ing(0),ing_prev=prev(ing),ing_avg=avg(ing),acum=tot_acum,rep_acum=rep_acum,
 roi_rep=rep_acum/pagado,roi_tot=tot_acum/pagado,rep_mes=rep_mes,
 nuevos=nuevos(0),nuevos_prev=prev(nuevos),nuevos_avg=avg(nuevos),
 nuevos_hist=nuevos_hist,clientes_antes=clientes_antes,clientes_total=clientes_antes+nuevos(0),
 clientes=int(v.cli.nunique()),activos=int(o.cli.nunique()),
 ticket=tick(0),ticket_prev=prev(tick),ticket_avg=avg(tick),
 canje_mode=MODE,canje=prim(0),canje_prev=prev(prim),canje_avg=avg(prim),canje_cash=cash(0),canje_desc=desc(0),canje_n=cnt(0),canjes=canjes(0),canjes_prev=prev(canjes),canjes_avg=avg(canjes),
 caida_ingresos_dos_periodos=caida_doble,
 mejor_gasto=dict(nombre=bg.nom,gasto=float(bg.gasto),n=int(bg.n)),
 mejor_visitas=dict(nombre=bv.nom,gasto=float(bv.gasto),n=int(bv.n)),
 visitas=int(len(o)),mediana=med,n_big=int(len(big)),n_dob=int(len(dob)),
 top_big=row(big.iloc[0]) if len(big) else None,
 top_dob=row(dob.iloc[0]) if len(dob) else None)
warn=[]
if len(cliente)>26: warn.append('nombre de negocio largo')
if max(len(bg.nom),len(bv.nom))>24: warn.append('nombre de mejor cliente largo')
if not completo(0): warn.append('el periodo actual está incompleto: el historial empieza dentro de los 30 días')
if n_prev==0: warn.append('sin periodo anterior completo: el reporte no trae comparaciones')
elif n_prev==1: warn.append('solo 1 periodo anterior: se compara contra él, sin promedio')
out['warnings']=warn
json.dump(out,open(OUTJSON,'w'),ensure_ascii=False,indent=1,default=float)
print(json.dumps(out,ensure_ascii=False,indent=1,default=float))
