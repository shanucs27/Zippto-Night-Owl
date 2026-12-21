"""Generate the polished, self-contained CFO memo + analytics report from verified outputs."""
import json, math, textwrap
from pathlib import Path
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, Table, TableStyle
from reportlab.lib.styles import ParagraphStyle
from xml.sax.saxutils import escape
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import tempfile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'report'/'Zippto_Night_Owl_Report.pdf'
D=ROOT/'results'
def read(x):return pd.read_csv(D/f'{x}.csv')
def reg():
    fontroot=Path('/usr/share/fonts/truetype/dejavu')
    if not fontroot.exists():
        # Matplotlib ships DejaVu Sans on every platform.
        import matplotlib as mpl
        fontroot=Path(mpl.get_data_path())/'fonts/ttf'
    for name,file in [('Body','DejaVuSans.ttf'),('Bold','DejaVuSans-Bold.ttf'),('Mono','DejaVuSansMono.ttf')]:
        pdfmetrics.registerFont(TTFont(name,str(fontroot/file)))
reg()
W,H=A4;L=42;R=W-42;CW=R-L
NAVY=colors.HexColor('#192D3C');TEAL=colors.HexColor('#197D72');MUTED=colors.HexColor('#536D7D');RED=colors.HexColor('#B64543');BG=colors.HexColor('#F0F5F7');LINE=colors.HexColor('#DCE5EB')
c=canvas.Canvas(str(OUT),pagesize=A4)
c.setTitle('Zippto Night Owl | CFO decision & experiment readout')
c.setAuthor('AI-assisted analysis | India AI Open dataset v1.1')
page=0;y=0
body=ParagraphStyle('body',fontName='Body',fontSize=10.0,leading=14.7,textColor=NAVY,spaceAfter=6)
small=ParagraphStyle('small',fontName='Body',fontSize=9.0,leading=12.6,textColor=NAVY)
tabletext=ParagraphStyle('table',fontName='Body',fontSize=8.7,leading=11.8,textColor=NAVY)
headtext=ParagraphStyle('head',fontName='Bold',fontSize=8.7,leading=11.7,textColor=colors.white)
code=ParagraphStyle('sql',fontName='Mono',fontSize=8.1,leading=11,textColor=NAVY,allowWidows=1,allowOrphans=1)
def p(t,style=body,gap=8,x=L,width=CW):
    global y
    a=Paragraph(t,style);_,h=a.wrap(width,H)
    if y-h<45:raise RuntimeError(f'Page {page} overflow: {t[:80]} ({y-h})')
    a.drawOn(c,x,y-h);y-=h+gap
def heading(s):
    global y
    y-=6;c.setFillColor(TEAL);c.setFont('Bold',12);c.drawString(L,y-12,s);y-=23
def line(s):
    global y
    c.setFillColor(MUTED);c.setFont('Body',8);c.drawString(L,y,s);y-=15
def start(section,title,sub):
    global page,y
    page+=1
    c.setFillColor(NAVY);c.rect(0,H-14,W,14,fill=1,stroke=0)
    c.setFillColor(TEAL);c.setFont('Bold',9);c.drawString(L,H-40,"ZIP P T O   /   NIGHT OWL")
    c.setFillColor(MUTED);c.setFont('Body',8);c.drawRightString(R,H-40,section.upper())
    c.setFillColor(NAVY);c.setFont('Bold',22);c.drawString(L,H-76,title)
    y=H-96;p(sub,small,12)
def finish():
    c.setStrokeColor(LINE);c.line(L,36,R,36);c.setFont('Body',7.3);c.setFillColor(MUTED)
    c.drawString(L,22,'India AI Open • Dataset v1.1 • 3 Aug–22 Nov 2026 • IST • INR')
    c.drawRightString(R,22,f'{page:02d}');c.showPage()
