import unittest, json
from pathlib import Path
import pandas as pd
import numpy as np
from metrics import filter_orders,idle_cost,summarize
ROOT=Path(__file__).resolve().parents[1]
class TestProject(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=pd.read_parquet(ROOT/'data/dashboard_orders.parquet')
        cls.grid=pd.read_parquet(ROOT/'data/store_nights.parquet')
        cls.a=pd.read_csv(ROOT/'data/assigned_users.csv')
        cls.ans=json.loads((ROOT/'results/answers.json').read_text())
        cls.cities=list(cls.d.city.unique());cls.groups=list(cls.d.experiment_group.unique())
    def test_counts(self):
        self.assertEqual(len(self.d),316981)
        self.assertEqual(self.a.assigned_users.sum(),42000)
        self.assertEqual(len(self.grid),16*56)
        self.assertAlmostEqual(self.grid.cost.sum(),2060800)
        self.assertAlmostEqual(self.d.store_alloc.sum(),self.grid.cost.sum())
    def test_q3_to_q9_dashboard_reconciliation(self):
        post=self.d[self.d.week>=9]
        self.assertAlmostEqual(100*post.band.eq('Night').mean(),self.ans['03'][0]['night_share_pct'],places=3)
        for band in ['Day','Night']:
            part=filter_orders(self.d,self.cities,[band],range(9,17),self.groups)
            cost=idle_cost(self.grid,self.a,self.cities,[band],range(9,17),self.groups)
            k=summarize(part,cost)
            for q,col,metric in [('04','aov','aov'),('05','on_time_pct','on_time'),('06','cm_per_order','cm_order'),('09','refund_pct','refund_rate')]:
                expected=next(a[col] for a in self.ans[q] if a['band']==band)
                self.assertAlmostEqual(k[metric],expected,places=3)
            if band=='Night': self.assertAlmostEqual(k['repeat'],self.ans['08'][0]['repeat_pct'],places=3)
    def test_q2_net_gmv(self):
        p=self.d[self.d.week>=9]
        for row in self.ans['02']:
            s=p[p.city==row['city']]
            self.assertAlmostEqual((s.gmv-s.refund).sum(),row['net_gmv'],places=2)
    def test_empty_store_night_still_costs(self):
        fake=pd.DataFrame([{'city':'Mumbai','store_id':'S','week':9,'n':0,'cost':2300}])
        self.assertEqual(idle_cost(fake,self.a,['Mumbai'],['Night'],[9],self.groups),2300)
        self.assertEqual(idle_cost(fake,self.a,['Mumbai'],['Day'],[9],self.groups),0)
        self.assertAlmostEqual(sum(idle_cost(fake,self.a,['Mumbai'],['Night'],[9],[g]) for g in self.groups),2300)
    def test_empty_selection(self):
        self.assertTrue(np.isnan(summarize(self.d.iloc[:0])['cm_order']))
    def test_experiment_denominator(self):
        for row in self.ans['12']:
            g=row['experiment_group']; n=len(self.d[(self.d.week>=9)&(self.d.band=='Night')&(self.d.experiment_group==g)])
            users=self.a.loc[self.a.experiment_group==g,'assigned_users'].sum()
            self.assertEqual(n,row['night_orders'])
            self.assertAlmostEqual(n/users,row['per_user'],places=5)
if __name__=='__main__':unittest.main()
