
import streamlit as st
import pandas as pd
from pathlib import Path
P=Path(__file__).resolve().parent
st.set_page_config(page_title="Zippto Night Owl",layout="wide")
@st.cache_data
def load():
 from pipeline import load
 return load()[:3]
o,a,g=load()
o=o[o.launch==1].copy()
st.title("Zippto | Night Owl economics")
st.caption("28 Sep–22 Nov 2026 • IST • delivered orders; refunds linked to original orders")
o['band']=o.night.map({1:'Night',0:'Day'})
f=st.sidebar
cities=f.multiselect('City',sorted(o.city.unique()),default=sorted(o.city.unique()))
bands=f.multiselect('Hour band',['Night','Day'],default=['Night','Day'])
weeks=f.multiselect('Week (0 = launch week)',sorted(o.week.unique()),default=sorted(o.week.unique()))
groups=f.multiselect('Experiment group',sorted(o.experiment_group.dropna().unique()),default=sorted(o.experiment_group.dropna().unique()))
x=o[o.city.isin(cities)&o.band.isin(bands)&o.week.isin(weeks)&o.experiment_group.isin(groups)].copy()
if x.empty: st.info('No orders match.'); st.stop()
# Empty store-night costs are shared overhead, not attributable to experiment arms.
# Include them only for unfiltered experiment groups; no zero nights in supplied data.
empty=g[(g.n==0)&g.city.isin(cities)].copy()
if len(empty):
 empty['week']=(pd.to_datetime(empty.date)-pd.Timestamp('2026-09-28')).dt.days//7
 empty=empty[empty.week.isin(weeks)]
extra=empty.cost.sum() if 'Night' in bands and len(groups)==2 else 0
n=len(x); margin=(x.margin.sum()-extra)/n
u=x[x.night==1].groupby('customer_id').size()
cols=st.columns(6)
for c,label,val in zip(cols,['Orders','GMV','AOV','Margin/order','Night repeat','On-time'],[f'{n:,}',f'₹{x.gmv.sum():,.0f}',f'₹{x.gmv.mean():,.2f}',f'₹{margin:,.2f}',f'{(u>=2).mean():.1%}' if len(u) else 'N/A',f'{x.ontime.mean():.1%}']): c.metric(label,val)
st.caption('Margin includes allocated fixed night costs; repeat = customers with 2+ night orders / customers with ≥1 night order in selection. GMV before refunds; net GMV shown separately.')
def summary(keys):
 z=x.groupby(keys,dropna=False).agg(orders=('order_id','size'),gmv=('gmv','sum'),net_gmv=('net_gmv','sum'),margin=('margin','sum'),on_time=('ontime','mean')).reset_index()
 z['aov']=z.gmv/z.orders
 z['margin_per_order']=z.margin/z.orders
 return z
st.subheader('City and hour band')
z=summary(['city','band']); st.dataframe(z,use_container_width=True)
st.bar_chart(z.pivot(index='city',columns='band',values='margin_per_order'))
st.subheader('Weekly trend')
z=summary(['week','band']); st.line_chart(z.pivot(index='week',columns='band',values='margin_per_order'))
st.subheader('Drill-down')
city=st.selectbox('City detail',cities)
st.dataframe(x[x.city==city].groupby(['week','hour','experiment_group']).agg(orders=('order_id','size'),gmv=('gmv','sum'),margin=('margin','sum'),on_time=('ontime','mean')).reset_index(),use_container_width=True)