def t(rows,widths,fs=tabletext):
    global y
    cells=[]
    for i,row in enumerate(rows):
        cells.append([a if isinstance(a,Paragraph) else Paragraph(escape(str(a)).replace('\n','<br/>'),headtext if i==0 else fs) for a in row])
    tb=Table(cells,colWidths=widths,repeatRows=1,hAlign='LEFT')
    tb.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,BG]),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('LINEBELOW',(0,-1),(-1,-1),.4,LINE)]))
    _,h=tb.wrap(CW,H)
    if y-h<47:raise RuntimeError(f'table overflow page {page} {y-h}')
    tb.drawOn(c,L,y-h);y-=h+11
def kpis(items):
    global y
    gap=9;w=(CW-2*gap)/3
    for i,(lab,val,sub,col) in enumerate(items):
        x=L+i*(w+gap);c.setFillColor(BG);c.roundRect(x,y-82,w,82,6,fill=1,stroke=0)
        c.setFillColor(MUTED);c.setFont('Body',8);c.drawString(x+10,y-18,lab)
        c.setFillColor(col);c.setFont('Bold',19);c.drawString(x+10,y-43,val)
        a=Paragraph(sub,small);_,h=a.wrap(w-20,40);a.drawOn(c,x+10,y-53-h)
    y-=96
def chart(path,height):
    global y
    c.drawImage(str(path),L,y-height,width=CW,height=height,mask='auto',preserveAspectRatio=True,anchor='c')
    y-=height+10
def money(v):return ('−₹' if v<0 else '₹')+f'{abs(v):,.2f}'
def num(v):return f'{v:,.0f}'
def pv(v):return '<1e-300' if v==0 else f'{v:.3g}'
def ecoband():return read('economics_band').set_index('band')

start('01 / CFO memo','Keep nights, stop blanket waivers','Decision memo • To: CFO & Growth • Eight-week post-launch assessment (28 Sep–22 Nov 2026)')
kpis([('Night CM / order','−₹21.52','Day: +₹97.17',RED),('Night repeat','85.72%','7,687 / 8,968 users',TEAL),('Night frequency lift','+14.85%','Free vs control (ITT)',TEAL)])
p('<b>Decision:</b> Do not expand midnight delivery or continue universal free delivery in its current form. Keep a tightly controlled pilot in Bengaluru and Mumbai, test minimum-basket or fee thresholds, and consolidate/pause the least dense Hyderabad and Gurugram store-nights subject to service and workforce planning.')
heading('Three pieces of evidence')
p('<b>1. Nights lose money.</b> 29,343 night orders generated ₹14.29 lakh variable contribution before ₹20.61 lakh in night store overhead. Fully loaded contribution was <b>−₹6.32 lakh</b> (−₹21.52/order), versus +₹97.17 for day. All four cities are negative; Hyderabad is worst at −₹52.14/order, Bengaluru closest to break-even at −₹1.77.')
p('<b>2. There is repeat behavior, but it is not proof of long-term habit.</b> 85.72% of active night customers reordered during eight weeks and on-time service was 80.31% vs 66.58% daytime. Yet repeat is conditional on night adoption; no randomized proof of lifetime value.')
p('<b>3. Free delivery increases frequency, but destroys unit economics.</b> Orders/user: 0.747 vs 0.650 (+14.85%, 95% relative CI +10.09% to +19.83%). Variable contribution/user fell ₹12.48 (95% CI −₹14.16 to −₹10.80); conversion difference was not significant. By week 16 frequency lift was approximately zero.')
heading('Actions and decision gates')
t([['Action','Next test / decision gate'],['End blanket fee waiver','Randomize a targeted threshold/fee policy. Primary metric: all-hours incremental variable CM per assigned user; guardrails: conversion, on-time, refund and repeat.'],['Concentrate overnight operations','Pilot store-hour consolidation in Hyderabad/Gurugram; assess capacity, SLA, rider safety and actually avoidable store cost. Preserve Bengaluru test.'],['Reassess in four weeks','At current mix, break-even needs ~42,308 night orders vs 29,343 (+44%). Do not scale until positive fully loaded CM is demonstrated.']],[147,CW-147])
heading('Risks')
p('Shared store costs may not be fully avoidable; higher density can change rider costs and delivery times. Eight weeks cannot establish retention/LTV. Refund economics and possible spillovers are uncertain. The analysis uses delivered orders and the supplied accounting definition, not a full P&L.',small)
finish()

