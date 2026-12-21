"""Dashboard calculations shared by tests. All aggregation uses sums / counts."""
import numpy as np
import pandas as pd

def filter_orders(d,cities,bands,weeks,groups,stores=None):
    mask=d.city.isin(cities)&d.band.isin(bands)&d.week.isin(weeks)&d.experiment_group.isin(groups)
    if stores is not None: mask &= d.store_id.isin(stores)
    return d.loc[mask]

def idle_cost(grid,assigned,cities,bands,weeks,groups,stores=None):
    if 'Night' not in bands: return 0.
    idle=grid[(grid.n==0)&grid.city.isin(cities)&grid.week.isin(weeks)]
    if stores is not None: idle=idle[idle.store_id.isin(stores)]
    # Idle store-nights have no customers. For group filter allocate by assigned
    # city shares, explicitly labeled as an accounting convention, not a causal cost.
    share=assigned[assigned.experiment_group.isin(groups)].groupby('city').assigned_users.sum()/assigned.groupby('city').assigned_users.sum()
    return float((idle.cost * idle.city.astype(object).map(share).astype(float).fillna(0.0)).sum())

def summarize(d,idle=0):
    n=len(d); g=d.gmv.sum(); customer_counts=d.groupby('customer_key').size()
    return dict(orders=n,gmv=g,net_gmv=g-d.refund.sum(),aov=g/n if n else np.nan,
                cm=(d.cm.sum()-idle),cm_order=(d.cm.sum()-idle)/n if n else np.nan,
                repeat=100*customer_counts.ge(2).mean() if len(customer_counts) else np.nan,
                on_time=100*d.on_time.mean() if n else np.nan,
                refund_rate=100*d.refund.sum()/g if g else np.nan,
                customers=len(customer_counts),refund=d.refund.sum(),discount=d.discount.sum(),
                revenue=d.net_revenue.sum(),rider=d.rider_cost.sum(),packaging=d.packaging.sum(),
                store_cost=d.store_alloc.sum()+idle)
