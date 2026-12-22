from pathlib import Path
import json
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from metrics import filter_orders,idle_cost,summarize

ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title="Zippto | Night Owl intelligence",page_icon="🌙",layout="wide")
NAVY="#1E293B";TEAL="#55821C";AMBER="#FF6B00";RED="#D93848";BLUE="#3B5BDB";MUTED="#64748B"
BAND={"Day":TEAL,"Night":AMBER};GROUP={"control":MUTED,"free_delivery":AMBER}

st.markdown("""
<style>
    /* Olive Green Sidebar */
    [data-testid="stSidebar"] {
        background-color: #55821C !important;
        color: #FFFFFF !important;
    }
    [data-testid="stSidebar"] * {
        color: #FFFFFF !important;
    }
    [data-testid="stSidebar"] .stRadio > div[role="radiogroup"] > label {
        background-color: transparent;
        border-radius: 10px;
        padding: 8px 12px;
        margin-bottom: 4px;
        transition: background-color 0.2s;
    }
    [data-testid="stSidebar"] .stRadio > div[role="radiogroup"] > label:has(input:checked) {
        background-color: #FF6B00 !important;
        font-weight: 600;
    }
    [data-testid="stSidebar"] [data-baseweb="select"] > div {
        background-color: rgba(255,255,255,0.14) !important;
        border-color: rgba(255,255,255,0.25) !important;
    }
    /* Main Canvas & Cards */
    .stApp {
        background-color: #F5F6FA;
    }
    /* 4 Vibrant KPI Cards */
    div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="stColumn"]:nth-child(1) [data-testid="stMetric"] {
        background: linear-gradient(135deg, #FF7A00, #FF6B00);
        color: #FFFFFF !important;
        border-radius: 14px;
        padding: 18px 20px;
        box-shadow: 0 4px 14px rgba(255,107,0,0.22);
    }
    div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="stColumn"]:nth-child(2) [data-testid="stMetric"] {
        background: linear-gradient(135deg, #E13B4B, #D93848);
        color: #FFFFFF !important;
        border-radius: 14px;
        padding: 18px 20px;
        box-shadow: 0 4px 14px rgba(217,56,72,0.22);
    }
    div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="stColumn"]:nth-child(3) [data-testid="stMetric"] {
        background: linear-gradient(135deg, #4361EE, #3B5BDB);
        color: #FFFFFF !important;
        border-radius: 14px;
        padding: 18px 20px;
        box-shadow: 0 4px 14px rgba(59,91,219,0.22);
    }
    div[data-testid="stHorizontalBlock"]:first-of-type > div[data-testid="stColumn"]:nth-child(4) [data-testid="stMetric"] {
        background: linear-gradient(135deg, #629422, #55821C);
        color: #FFFFFF !important;
        border-radius: 14px;
        padding: 18px 20px;
        box-shadow: 0 4px 14px rgba(85,130,28,0.22);
    }
    div[data-testid="stHorizontalBlock"]:first-of-type [data-testid="stMetric"] label,
    div[data-testid="stHorizontalBlock"]:first-of-type [data-testid="stMetric"] [data-testid="stMetricValue"] {
        color: #FFFFFF !important;
    }
    /* Secondary White KPI Cards */
    [data-testid="stMetric"] {
        background-color: #FFFFFF;
        border-radius: 14px;
        padding: 16px 18px;
        box-shadow: 0 2px 10px rgba(15,23,42,0.05);
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load():
    return (pd.read_parquet(ROOT/'data/dashboard_orders.parquet'),
            pd.read_parquet(ROOT/'data/store_nights.parquet'),
            pd.read_csv(ROOT/'data/assigned_users.csv'))
@st.cache_data
def result(name): return pd.read_csv(ROOT/'results'/f'{name}.csv')
def money(v):return "—" if pd.isna(v) else ("−₹" if v<0 else "₹")+f"{abs(v):,.2f}"
def pct(v):return "—" if pd.isna(v) else f"{v:.2f}%"
def count(v):return f"{v:,.0f}"
def style(fig,height=335):
    fig.update_layout(height=height,margin=dict(l=12,r=12,t=30,b=12),font=dict(family='Arial',size=13,color=NAVY),paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',legend=dict(orientation='h',yanchor='bottom',y=1.01,x=0),hoverlabel=dict(bgcolor='white',font_color=NAVY))
    fig.update_xaxes(showgrid=False);fig.update_yaxes(gridcolor='#E6EDF2',zerolinecolor='#A9B7C2')
    return fig
def plot(fig,height=335):st.plotly_chart(style(fig,height),use_container_width=True,config={'displaylogo':False})
def table(df): st.dataframe(df,hide_index=True,use_container_width=True)
d,grid,assigned=load()
all_cities=sorted(d.city.unique());all_groups=['control','free_delivery'];all_bands=['Day','Night']
with st.sidebar:
    st.title("Night Owl")
    st.caption("ZIP P T O  /  STRATEGY & ANALYTICS")
    page=st.radio("Explore",["Performance","Unit economics","Experiment","Data quality & SQL","Forecast & day spillover","Ask the data"],label_visibility="collapsed")
    st.divider()
    st.subheader("Dashboard filters")
    cities=st.multiselect("City",all_cities,default=all_cities)
    bands=st.multiselect("Hour band (IST)",all_bands,default=all_bands)
    weeks_range=st.slider("Study week",1,16,(9,16),help="Week 9 begins 28 Sep; week 16 ends 22 Nov.")
    weeks=list(range(weeks_range[0],weeks_range[1]+1))
    groups=st.multiselect("Experiment assignment",all_groups,default=all_groups,format_func=lambda x:x.replace('_',' ').title())
    store_options=sorted(d.loc[d.city.isin(cities),'store_id'].unique())
    stores=st.multiselect("Drill down to store (optional)",store_options,default=[],help="Empty means all stores in selected cities.")
    stores=stores or None
    st.caption("Pre-launch weeks show future experimental assignment for balance analysis; no treatment yet.")
    st.divider()
    st.caption("Source: India AI Open · Zippto v1.1 • IST • INR")
sel=filter_orders(d,cities,bands,weeks,groups,stores)
idle=idle_cost(grid,assigned,cities,bands,weeks,groups,stores)
k=summarize(sel,idle)
st.markdown("#### ZIP P T O  /  NIGHT OWL")
st.title({"Performance":"Delivery performance","Unit economics":"Unit economics","Experiment":"Free delivery experiment","Data quality & SQL":"Methodology & answer key","Forecast & day spillover":"Demand outlook","Ask the data":"Ask the data"}[page])
if page in ["Performance","Unit economics","Ask the data"]:
    st.caption(f"Study weeks {weeks[0]}–{weeks[-1]} · {len(cities)} cities · {', '.join(bands) or 'no hour bands'} · {len(groups)} assignment groups")
    if not len(sel): st.warning("No orders match the selected filters. Change your selection; rates are undefined.")
if page=="Performance":
    a,b,c,e=st.columns(4)
    a.metric("Delivered orders",count(k['orders']));b.metric("Gross GMV",money(k['gmv']));c.metric("AOV",money(k['aov']));e.metric("Contribution / order",money(k['cm_order']))
    a,b,c,e=st.columns(4)
    a.metric("Repeat customer rate",pct(k['repeat']));b.metric("On-time",pct(k['on_time']));c.metric("Refund / GMV",pct(k['refund_rate']));e.metric("Net GMV",money(k['net_gmv']))
    st.caption("Repeat = customers with ≥2 orders within the current selection / customers with ≥1. Choose Night for Q8. GMV is gross; net GMV subtracts linked refunds.")
    left,right=st.columns([1.4,1])
    with left:
        st.subheader("Orders by week")
        w=sel.groupby(['week','band']).size().rename('orders').reset_index()
        plot(px.area(w,x='week',y='orders',color='band',color_discrete_map=BAND,labels={'week':'Study week','orders':'Orders','band':'Hour band'}))
    with right:
        st.subheader("Order mix by city")
        city=sel.groupby('city').size().rename('orders').reset_index()
        fig_donut=px.pie(city,values='orders',names='city',hole=0.55,color_discrete_sequence=[AMBER,TEAL,BLUE,'#F59E0B'])
        plot(fig_donut)
    st.subheader("Hourly order profile")
    hourly=sel.groupby(['hour','band']).size().rename('orders').reset_index()
    plot(px.bar(hourly,x='hour',y='orders',color='band',color_discrete_map=BAND,labels={'hour':'Hour of day (IST)','orders':'Orders','band':'Hour band'}),290)
    st.subheader("City & store drill-down")
    dim=st.selectbox("Break down by",['city','store_id','week','hour','experiment_group','band'])
    rows=[]
    for value,part in sel.groupby(dim):
        # Nonempty store costs are already assigned. For zero-order night periods,
        # allocate idle by the selected drill dimension. This dataset has none.
        extra=0
        if dim in ['city','store_id','week','band','experiment_group']:
            extra=idle_cost(grid,assigned,[value] if dim=='city' else cities,[value] if dim=='band' else bands,[value] if dim=='week' else weeks,[value] if dim=='experiment_group' else groups,[value] if dim=='store_id' else stores)
        elif dim=='hour' and value<4: extra=idle/4
        rows.append({dim:value,**summarize(part,extra)})
    x=pd.DataFrame(rows)
    if not x.empty:
        show=x[[dim,'orders','gmv','net_gmv','aov','cm_order','repeat','on_time','refund_rate']].round(2)
        table(show);st.download_button("Export current drill-down CSV",show.to_csv(index=False),file_name="zippto_filtered.csv",mime="text/csv")
    else:st.info("No drill-down rows.")
elif page=="Unit economics":
    a,b,c=st.columns(3);a.metric("Contribution / order",money(k['cm_order']));b.metric("Total contribution",money(k['cm']));c.metric("Store cost",money(k['store_cost']))
    st.caption("Official cost-sheet basis: 22% × (GMV − discount) + delivery fee − rider − packaging − fixed night store cost. Refund-adjusted sensitivity shown separately.")
    if len(sel):
        values=[k['revenue']/len(sel),-k['rider']/len(sel),-k['packaging']/len(sel),-k['store_cost']/len(sel),k['cm_order']]
        fig=go.Figure(go.Waterfall(x=["Net revenue","Rider","Packaging","Night store","Contribution"],measure=['absolute','relative','relative','relative','total'],y=values,text=[money(x) for x in values],textposition='outside',increasing={'marker':{'color':TEAL}},decreasing={'marker':{'color':RED}},totals={'marker':{'color':NAVY}}))
        st.subheader("Per-order margin bridge");plot(fig,370)
        rows=[]
        for (city,band),part in sel.groupby(['city','band']):
            extra=idle_cost(grid,assigned,[city],[band],weeks,groups,stores)
            rows.append({'City':city,'Band':band,'Orders':len(part),'CM/order':(part.cm.sum()-extra)/len(part),'Refund-adjusted CM/order':(part.cm_refund_adjusted.sum()-extra)/len(part)})
        econ=pd.DataFrame(rows)
        st.subheader("Profitability by city and hour band")
        fig=px.bar(econ,x='City',y='CM/order',color='Band',barmode='group',color_discrete_map=BAND,text_auto='.1f')
        fig.add_hline(y=0,line_dash='dash',line_color=RED);plot(fig);table(econ.round(2))
        st.subheader("Hourly contribution (INR/order)")
        hour=sel.groupby(['city','hour']).agg(n=('cm','size'),cm=('cm','sum')).reset_index()
        for city in cities:
            city_idle=idle_cost(grid,assigned,[city],bands,weeks,groups,stores)
            hour.loc[(hour.city==city)&(hour.hour<4),'cm']-=city_idle/4
        hour['cm_per_order']=hour.cm/hour.n
        fig=px.density_heatmap(hour,x='hour',y='city',z='cm_per_order',histfunc='avg',color_continuous_scale=['#CA5B56','#F7F8FA','#197D72'],color_continuous_midpoint=0,labels={'hour':'IST hour','city':'','cm_per_order':'INR / order'})
        plot(fig,290)
    st.caption(f"Complete post-launch enabled-store calendar: {len(grid):,} store-nights, {(grid.n==0).sum()} without orders. Idle costs are included independently of the order table. Group filtering allocates empty-night overhead by assigned-user city share; none occur in this dataset.")
elif page=="Experiment":
    st.info("Experiment results use all 42,000 randomized customers over the full post-launch window, including zero-order users. Dashboard filters do not change this study population.")
    ex=result('experiment');nov=result('novelty')
    f=ex.iloc[1];m=ex.iloc[3]
    a,b,c=st.columns(3);a.metric("Night frequency lift",pct(f.relative_lift_pct));b.metric("Absolute frequency effect",f"{f.difference:+.3f} orders/user");c.metric("Variable CM effect / user",money(m.difference))
    st.subheader("Assigned-user effects")
    ex2=ex.copy()
    for i in [0,7]:
        for col in ['free','control','difference','ci_low','ci_high']:ex2.loc[i,col]*=100
        ex2.loc[i,'metric']+=' (%, difference pp)'
    ex2=ex2[['metric','free','control','difference','ci_low','ci_high','p_value']].rename(columns={'metric':'Outcome','free':'Free','control':'Control','difference':'Effect','ci_low':'95% CI low','ci_high':'95% CI high','p_value':'p'})
    ex2['p']=ex2.p.map(lambda x:'<1e-300' if x==0 else f'{x:.3g}')
    table(ex2.round(4))
    st.caption("User-clustered ratio-of-sums delta method / Welch intervals; conversion shown in percentage points. Fully loaded CM/order is descriptive because fixed store costs are shared. P-values unadjusted; secondary outcomes exploratory.")
    left,right=st.columns(2)
    with left:
        st.subheader("Weekly orders per assigned user")
        w=nov.melt(id_vars='week',value_vars=['free','control'],var_name='arm',value_name='orders_per_user')
        plot(px.line(w,x='week',y='orders_per_user',color='arm',markers=True,color_discrete_map={'free':TEAL,'control':MUTED},labels={'week':'Study week','orders_per_user':'Orders / user','arm':'Group'}))
    with right:
        st.subheader("Treatment effect and 95% CI")
        fig=go.Figure(go.Scatter(x=nov.week,y=nov.difference,mode='lines+markers',line={'color':TEAL},error_y=dict(type='data',symmetric=False,array=nov.ci_high-nov.difference,arrayminus=nov.difference-nov.ci_low,color=MUTED)))
        fig.add_hline(y=0,line_dash='dash');fig.update_layout(xaxis_title="Study week",yaxis_title="Additional orders/user");plot(fig)
    st.subheader("Randomization checks")
    table(result('randomization').round(5));table(result('city_balance'))
    st.caption("SRM and city checks pass; signup age differs by ~3 days (SMD −0.026). Adjustment checks below use pre-period orders, city and signup age.")
    table(result('experiment_adjusted').round(5));table(result('novelty_test')[['metric','difference','ci_low','ci_high','p_value']].round(5))
elif page=="Data quality & SQL":
    st.info("These tables are fixed audit outputs; filters do not change the original counts or the 12 benchmark answers.")
    table(result('audit_counts'));st.subheader("Cleaning flow");table(result('cleaning_audit'));st.subheader("Canonical city mapping");table(result('city_mapping'))
    st.subheader("12 questions, reproducible SQL")
    ans=result('answer_table')
    for row in ans.itertuples():
        with st.expander(f"Q{int(row.question):02} · {row.query.splitlines()[0][7:]}"):
            table(pd.DataFrame(json.loads(row.answer)));st.code(row.query,language='sql')
    st.download_button("Download all queries",(ROOT/'sql/answers.sql').read_text(),"answers.sql")
elif page=="Forecast & day spillover":
    st.info("Fixed full-sample analysis; filters apply only to Performance, Unit economics and Ask the data.")
    forecast=result('forecast'); actual=result('economics_week');actual=actual[actual.band=='Night']
    st.subheader("Next four weeks of night demand")
    fig=go.Figure()
    fig.add_scatter(x=actual.week,y=actual.orders,mode='lines+markers',name='Actual',line={'color':NAVY})
    fig.add_scatter(x=forecast.week,y=forecast.high_scenario,mode='lines',line={'width':0},showlegend=False)
    fig.add_scatter(x=forecast.week,y=forecast.low_scenario,mode='lines',line={'width':0},fill='tonexty',fillcolor='rgba(25,125,114,0.18)',name='Scenario range')
    fig.add_scatter(x=forecast.week,y=forecast.forecast,mode='lines+markers',line={'color':TEAL,'dash':'dash'},name='Forecast')
    fig.update_layout(xaxis_title='Study week',yaxis_title='Night orders');plot(fig,370);table(forecast);table(result('forecast_validation').round(2))
    st.caption("Four rolling-origin one-step holdouts; drift narrowly beats last-four-week mean. Scenario band uses 1.96 × holdout RMSE × √h; not a calibrated confidence interval. Forecast is from 22 Nov, not from today's date.")
    st.subheader("Do night users buy more during the day?")
    spill=result('day_spillover');table(spill.round(4))
    st.write("Observational comparison: future night users start with slightly higher daytime activity, but their daytime frequency falls slightly after launch. Self-selection prevents causal attribution.")
    st.write("Randomized daytime spillover: free delivery vs control day-frequency difference is +0.033 orders/assigned user (95% CI −0.026 to +0.091). No clear evidence of a causal lift.")
elif page=="Ask the data":
    st.caption("Local, deterministic question router. No LLM, API key or hallucinated figures. Answers are based on current filters; the experiment is fixed full-sample.")
    examples=["How many orders?","What is net GMV?","What is the AOV?","What is the repeat rate?","What is on-time delivery?","What is margin per order?","Which city has worst night margin?","Does free delivery work?","What is refund rate?"]
    prompt=st.selectbox("Suggested question",examples)
    question=st.text_input("Or ask your own question",value="",placeholder="e.g. What is my night margin?")
    if st.button("Get answer",type='primary'):
        q=(question or prompt).lower()
        if 'worst' in q and 'city' in q:
            n=sel[sel.band=='Night']
            if n.empty:st.write("No night orders match your filters.")
            else:
                city_margin={city:(part.cm.sum()-idle_cost(grid,assigned,[city],['Night'],weeks,groups,stores))/len(part) for city,part in n.groupby('city')}
                city=min(city_margin,key=city_margin.get);st.success(f"{city}: {money(city_margin[city])} per night order.")
        elif 'free delivery' in q or 'experiment' in q:st.write("Full study: +14.85% night frequency; night variable contribution per assigned user falls ₹12.48 (95% CI −₹14.16 to −₹10.80).")
        elif 'margin' in q or 'contribution' in q:st.write(f"Margin per order: **{money(k['cm_order'])}**. Sum of variable CM less allocated store overhead, divided by delivered orders.")
        elif 'refund' in q:st.write(f"Refund rate: **{pct(k['refund_rate'])}**. Linked refund amount / gross GMV.")
        elif 'repeat' in q:st.write(f"Repeat rate: **{pct(k['repeat'])}**. Customers with at least 2 selected orders / active selected customers.")
        elif 'on-time' in q or 'on time' in q:st.write(f"On-time rate: **{pct(k['on_time'])}**. Delivered minutes ≤ promised minutes.")
        elif 'aov' in q or 'average order' in q:st.write(f"AOV: **{money(k['aov'])}**. Gross GMV / delivered orders.")
        elif 'net gmv' in q:st.write(f"Net GMV: **{money(k['net_gmv'])}**. Gross GMV less linked refunds.")
        elif 'gmv' in q:st.write(f"Gross GMV: **{money(k['gmv'])}**.")
        elif 'order' in q:st.write(f"Delivered orders: **{count(k['orders'])}**.")
        else:st.warning("I can answer questions about orders, GMV, AOV, margin, repeat, on-time, refund, worst city and experiment. Try one of these.")
    st.markdown("**Interpreting results:** Change the city, hour band, week or experiment group in the sidebar before asking. The current selection stays visible above.")
