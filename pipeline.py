"""Rebuild analysis from the official v1.1 archive. All monetary units are INR."""
import argparse, hashlib, json, re, sqlite3, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

ROOT=Path(__file__).resolve().parent
START=pd.Timestamp("2026-08-03")
LAUNCH=pd.Timestamp("2026-09-28")
END=pd.Timestamp("2026-11-23") # exclusive order date; refunds may arrive afterward
ALIASES={'blr':'Bengaluru','bangalore':'Bengaluru','bengaluru':'Bengaluru',
         'mumbai':'Mumbai','bombay':'Mumbai','gurgaon':'Gurugram','gurugram':'Gurugram',
         'hyd':'Hyderabad','hyderabad':'Hyderabad'}
def save(df,name): df.to_csv(ROOT/'results'/f'{name}.csv',index=False)
def canon(s):
    out=s.str.strip().str.lower().map(ALIASES)
    assert out.notna().all(), f"Unknown city: {s[out.isna()].unique()}"
    return out
def ratio_stats(x,y,kind):
    # Each row = independently randomized customer. Ratio-of-sums delta method:
    # influence = (numerator - ratio * denominator) / mean(denominator).
    def estimate(a):
        num,den=a[:,0],a[:,1]
        r=num.sum()/den.sum()
        inf=(num-r*den)/den.mean()
        return r,inf.var(ddof=1)/len(a)
    f,vf=estimate(x); c,vc=estimate(y); delta=f-c; se=np.sqrt(vf+vc)
    z=delta/se if se else 0
    # Welch-Satterthwaite degrees of freedom; customer-level, not order-level.
    df=(vf+vc)**2/(vf**2/(len(x)-1)+vc**2/(len(y)-1)) if se else np.inf
    critical=stats.t.ppf(.975,df)
    return dict(metric=kind,free=f,control=c,difference=delta,ci_low=delta-critical*se,
                ci_high=delta+critical*se,p_value=2*stats.t.sf(abs(z),df),
                relative_lift_pct=(100*delta/c if c>0 and f>0 else np.nan),
                lift_ci_low_pct=(100*(np.exp(np.log(f/c)-critical*np.sqrt(vf/f**2+vc/c**2))-1) if c>0 and f>0 else np.nan),
                lift_ci_high_pct=(100*(np.exp(np.log(f/c)+critical*np.sqrt(vf/f**2+vc/c**2))-1) if c>0 and f>0 else np.nan))