start('02 / data quality','Clean first, measure second','Grain: one delivered parent order. Raw event rows are not the order denominator.')
t([['Stage','Before','Affected','After'],['Raw events','340,249','—','340,249'],['Remove duplicate order IDs','340,249','3,702','336,547'],['Exclude tests','336,547','900','335,647'],['Link refund events, not orders','335,647','10,005','325,642'],['Exclude cancellations','325,642','8,661','316,981']],[CW-240,80,80,80])
heading('Planted issues and repairs')
t([['Issue / raw count','Repair and verification'],['Exact duplicates 1,133; key duplicates 3,702','Normalize city/timestamp before deduplication by order_id. All duplicate clusters agree after normalization; 2,569 extra duplicate IDs would survive exact-row-only removal.'],['City aliases: 102,359 raw rows','Map BLR/Bangalore/bengaluru → Bengaluru; Bombay/mumbai → Mumbai; Gurgaon/gurugram → Gurugram; Hyd/hyderabad → Hyderabad. 13 labels → 4; no rows dropped.'],['UTC: 102,224 raw rows','legacy_pos Z-stamps +05:30; app already IST. 17,710 UTC raw rows switch day/night band; 201 cross launch boundary. All timestamps normalized.'],['Test flags: 917 raw','Remove 900 distinct test events after dedup (17 duplicate test rows).'],['Refunds: 10,128 raw','10,005 unique negative events. Strip -R suffix, sum absolute GMV and attach to parent. Zero orphan refunds; use parent IST date and city even if refund arrives later.'],['Cancelled: 8,793 raw','8,661 unique non-test cancellations excluded; no cancelled/refund events counted as delivered.'],['Missing promo 280,899 raw; duration 18,921 raw','Blank promo = no promo (259,991 cleaned); blank duration belongs to non-delivered events; zero missing delivered minutes after cleaning. No imputation.']],[172,CW-172])
heading('Integrity checks')
p('Verified unique dimension keys and assignment keys, order customer/store/rider joins, consistent canonical cities, positive delivered GMV, nonnegative refund amounts ≤ GMV, and zero missing duration. Raw-row reconciliation and total refund conservation assertions passed. All delivered timestamp dates fall within the 16-week observation window.',small)
finish()

start('03 / economics','Nights fail on fixed costs','Night = 00:00–03:59:59 IST; day is all other hours. Source: cost_sheet.json & cost_rider_by_hour.csv.')
eco=ecoband()
rows=[['Per order (INR)','Day','Night']]
for name,col in [('Gross GMV','gmv'),('Discount','discount'),('Delivery fee','fees'),('Net revenue¹','net_revenue'),('Rider cost','rider'),('Packaging','packaging'),('Night store cost','store_cost'),('Contribution','cm'),('Refund-adjusted sensitivity²','cm_refund_adjusted')]:
    rows.append([name,*[money(eco.loc[b,col]/eco.loc[b,'orders']) for b in ['Day','Night']]])
t(rows,[CW-200,100,100])
p('¹ Official sheet: 0.22 × (GMV − discount) + delivery fee. Contribution = net revenue − rider cost − ₹7 packaging − overnight store allocation. ² Sensitivity deducts 22% of linked refunded GMV from official CM; refunds reduce net GMV in all cases. This does not assume a full loss of returned goods or fee.',small)
heading('City night economics')
ct=read('economics_city');ct=ct[ct.band=='Night'].sort_values('cm_per_order')
rows=[['City','Orders','CM / order','Total CM','Break-even orders']]
for a in ct.itertuples():rows.append([a.city,num(a.orders),money(a.cm_per_order),money(a.cm),num(math.ceil(a.break_even_orders))])
t(rows,[110,70,84,117,CW-381])
p('<b>Fixed overhead:</b> 16 night-enabled stores × 56 service nights × ₹2,300 = ₹20,60,800. Build the full calendar via cross join (896 store-nights) before joining orders; 0 are idle here, but the ledger preserves any empty nights. Occupied night cost is allocated across its delivered orders, and empty cost is deducted separately. No day store overhead is specified.',small)
p('<b>Hourly detail:</b> results/economics_hour.csv and dashboard show 24 hourly bands by city. All night hours use ₹58 rider cost; day rider costs vary by hour. All-hours contribution should not be interpreted as company profit.',small)
finish()

