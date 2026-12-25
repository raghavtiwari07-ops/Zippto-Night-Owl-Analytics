
from pathlib import Path
import pandas as pd, numpy as np, sqlite3, json
from scipy import stats
P=Path(__file__).resolve().parent
OUT=P/'outputs'; OUT.mkdir(exist_ok=True)
def load():
 d=pd.read_csv(P/'orders.csv')
 raw=len(d); dup=int(d.duplicated('order_id').sum()); utc=int(d.created_at.str.endswith('Z').sum())
 d['ts']=pd.to_datetime(d.created_at,format='mixed',utc=True).dt.tz_convert('Asia/Kolkata').dt.tz_localize(None)
 # naive app timestamps are IST; legacy Z timestamps are UTC
 d.loc[~d.created_at.str.endswith('Z'),'ts']=pd.to_datetime(d.loc[~d.created_at.str.endswith('Z'),'created_at'],format='mixed')
 d['city']=d.city.str.strip().str.lower().replace({'bombay':'mumbai','bangalore':'bengaluru','blr':'bengaluru','gurgaon':'gurugram','hyd':'hyderabad'}).str.title()
 d=d.drop_duplicates('order_id').copy()
 audit={'raw':raw,'duplicate_rows_removed':dup,'utc_raw':utc,'unique':len(d),'test_unique':int(d.is_test.sum()),'status_after_dedup':d.status.value_counts().to_dict()}
 d=d[~d.is_test].copy()
 ref=d[d.status=='REFUNDED'].copy()
 ref['parent']=ref.order_id.str.removesuffix('-R')
 refunds=ref.groupby('parent').gmv.sum()
 o=d[d.status=='DELIVERED'].copy()
 o['refund']=(-o.order_id.map(refunds).fillna(0))
 o['net_gmv']=o.gmv-o.refund
 o['hour']=o.ts.dt.hour
 o['night']=(o.hour<4).astype(int)
 o['date']=o.ts.dt.strftime('%Y-%m-%d')
 o['week']=((o.ts-pd.Timestamp('2026-09-28')).dt.days//7).astype(int)
 o['launch']=(o.ts>=pd.Timestamp('2026-09-28')).astype(int)
 o['ontime']=(o.delivered_minutes<=o.promised_minutes).astype(int)
 costs=pd.read_csv(P/'cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
 o['rider_cost']=o.hour.map(costs)
 # 22% on GMV less discount and refunded GMV; delivery fee retained on delivered orders.
 o['revenue']=.22*(o.gmv-o.discount-o.refund)+o.delivery_fee
 o['variable_margin']=o.revenue-o.rider_cost-7
 a=pd.read_csv(P/'experiment_assignment.csv')
 o=o.merge(a[['customer_id','experiment_group']],on='customer_id',how='left',validate='many_to_one')
 s=pd.read_csv(P/'stores.csv')
 # Every enabled store-night, including zero orders. Allocate fixed cost equally to night orders.
 start=pd.Timestamp('2026-09-28'); end=pd.Timestamp('2026-11-23')
 dates=pd.date_range(start,end-pd.Timedelta(days=1))
 grid=pd.MultiIndex.from_product([s.loc[s.night_enabled,'store_id'],dates.strftime('%Y-%m-%d')],names=['store_id','date']).to_frame(index=False)
 counts=o[(o.launch==1)&(o.night==1)].groupby(['store_id','date']).size().rename('n').reset_index()
 grid=grid.merge(counts,how='left').fillna({'n':0}).merge(s[['store_id','city']],on='store_id')
 grid['cost']=2300.
 o=o.merge(grid[['store_id','date','n']],on=['store_id','date'],how='left')
 o['fixed_alloc']=np.where((o.launch==1)&(o.night==1)&(o.n>0),2300/o.n,0)
 o['margin']=o.variable_margin-o.fixed_alloc
 audit.update(delivered=len(o),refund_rows_unique=len(ref),zero_store_nights=int((grid.n==0).sum()),store_nights=len(grid),unmatched_night_orders=int(((o.launch==1)&(o.night==1)&o.n.isna()).sum()))
 return o,a,grid,audit
def run():
 o,a,g,audit=load()
 db=sqlite3.connect(OUT/'analysis.sqlite')
 pd.read_csv(P/'orders.csv').to_sql('raw_orders',db,if_exists='replace',index=False); o.to_sql('orders',db,if_exists='replace',index=False); a.to_sql('assignments',db,if_exists='replace',index=False); g.to_sql('store_nights',db,if_exists='replace',index=False)
 pd.DataFrame([audit]).to_json(OUT/'audit.json',orient='records',indent=2)
 # fixed cost of empty nights is included at aggregate level, not assigned to individual orders.
 queries=[
 "SELECT COUNT(*) AS delivered_orders FROM orders",
 "SELECT city, ROUND(SUM(net_gmv),2) AS net_gmv FROM orders WHERE launch=1 GROUP BY city ORDER BY net_gmv DESC",
 "SELECT 100.0*SUM(night)/COUNT(*) AS night_share_pct FROM orders WHERE launch=1",
 "SELECT night, AVG(gmv) AS aov FROM orders WHERE launch=1 GROUP BY night",
 "SELECT night, 100.0*AVG(ontime) AS ontime_pct FROM orders WHERE launch=1 GROUP BY night",
 "SELECT night, (SUM(margin)-CASE WHEN night=1 THEN COALESCE((SELECT SUM(cost) FROM store_nights WHERE n=0),0) ELSE 0 END)/COUNT(*) AS margin_per_order FROM orders WHERE launch=1 GROUP BY night",
 "SELECT city,(SUM(margin)-COALESCE((SELECT SUM(cost) FROM store_nights g WHERE g.n=0 AND g.city=o.city),0))/COUNT(*) AS margin_per_night_order FROM orders o WHERE launch=1 AND night=1 GROUP BY city ORDER BY margin_per_night_order LIMIT 1",
 "SELECT 100.0*SUM(CASE WHEN n>=2 THEN 1 ELSE 0 END)/COUNT(*) AS repeat_pct FROM (SELECT customer_id,COUNT(*) n FROM orders WHERE launch=1 AND night=1 GROUP BY customer_id)",
 "SELECT night,100.0*SUM(refund)/SUM(gmv) AS refund_pct FROM orders WHERE launch=1 GROUP BY night",
 "SELECT COUNT(*)-COUNT(DISTINCT order_id) AS duplicate_rows_removed FROM raw_orders",
 "SELECT COUNT(*) AS raw_utc_rows FROM raw_orders WHERE created_at LIKE '%Z'",
 "SELECT experiment_group, SUM(COALESCE(n,0))*1.0/COUNT(*) AS night_orders_per_user FROM (SELECT a.customer_id,a.experiment_group,COUNT(o.order_id) n FROM assignments a LEFT JOIN orders o ON a.customer_id=o.customer_id AND o.launch=1 AND o.night=1 GROUP BY a.customer_id,a.experiment_group) GROUP BY experiment_group"
 ]
 q12=queries[-1]
 queries[-1]="WITH rates AS ("+q12+") SELECT MAX(CASE WHEN experiment_group='free_delivery' THEN night_orders_per_user END) AS free_rate, MAX(CASE WHEN experiment_group='control' THEN night_orders_per_user END) AS control_rate, 100.0*(MAX(CASE WHEN experiment_group='free_delivery' THEN night_orders_per_user END)/MAX(CASE WHEN experiment_group='control' THEN night_orders_per_user END)-1) AS lift_pct FROM rates"
 answers=[]
 for i,q in enumerate(queries,1):
  v=pd.read_sql_query(q,db)
  ans=v.to_json(orient='records')
  answers.append({'question':i,'answer':ans,'query':q})
 pd.DataFrame(answers).to_csv(OUT/'answers.csv',index=False)
 (OUT/'queries.sql').write_text('\n\n'.join('-- Q%d\n%s;'%(i,q) for i,q in enumerate(queries,1)))
 # export dashboard data (aggregated; no customer identifiers)
 x=o[o.launch==1].copy()
 x['band']=np.where(x.night==1,'night','day')
 agg=x.groupby(['city','band','week','experiment_group'],dropna=False).agg(orders=('order_id','size'),gmv=('gmv','sum'),net_gmv=('net_gmv','sum'),margin=('margin','sum'),ontime=('ontime','sum'),refund=('refund','sum')).reset_index()
 # empty-night costs retained separately for correct filtering and display
 agg.to_csv(OUT/'dashboard.csv',index=False)
 g[g.n==0].to_csv(OUT/'empty_nights.csv',index=False)
 # experiment ITT: all assigned users, including zero orders; user-level Welch CI
 u=a[['customer_id','experiment_group']].copy()
 for band in ['night','day']:
  z=x[x.band==band].groupby('customer_id').agg(n=('order_id','size'),gmv=('gmv','sum'),margin=('margin','sum'))
  u=u.merge(z.add_prefix(band+'_'),left_on='customer_id',right_index=True,how='left')
 for c in u.columns[2:]: u[c]=u[c].fillna(0)
 def compare(col):
  f=u.loc[u.experiment_group=='free_delivery',col]; c=u.loc[u.experiment_group=='control',col]
  diff=f.mean()-c.mean(); se=np.sqrt(f.var(ddof=1)/len(f)+c.var(ddof=1)/len(c))
  df=(f.var(ddof=1)/len(f)+c.var(ddof=1)/len(c))**2/((f.var(ddof=1)/len(f))**2/(len(f)-1)+(c.var(ddof=1)/len(c))**2/(len(c)-1))
  t=stats.t.ppf(.975,df)
  return dict(free=float(f.mean()),control=float(c.mean()),difference=float(diff),ci95=[float(diff-t*se),float(diff+t*se)],p=float(stats.ttest_ind(f,c,equal_var=False).pvalue),lift_pct=float(100*diff/c.mean()) if c.mean()!=0 else None)
 exp={c:compare(c) for c in ['night_n','day_n','night_margin','day_margin']}
 for b in ['night','day']:
  exp[b+'_conversion']=compare(b+'_n') if False else None
  u[b+'_converted']=(u[b+'_n']>0).astype(int)
  exp[b+'_conversion']=compare(b+'_converted')
 # Ratio-of-sums AOV: user-clustered delta-method standard errors.
 for b in ['night','day']:
  def ratio(group):
   v=u[u.experiment_group==group]; n=v[b+'_n'].to_numpy(); y=v[b+'_gmv'].to_numpy()
   r=y.sum()/n.sum(); se=np.std(y-r*n,ddof=1)/np.sqrt(len(n))/n.mean()
   return r,se
  f,sf=ratio('free_delivery'); c,sc=ratio('control'); se=np.sqrt(sf**2+sc**2)
  exp[b+'_aov']={'free':float(f),'control':float(c),'difference':float(f-c),'ci95':[float(f-c-1.96*se),float(f-c+1.96*se)],'p':float(2*stats.norm.sf(abs((f-c)/se)))}
 exp['assignment_counts']=a.experiment_group.value_counts().to_dict()
 exp['srm_p']=float(stats.chisquare(a.experiment_group.value_counts().values).pvalue)
 exp['weekly_night_orders_per_assigned']=x[x.night==1].groupby(['week','experiment_group']).size().rename('orders').reset_index().merge(a.experiment_group.value_counts().rename('assigned'),left_on='experiment_group',right_index=True).assign(rate=lambda v:v.orders/v.assigned).to_dict('records')
 (OUT/'experiment.json').write_text(json.dumps(exp,indent=2))
 print(pd.DataFrame(answers)[['question','answer']].to_string(index=False))
 return audit,answers,exp
if __name__=='__main__': run()