def analysis(path):
    for x in ['results','data']: (ROOT/x).mkdir(exist_ok=True)
    with zipfile.ZipFile(path) as z:
        def csv(n):
            return pd.read_csv(z.open(n+'.csv'))
        o=csv('orders'); s=csv('stores'); r=csv('riders'); c=csv('customers'); a=csv('experiment_assignment')
        rider=csv('cost_rider_by_hour'); costs=json.load(z.open('cost_sheet.json'))
    audit={}; stages=[]
    def record(metric,value): audit[metric]=int(value)
    def stage(name,before,after,detail): stages.append(dict(issue=name,before=before,after=after,affected=before-after,fix=detail))
    raw=len(o); record('raw_rows',raw)
    record('raw_utc_rows',o.source_system.eq('legacy_pos').sum())
    record('raw_exact_duplicates',o.duplicated().sum())
    record('raw_noncanonical_city_rows',(o.city!=canon(o.city)).sum())
    record('raw_test_rows',o.is_test.sum())
    record('raw_refund_rows',o.status.eq('REFUNDED').sum())
    record('raw_cancelled_rows',o.status.eq('CANCELLED').sum())
    record('raw_missing_promo',o.promo_code.isna().sum())
    record('raw_missing_delivered_minutes',o.delivered_minutes.isna().sum())
    original_city=o.city.copy(); o['city']=canon(o.city)
    stage('City labels (raw noncanonical)',(original_city!=o.city).sum(),0,'Mapped aliases/case to 4 canonical cities; no row dropped.')
    utc=o.source_system.eq('legacy_pos')
    assert (utc==o.created_at.str.endswith('Z')).all()
    assert set(o.source_system)=={'app','legacy_pos'}
    # Parse both as wall-clock, then add 330 min ONLY to explicit UTC.
    o['ist']=pd.to_datetime(o.created_at,format='mixed',utc=True).dt.tz_localize(None)+pd.to_timedelta(utc.astype(int)*330,unit='min')
    naive=pd.to_datetime(o.created_at,format='mixed',utc=True).dt.hour
    record('raw_utc_hour_band_changes',(utc & ((naive<4)!=(o.ist.dt.hour<4))).sum())
    record('raw_utc_launch_boundary_changes',(utc & ((pd.to_datetime(o.created_at,format='mixed',utc=True).dt.tz_localize(None)>=LAUNCH)!=(o.ist>=LAUNCH))).sum())
    stage('UTC rows',int(utc.sum()),0,'Convert UTC to IST (+05:30); app timestamps already IST.')
    o=o.drop(columns=['created_at','source_system'])
    conflict=o[o.duplicated('order_id',keep=False)].groupby('order_id').nunique(dropna=False).gt(1).any(axis=1)
    assert not conflict.any(), 'Conflicting normalized duplicates need adjudication'
    before=len(o); o=o.drop_duplicates('order_id'); record('duplicate_rows',before-len(o))
    stage('Duplicate order IDs',before,len(o),'After canonicalization, duplicate IDs agree on every field; retain one.')
    before=len(o); o=o[~o.is_test].copy(); record('test_rows_removed',before-len(o))
    stage('Test rows',before,len(o),'Exclude is_test = True after deduplication.')
    for dim,key in [(s,'store_id'),(r,'rider_id'),(c,'customer_id'),(a,'customer_id'),(rider,'hour')]:
        assert dim[key].is_unique and dim[key].notna().all()
    assert set(a.customer_id)==set(c.customer_id)
    assert a.assigned_at.eq('2026-09-28').all()
    d=o[o.status.eq('DELIVERED')].copy()
    refunds=o[o.status.eq('REFUNDED')].copy()
    assert (refunds.gmv<0).all()
    assert refunds.order_id.str.endswith('-R').all()
    refunds['parent']=refunds.order_id.str.replace(r'-R$','',regex=True)
    record('orphan_refunds',(~refunds.parent.isin(d.order_id)).sum())
    assert audit['orphan_refunds']==0
    ref=refunds.groupby('parent').gmv.sum().mul(-1).rename('refund')
    d=d.merge(ref,left_on='order_id',right_index=True,how='left',validate='one_to_one')
    d['refund']=d.refund.fillna(0)
    record('refund_rows_linked',len(refunds)); record('cancelled_rows_removed',o.status.eq('CANCELLED').sum())
    stage('Refund events (not orders)',len(o),len(o)-len(refunds),'Strip -R, aggregate negative GMV as positive refund and attach to parent order; use parent time/city.')
    stage('Cancelled orders',len(o)-len(refunds),len(d),'Delivered status only.')
    assert d.order_id.is_unique and d.delivered_minutes.notna().all() and (d.gmv>0).all()
    assert (d.refund<=d.gmv+0.001).all()
    assert d.ist.between(START,END,inclusive='left').all()
    assert d.store_id.isin(s.store_id).all() and d.rider_id.isin(r.rider_id).all() and d.customer_id.isin(c.customer_id).all()
    assert d.city.eq(d.store_id.map(s.set_index('store_id').city)).all()
    assert d.city.eq(d.rider_id.map(r.set_index('rider_id').city)).all()
    assert d.city.eq(d.customer_id.map(c.set_index('customer_id').city)).all()
    d=d.merge(a[['customer_id','experiment_group']],on='customer_id',validate='many_to_one')
    d['hour']=d.ist.dt.hour
    d['band']=np.where(d.hour<4,'Night','Day')
    d['date']=d.ist.dt.normalize()
    d['week']=((d.date-START).dt.days//7+1).astype(int)
    d['on_time']=(d.delivered_minutes<=d.promised_minutes).astype(int)
    d['net_gmv']=d.gmv-d.refund
    # The given sheet explicitly defines revenue as 22%*(GMV-discount)+fee.
    # Alternative refund-adjusted margin is reported separately.
    d['net_revenue']=costs['gross_margin_on_goods']*(d.gmv-d.discount)+d.delivery_fee
    d['rider_cost']=d.hour.map(rider.set_index('hour').rider_cost_per_order)
    assert d.rider_cost.notna().all()
    d['packaging']=costs['packaging_cost_per_order']
    d['variable_cm']=d.net_revenue-d.rider_cost-d.packaging
    d['variable_cm_refund_adjusted']=d.variable_cm-costs['gross_margin_on_goods']*d.refund
    nights=d[(d.ist>=LAUNCH)&(d.band=='Night')]
    assert nights.store_id.isin(s.loc[s.night_enabled,'store_id']).all()
    # Complete calendar, not just orders (56 dates x 16 enabled stores).
    grid=s[s.night_enabled][['store_id','city']].merge(pd.DataFrame({'date':pd.date_range(LAUNCH,END-pd.Timedelta(days=1))}),how='cross')
    grid=grid.merge(nights.groupby(['store_id','date']).size().rename('n').reset_index(),on=['store_id','date'],how='left')
    grid['n']=grid.n.fillna(0).astype(int)
    grid['cost']=costs['night_store_cost_per_store_per_night_inr']
    grid['week']=((grid.date-START).dt.days//7+1).astype(int)
    grid['per_order']=grid.cost/grid.n.replace(0,np.nan)
    d=d.merge(grid[['store_id','date','per_order']],on=['store_id','date'],how='left',validate='many_to_one')
    d['store_alloc']=np.where((d.band=='Night')&(d.ist>=LAUNCH),d.per_order.fillna(0),0)
    d['cm']=d.variable_cm-d.store_alloc
    d['cm_refund_adjusted']=d.variable_cm_refund_adjusted-d.store_alloc
    record('clean_delivered_rows',len(d)); record('store_nights',len(grid));record('idle_store_nights',grid.n.eq(0).sum())
    record('post_launch_orders',d.ist.ge(LAUNCH).sum());record('night_orders',len(nights))
    record('missing_clean_delivered_minutes',d.delivered_minutes.isna().sum())
    record('clean_no_promo',d.promo_code.isna().sum())
    assert np.isclose(d.store_alloc.sum()+grid.loc[grid.n==0,'cost'].sum(),grid.cost.sum())
    assert raw==audit['duplicate_rows']+audit['test_rows_removed']+audit['refund_rows_linked']+audit['cancelled_rows_removed']+len(d)
    assert np.isclose(d.refund.sum(),-refunds.gmv.sum())
    save(pd.DataFrame(stages),'cleaning_audit')
    auditdf=pd.DataFrame(audit.items(),columns=['metric','value']); save(auditdf,'audit_counts')
    save(raw_city:=pd.DataFrame({'raw_label':original_city,'canonical':canon(original_city)}).value_counts().rename('rows').reset_index(),'city_mapping')
    conn=sqlite3.connect(ROOT/'results'/'analysis.sqlite')
    for name,df in [('orders',d),('assignments',a),('store_nights',grid),('audit',auditdf)]:
        df.to_sql(name,conn,if_exists='replace',index=False)
    conn.execute("DROP VIEW IF EXISTS launch_orders")
    conn.execute("CREATE VIEW launch_orders AS SELECT * FROM orders WHERE ist >= '2026-09-28'")
    queries=[]; answers={}
    for stmt in re.split(r'(?=-- Q\d\d)',(ROOT/'sql'/'answers.sql').read_text()):
        if not stmt.strip(): continue
        q=re.search(r'Q(\d\d)',stmt).group(1)
        ans=pd.read_sql_query(stmt,conn); ans.to_csv(ROOT/'results'/f'q{q}.csv',index=False)
        rendered=ans.to_dict(orient='records');answers[q]=rendered
        queries.append({'question':q,'answer':json.dumps(rendered,ensure_ascii=False),'query':stmt.strip()})
    save(pd.DataFrame(queries),'answer_table')
    conn.close()
    (ROOT/'results'/'answers.json').write_text(json.dumps(answers,indent=2))
    post=d[d.ist>=LAUNCH].copy()
    # Cost build-up incl. idle overhead = city/week calendar totals, not counted twice.
    def economics(keys):
        x=post.groupby(keys).agg(orders=('order_id','size'),gmv=('gmv','sum'),refund=('refund','sum'),discount=('discount','sum'),fees=('delivery_fee','sum'),net_revenue=('net_revenue','sum'),rider=('rider_cost','sum'),packaging=('packaging','sum'),store_cost=('store_alloc','sum'),variable_cm=('variable_cm','sum'),cm=('cm','sum'),cm_refund_adjusted=('cm_refund_adjusted','sum')).reset_index()
        idle=grid[grid.n.eq(0)].assign(band='Night')
        if 'hour' in keys:
            # Idle costs are shared across four hours for hourly view.
            idle=idle.merge(pd.DataFrame({'hour':range(4)}),how='cross');idle['cost']/=4
        add=idle.groupby(keys).cost.sum().rename('idle_cost').reset_index()
        x=x.merge(add,on=keys,how='outer').fillna(0)
        x['store_cost']+=x.idle_cost; x['cm']-=x.idle_cost; x['cm_refund_adjusted']-=x.idle_cost
        x['cm_per_order']=x.cm/x.orders.replace(0,np.nan)
        x['refund_adjusted_cm_per_order']=x.cm_refund_adjusted/x.orders.replace(0,np.nan)
        x['break_even_orders']=np.where(x.variable_cm>0,x.store_cost/(x.variable_cm/x.orders.replace(0,np.nan)),np.nan)
        return x
    for keys,n in [(['band'],'economics_band'),(['city','band'],'economics_city'),(['city','hour'],'economics_hour'),(['week','band'],'economics_week')]:
        save(economics(keys),n)
    # Experiment: assignment-level inference, no conditioning on activity for ITT.
    au=a.merge(c[['customer_id','city','signup_date']],on='customer_id',validate='one_to_one')
    baseline=d[d.ist<LAUNCH].groupby('customer_id').agg(pre_orders=('order_id','size'),pre_gmv=('gmv','sum'))
    u=au.merge(baseline,on='customer_id',how='left').fillna({'pre_orders':0,'pre_gmv':0})
    u['one']=1;u['signup_days']=(LAUNCH-pd.to_datetime(u.signup_date)).dt.days
    n=post[post.band.eq('Night')];day=post[post.band.eq('Day')]
    for sub,prefix in [(n,'night'),(day,'day'),(post,'all')]:
        ag=sub.groupby('customer_id').agg(orders=('order_id','size'),gmv=('gmv','sum'),var_cm=('variable_cm','sum'),full_cm=('cm','sum'))
        u=u.merge(ag.add_prefix(prefix+'_'),on='customer_id',how='left')
        cols=[prefix+'_'+x for x in ag.columns];u[cols]=u[cols].fillna(0)
        u[prefix+'_converted']=(u[prefix+'_orders']>0).astype(int)
    groups=u.groupby('experiment_group')
    f=groups.get_group('free_delivery');ct=groups.get_group('control')
    srm=stats.chisquare([len(f),len(ct)]); contingency=pd.crosstab(u.city,u.experiment_group); chi=stats.chi2_contingency(contingency)
    balance=[{'check':'50/50 assignment (SRM)','free':len(f),'control':len(ct),'statistic':srm.statistic,'p_value':srm.pvalue},
             {'check':'City x group (chi-square)','free':len(f),'control':len(ct),'statistic':chi.statistic,'p_value':chi.pvalue}]
    for col in ['pre_orders','pre_gmv','signup_days']:
        tt=stats.ttest_ind(f[col],ct[col],equal_var=False)
        sd=np.sqrt((f[col].var()+ct[col].var())/2)
        balance.append({'check':col,'free':f[col].mean(),'control':ct[col].mean(),'statistic':(f[col].mean()-ct[col].mean())/sd,'p_value':tt.pvalue})
    save(pd.DataFrame(balance),'randomization');save(contingency.reset_index(),'city_balance')
    # Sensitivity: regression adjustment for observed age imbalance and prior behavior.
    # HC2 robust standard errors (one observation per assigned user).
    X=np.column_stack([np.ones(len(u)),u.experiment_group.eq('free_delivery').astype(float),
                       u.pre_orders-u.pre_orders.mean(),(u.signup_days-u.signup_days.mean())/365,
                       pd.get_dummies(u.city,drop_first=True,dtype=float).to_numpy()])
    inv=np.linalg.inv(X.T@X); leverage=np.einsum('ij,jk,ik->i',X,inv,X)
    adj=[]
    for col in ['night_orders','night_var_cm','all_var_cm']:
        y=u[col].to_numpy(); b=inv@X.T@y; res=y-X@b
        cov=inv@(X.T@((res**2/(1-leverage))[:,None]*X))@inv
        se=np.sqrt(cov[1,1]); t=stats.t.ppf(.975,len(u)-X.shape[1]); adj.append({'metric':col,'adjusted_difference':b[1],'ci_low':b[1]-t*se,'ci_high':b[1]+t*se,'p_value':2*stats.t.sf(abs(b[1]/se),len(u)-X.shape[1])})
    save(pd.DataFrame(adj),'experiment_adjusted')
    fee_bad=((n.experiment_group.eq('free_delivery') & n.delivery_fee.ne(0))|(n.experiment_group.eq('control') & n.delivery_fee.ne(25))).sum()
    record('night_fee_noncompliance_orders',fee_bad)
    save(pd.DataFrame(audit.items(),columns=['metric','value']),'audit_counts')
    with sqlite3.connect(ROOT/'results'/'analysis.sqlite') as con: pd.DataFrame(audit.items(),columns=['metric','value']).to_sql('audit',con,if_exists='replace',index=False)
    metrics=[('Night conversion','night_converted','one'),('Night frequency / assigned user','night_orders','one'),
             ('Night AOV (ratio of sums)','night_gmv','night_orders'),('Night variable CM / assigned user','night_var_cm','one'),
             ('Night variable CM / order','night_var_cm','night_orders'),('Night full CM / order (descriptive allocation)','night_full_cm','night_orders'),
             ('Day frequency / assigned user','day_orders','one'),('Day conversion','day_converted','one'),
             ('All-hours variable CM / assigned user','all_var_cm','one')]
    exp=pd.DataFrame([ratio_stats(f[[num,den]].to_numpy(),ct[[num,den]].to_numpy(),label) for label,num,den in metrics])
    save(exp,'experiment')
    weekly=[]
    for w in range(9,17):
        nw=n[n.week==w].groupby('customer_id').size()
        u[str(w)]=u.customer_id.map(nw).fillna(0)
        ff=u[u.experiment_group.eq('free_delivery')];cc=u[u.experiment_group.eq('control')]
        weekly.append({'week':w,**ratio_stats(ff[[str(w),'one']].to_numpy(),cc[[str(w),'one']].to_numpy(),f'Week {w}')})
    save(pd.DataFrame(weekly),'novelty')
    u['early']=u[['9','10','11','12']].mean(axis=1);u['late']=u[['13','14','15','16']].mean(axis=1);u['change']=u.late-u.early
    ff=u[u.experiment_group.eq('free_delivery')];cc=u[u.experiment_group.eq('control')]
    save(pd.DataFrame([ratio_stats(ff[['change','one']].to_numpy(),cc[['change','one']].to_numpy(),'Late minus early treatment effect (weekly)')]),'novelty_test')
    u['night_user']=u.night_orders.gt(0)
    spill=u.groupby('night_user').agg(users=('one','sum'),pre_day_orders_per_user=('pre_orders','mean'),post_day_orders_per_user=('day_orders','mean')).reset_index()
    spill['change']=spill.post_day_orders_per_user-spill.pre_day_orders_per_user
    save(spill,'day_spillover')
    # Simple drift vs mean of last 4, rolling-origin backtest on weeks 13..16.
    series=n.groupby('week').size().reindex(range(9,17),fill_value=0).to_numpy(dtype=float)
    def predict(hist,h,method):
        if method=='last4_mean': return np.repeat(hist[-4:].mean(),h)
        return np.maximum(0,hist[-1]+np.arange(1,h+1)*(hist[-1]-hist[0])/(len(hist)-1))
    scores=[]
    for method in ['last4_mean','drift']:
        errs=np.array([series[i]-predict(series[:i],1,method)[0] for i in range(4,8)])
        scores.append(dict(method=method,mae=np.abs(errs).mean(),rmse=np.sqrt(np.mean(errs**2))))
    score=pd.DataFrame(scores).sort_values('mae');save(score,'forecast_validation')
    method=score.iloc[0].method;fc=predict(series,4,method)
    # Heuristic scenario range (not calibrated 95% interval); tiny backtest sample.
    rmse=score.iloc[0].rmse;h=np.arange(1,5)
    save(pd.DataFrame({'week':range(17,21),'week_start':pd.date_range(END,periods=4,freq='7D'),'forecast':np.rint(fc).astype(int),'low_scenario':np.maximum(0,np.rint(fc-1.96*rmse*np.sqrt(h))).astype(int),'high_scenario':np.rint(fc+1.96*rmse*np.sqrt(h)).astype(int),'method':method}),'forecast')
    # Dashboard extract: no raw IDs, precise timestamps, rider, or promo codes.
    # Stable pseudonymous customer key for exact distinct/repeat metrics under filters.
    rng=np.random.default_rng(2026); lookup=dict(zip(sorted(c.customer_id),rng.permutation(len(c))))
    d['customer_key']=d.customer_id.map(lookup).astype('int32')
    cols=['customer_key','city','store_id','week','hour','band','experiment_group','gmv','refund','discount','delivery_fee','net_revenue','rider_cost','packaging','variable_cm','store_alloc','cm','cm_refund_adjusted','on_time']
    d[cols].to_parquet(ROOT/'data'/'dashboard_orders.parquet',index=False,compression='zstd')
    grid[['city','store_id','week','n','cost']].to_parquet(ROOT/'data'/'store_nights.parquet',index=False,compression='zstd')
    u[['city','experiment_group']].value_counts().rename('assigned_users').reset_index().to_csv(ROOT/'data'/'assigned_users.csv',index=False)
    metadata={'source_sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),'raw_rows':raw,'start':str(START.date()),'launch':str(LAUNCH.date()),'end_exclusive':str(END.date()),'cost_sheet':costs,'tests':'All assertions passed'}
    (ROOT/'results'/'metadata.json').write_text(json.dumps(metadata,indent=2))
    print(json.dumps(answers,indent=2));print(exp.to_string(index=False));print(score)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--zip',required=True,type=Path);args=p.parse_args();analysis(args.zip)