start('04 / randomized experiment','Fee waiver: volume, not profit','Intent-to-treat (ITT): 42,000 assigned users, including zero orders. Unit of inference = customer.')
kpis([('Free group','21,098','15,754 night orders',TEAL),('Control group','20,902','13,589 night orders',NAVY),('Frequency effect','+0.097','Orders / assigned user',TEAL)])
heading('Randomization & exposure')
p('50/50 sample ratio check χ² p=0.339; city balance p=0.492. Pre-launch order frequency 3.408 vs 3.414 (p=0.826), GMV ₹1,961.78 vs ₹1,972.91 (p=0.534), signup age ~3 days younger in free (p=0.00885; SMD −0.026). No missing assignments or observed fee noncompliance: all free-night fees ₹0 and control ₹25. Adjusting for signup age, city and baseline orders preserves effect (+0.0968 orders/user and −₹12.48 variable CM/user).',small)
ex=read('experiment')
rows=[['Outcome','Free','Control','Δ [95% CI]','p-value']]
short=['Conversion (%)','Frequency / user','AOV (INR)','Var. CM / user (INR)','Var. CM / order (INR)','Full CM / order (INR)','Day frequency / user','Day conversion (%)','All-hours var. CM/user']
for i,a in enumerate(ex.itertuples()):
    mult=100 if i in [0,7] else 1
    fmt=lambda v:f'{mult*v:.3f}' if i in [0,1,6,7] else f'{v:.2f}'
    rows.append([short[i],fmt(a.free),fmt(a.control),f'{fmt(a.difference)} [{fmt(a.ci_low)}, {fmt(a.ci_high)}]',pv(a.p_value)])
t(rows,[144,63,63,159,CW-429])
p('Conversion is any delivered night order / assigned users; frequency is all night orders / assigned users. AOV is ratio of summed GMV to summed orders. User-level ratio influence (numerator − ratio × denominator) / mean denominator yields Welch intervals without treating repeated orders as independent. Conversion difference is in percentage points. Reported p-values unadjusted; non-primary results exploratory.',small)
p('<b>Interpretation:</b> Frequency grows +14.85% (95% relative CI +10.09%, +19.83%; p=1.66e−10); neither conversion nor AOV shows clear change. Unit economics worsens by roughly ₹25/order (waiver cost). Full CM/order allocation is descriptive, not a true causal fixed-cost effect. All-hours variable CM/user also falls; no evidence of offset via day activity.',small)
finish()

start('05 / durability & bonus','Does the lift last?','Check time dynamics, spillover and four-week demand outlook before claiming habit formation.')
nov=read('novelty')
with tempfile.TemporaryDirectory() as tmp:
    fig,ax=plt.subplots(figsize=(8,2.25));fig.patch.set_facecolor('white')
    ax.errorbar(nov.week,nov.difference,yerr=[nov.difference-nov.ci_low,nov.ci_high-nov.difference],fmt='o-',color='#197D72',ecolor='#7894A1',capsize=3,lw=2)
    ax.axhline(0,color='#B64543',ls='--',lw=1);ax.set_xticks(range(9,17));ax.set_xlabel('Study week');ax.set_ylabel('Extra orders/user')
    ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=.2);fig.tight_layout();fp=Path(tmp)/'chart.png';fig.savefig(fp,dpi=170);plt.close(fig);chart(fp,151)
p('Week 9 relative lift: +36.57%; week 16: −0.03%. Using within-user late-minus-early weekly frequency, treatment-effect change = −0.0119 orders/user/week (95% CI −0.0159, −0.0079; p=5.47e−9). Novelty/waning effect is plausible; other time-varying factors or shared capacity may also explain this pattern.',small)
heading('Bonus: daytime spillover')
p('Observational: night adopters averaged 3.454 daytime orders in the prior eight weeks and 3.439 after launch (−0.015); non-adopters 3.399 → 3.437 (+0.038). Selection into night usage is not randomized. Randomized waiver impact on daytime frequency is +0.033 (95% CI −0.026, +0.091; p=0.275): no convincing daytime lift.',small)
heading('Bonus: 4-week night demand forecast')
fo=read('forecast');rows=[['Week start','Forecast','Low scenario','High scenario']]
for a in fo.itertuples():rows.append([a.week_start,num(a.forecast),num(a.low_scenario),num(a.high_scenario)])
t(rows,[CW-270,90,90,90])
p('Eight observed weeks; rolling-origin holdout of last four weeks compares drift vs trailing four-week mean (MAE 87.5 vs 89.1). Drift selected. Range = forecast ± 1.96 × backtest RMSE × √h, clipped at zero, a heuristic scenario range, NOT calibrated 95% prediction interval. Does not model policy changes.',small)
heading('AI judgment & responsible use')
p('AI assisted with code, analysis scaffolding, report writing and dashboard construction. Verification: SQL answers reconciled independently to pandas/dashboard metrics, conservation asserts, calendar-cost test, fee check, customer-level inference and application smoke tests. An initial exact-row duplicate probe yielded 1,133; treating it as the total duplicate count would be wrong. Canonicalization plus order_id reconciliation found 3,702 instead. The participant must independently run the checks, review assumptions and disclose AI assistance; no claim of unaided work.',small)
finish()

# Appendix: literal executed SQL in a two-column answer table.
answer=read('answer_table')
labels=['Delivered orders (all weeks)','Net GMV by city, ranked','Share of orders at night','GMV AOV by band','On-time by band','Full CM per order','Worst city night CM','Night repeat rate','Refunded GMV share','Duplicate order rows','Raw rows stamped UTC','Night frequency & lift']
answertext=[
 '316,981',
 '1 Bengaluru: ₹32,123,771.74\n2 Mumbai: ₹29,164,027.49\n3 Gurugram: ₹17,017,372.66\n4 Hyderabad: ₹16,815,852.52',
 '16.8904%\n29,343 / 173,726',
 'Day: ₹575.3008\nNight: ₹475.0760',
 'Day: 66.5840%\nNight: 80.3122%',
 'Day: ₹97.1743 (144,383)\nNight: −₹21.5218 (29,343)',
 'Hyderabad: −₹52.1431',
 '85.7159%\n7,687 of 8,968 customers',
 'Day: 1.8104%\nNight: 2.7188%',
 '3,702',
 '102,224',
 'Control: 0.650129 (13,589 / 20,902)\nFree: 0.746706 (15,754 / 21,098)\nLift: +14.8550%'
]
for index in range(0,12,4):
    start('06 / SQL answer appendix',f'Answers {index+1:02d}–{index+4:02d}','Executed SQLite queries. The supplied pipeline builds orders, launch_orders, assignments, store_nights and audit.')
    rows=[['Business question & answer','Query (SQLite)']]
    for i in range(index,index+4):
        rawq=answer.iloc[i].query
        sql='\n'.join(rawq.splitlines()[1:]) # omit redundant SQL comment
        sql='\n'.join('\n'.join(textwrap.wrap(line,width=66,replace_whitespace=False,drop_whitespace=True,subsequent_indent='  ')) or '' for line in sql.splitlines())
        escaped=escape(sql).replace(' ','&nbsp;').replace('\n','<br/>')
        rows.append([Paragraph(f'<b>Q{i+1:02} — {escape(labels[i])}</b><br/><br/>'+escape(answertext[i]).replace('\n','<br/>'),tabletext),Paragraph(escaped,code)])
    t(rows,[153,CW-153])
    if index==8:
        heading('Reproducibility')
        p('Run python pipeline.py --zip &lt;official archive&gt; from the repository. It derives the cleaned tables, SQL results, statistical checks and pseudonymous dashboard extract. The exact input is identified in results/metadata.json with SHA-256; no raw order file or database is shipped in the submission bundle. Run the tests before publishing.',small)
        p('Sources: Zippto Night Owl dataset v1.1 (orders, customers, riders, stores, experiment_assignment, cost files and questions.md); no outside data used. Report prepared with AI assistance; validate independently before submission.',small)
    finish()
c.save()
print(OUT)
