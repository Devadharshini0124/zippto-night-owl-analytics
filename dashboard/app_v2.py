import io
import json
import re
import urllib.request
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from ai_assistant import OLLAMA_URL, MODEL_NAME

st.set_page_config(page_title="Zippto Night Owl", page_icon="🦉", layout="wide")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
NIGHT = "Night (00-04)"

st.markdown("""<style>
.stApp{background:#0a0f25;color:#fff}
[data-testid="stHeader"]{background:transparent}
[data-testid="stSidebar"]{background:#0b1028;border-right:1px solid #26305a}
h1,h2,h3,p,label,[data-testid="stSidebar"] *{color:#e8eaff}
[data-testid="stSidebar"] [data-baseweb="select"] *{color:#111}
.card{background:#111a37;border:1px solid #2a3461;border-radius:10px;padding:16px;margin-bottom:12px}
.card small{color:#aeb6dd}.card b{display:block;font-size:26px}.card em{color:#57c3ff;font-size:12px}
.stButton button,.stDownloadButton button{background:#6c72ff;color:#fff;border:0}
[data-testid="stVerticalBlockBorderWrapper"]{border-color:#2a3461;border-radius:10px}
.stApp{background:radial-gradient(circle at 85% -10%,#1d2260 0,#0a0f25 45%)}
.block-container{padding-top:2.5rem;max-width:1400px}
.card{background:linear-gradient(145deg,#141f43,#0f1733);border-radius:14px;padding:18px 20px;box-shadow:0 8px 24px #0006;transition:.2s}
.card:hover{transform:translateY(-3px);border-color:#6c72ff}
.card b{font-size:30px;letter-spacing:-.5px;margin:6px 0}
.badge{font-size:12px;padding:2px 7px;border-radius:5px;margin-left:8px;vertical-align:middle}
.up{background:#0d3b38;color:#3ee6a8}.down{background:#44203a;color:#ff7b93}
.brand{font-size:22px;font-weight:700;padding:4px 0 14px}
[data-testid="stSidebar"] [role="radiogroup"] label{width:100%;padding:10px 12px;border-radius:8px;border-left:3px solid transparent}
[data-testid="stSidebar"] [role="radiogroup"] label>div:first-child{display:none}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){background:#222c55;border-left-color:#6c72ff}
[data-testid="stPlotlyChart"]{border:1px solid #2a3461;border-radius:14px;overflow:hidden;box-shadow:0 8px 24px #0005}
.stButton button,.stDownloadButton button{border-radius:8px;font-weight:600}
</style>""", unsafe_allow_html=True)

# Run the ORIGINAL app.py load + calculation code, so business logic is not retyped.
SRC = (HERE / "app.py").read_text(encoding="utf-8-sig")

def part(a, b):
    return SRC[SRC.index(a):SRC.index(b)]

@st.cache_data
def load():
    ns = {"pd": pd, "st": st, "ROOT": ROOT}
    exec(part("LAUNCH_DATE =", "st.set_page_config"), ns)
    code = part("def load_data", "try:\n    delivered_all").replace(
        "return delivered, refunds, stores",
        """cancelled = orders[(orders["status"] == "CANCELLED")
        & (orders["order_date"] >= LAUNCH_DATE) & orders["assigned_at"].notna()
        & (orders["created_at_ist"] >= orders["assigned_at"])].copy()
    return delivered, refunds, stores, cancelled""")
    exec(code, ns)
    return ns["load_data"]()

delivered_all, refunds_all, stores, cancelled_all = load()
CITIES = sorted(delivered_all.city.unique())
HOURS = [NIGHT, "Morning (04-12)", "Afternoon (12-17)", "Evening (17-24)"]
WEEKS = list(delivered_all.sort_values("week_start").week_label.unique())
GROUPS = sorted(delivered_all.experiment_group.unique())

st.sidebar.markdown('<div class="brand">🦉 Zippto Night Owl</div>', unsafe_allow_html=True)
page = st.sidebar.radio("Menu", ["Home", "Analytics", "Decision Lab", "Reports", "AI Assistant"],
                        format_func=lambda p: {"Home": "🏠", "Analytics": "📊", "Decision Lab": "🧪",
                                               "Reports": "📄", "AI Assistant": "🤖"}[p] + "  " + p,
                        label_visibility="collapsed")
st.sidebar.divider()
def pick(label, options):
    return st.sidebar.multiselect(label, options, default=options, key=label) or options
city_f, hour_f = pick("City", CITIES), pick("Hour band", HOURS)
week_f, group_f = pick("Week", WEEKS), pick("Experiment group", GROUPS)
st.sidebar.caption("Empty filter = all. Decision Lab and Reports use their own scope.")

def metrics(cities, hours, weeks, groups):
    ns = dict(pd=pd, delivered_all=delivered_all, refunds_all=refunds_all, stores=stores,
              city_options=cities, selected_hours=hours, selected_weeks=weeks, selected_groups=groups,
              LAUNCH_DATE=pd.Timestamp("2026-09-28"), STORE_COST_PER_NIGHT=2300.0,
              GROSS_MARGIN=.22, PACKAGING_COST=7.0)
    code = part("filtered = delivered_all[", "# KPI CARDS")
    exec(code.replace("if filtered.empty:", "if False:"), ns)
    c = cancelled_all
    c = c[c.city.isin(cities) & c.hour_band.isin(hours) & c.week_label.isin(weeks)
          & c.experiment_group.isin(groups)]
    ns["all_orders"] = len(ns["filtered"]) + len(c)
    ns["customers"] = pd.concat([ns["filtered"].customer_id, c.customer_id]).nunique()
    return ns

def cards(items):
    for col, (title, value, note) in zip(st.columns(len(items)), items):
        col.markdown(f'<div class="card"><small>{title}</small><b>{value}</b><em>{note}</em></div>',
                     unsafe_allow_html=True)

def show(fig, title, height=260):
    fig.update_layout(title=title, height=height, template="plotly_dark", paper_bgcolor="#111a37",
                      plot_bgcolor="#111a37", margin=dict(l=10, r=10, t=45, b=10),
                      legend=dict(orientation="h"))
    st.plotly_chart(fig, width="stretch")

@st.cache_data
def _city_table(cities, hours, weeks, groups):
    rows = []
    for c in cities:
        x = metrics([c], list(hours), list(weeks), list(groups))
        rows.append({"City": c, "Delivered": x["total_orders"], "GMV": round(x["total_gmv"]),
                     "Contribution margin": round(x["contribution_margin"]),
                     "CM/order": round(x["cm_per_order"], 2), "On-time %": round(x["on_time_pct"], 2)})
    return pd.DataFrame(rows)

def city_table():
    return _city_table(tuple(city_f), tuple(hour_f), tuple(week_f), tuple(group_f))

def badges():
    """Change between the last two complete (7-day) selected weeks."""
    days = delivered_all.groupby("week_label").order_date.nunique()
    full = [w for w in WEEKS if w in week_f and days[w] == 7][-2:]
    keys = ["all_orders", "customers", "total_orders", "contribution_margin"]
    if len(full) < 2:
        return [""] * 4
    a, b = (metrics(city_f, hour_f, [w], group_f) for w in full)
    out = []
    for k in keys:
        if not a[k]:
            out.append("")
            continue
        d = (b[k] - a[k]) / abs(a[k]) * 100
        out.append(f'<span class="badge {"up" if d >= 0 else "down"}">{d:+.1f}%</span>')
    return out

def pdf(title, blocks):
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table
    s, out = getSampleStyleSheet(), io.BytesIO()
    clean = lambda v: str(v).replace("₹", "Rs ").replace("&", "&amp;").replace("<", "&lt;")
    story = [Paragraph(title, s["Title"])]
    for head, df in blocks:
        data = [[Paragraph(clean(v), s["BodyText"]) for v in r]
                for r in [list(df.columns)] + df.values.tolist()]
        story += [Paragraph(head, s["Heading2"]), Table(data, repeatRows=1, style=[
            ("GRID", (0, 0), (-1, -1), .5, colors.grey),
            ("BACKGROUND", (0, 0), (-1, 0), colors.lavender),
            ("VALIGN", (0, 0), (-1, -1), "TOP")]), Spacer(1, 12)]
    SimpleDocTemplate(out).build(story)
    return out.getvalue()

def pdf_box(name, title, blocks):
    data = pdf(title, blocks)
    st.download_button("⬇ Download PDF", data, f"{name}.pdf", "application/pdf", key=name)
    with st.expander("Preview PDF"):
        try:
            st.pdf(data)
        except Exception:
            st.info('Preview needs: pip install "streamlit[pdf]". Download works without it.')

# Verified answers (from data/processed/m3_answers.csv): instant, no model needed.
FAQ = [  # (short label, match pattern, answer)
 ("Delivered orders", r"(how many|total).*(delivered|orders)|delivered orders", "**3,16,981** delivered orders after cleaning (all 16 weeks)."),
 ("Net GMV by city", r"net gmv", "Net GMV since launch:\n1. Bengaluru ₹3,21,23,772\n2. Mumbai ₹2,91,64,027\n3. Gurugram ₹1,70,17,373\n4. Hyderabad ₹1,68,15,853"),
 ("Night share", r"share|night orders? ?%|percent", "**16.89%** of delivered orders since launch are night orders."),
 ("AOV night/day", r"\baov\b|average order value", "AOV since launch: **Night ₹475.08**, **Day ₹575.30**."),
 ("On-time %", r"on.?time", "On-time since launch: **Night 80.31%**, **Day 66.58%**."),
 ("CM per order", r"contribution|margin|\bcm\b", "CM per order since launch: **Night −₹24.36**, **Day ₹94.88**."),
 ("Worst city", r"city.*(negative|worst|los)|(negative|worst|los).*city", "**Hyderabad** has the most negative night CM per order: **−₹54.67**."),
 ("Night repeat rate", r"repeat", "Night repeat rate: **85.72%** (7,687 of 8,968 customers)."),
 ("Refund rate", r"refund", "Refund rate (share of GMV): **Night 2.72%**, **Day 1.81%**."),
 ("Duplicates removed", r"duplicate", "**3,702** duplicate rows removed: 1,133 exact and 2,569 cross-system."),
 ("UTC rows", r"\butc\b|timestamp", "**1,02,224** raw rows had UTC timestamps."),
 ("Experiment lift", r"experiment|free.?delivery|control|lift", "Night orders per assigned user: **Control 0.6501**, **Free delivery 0.7467**, lift **+14.85%**."),
]

MEMO_TITLE = "Night delivery: end blanket free delivery, test two cities, pause two"
MEMO_TOP = [
 "<b>To:</b> CFO, Zippto | <b>Period:</b> 28 September to 22 November 2026 (8 weeks, 56 nights)",
 "<b>Decision.</b> Night delivery lost ₹7,14,893, or ₹24.36 per order. No city broke even.",
 "1. Do not roll out free night delivery to everyone; test targeted offers.",
 "2. Give Bengaluru and Mumbai 4 weeks. Continue a city only if it reaches break-even volume.",
 "3. Pause Gurugram and Hyderabad. They made ₹5,56,922 of the loss.",
 "<b>Evidence 1: store cost turns the night negative.</b> A night order earns ₹45.87 before store cost. "
 "The ₹2,300 per store-night cost then takes ₹70.23. A day order earns ₹94.88.",
 "<b>Evidence 2: order volume is too low.</b> Orders per store per night against break-even:",
]
MEMO_CITIES = pd.DataFrame(
 [["Bengaluru", "45.0", "49.5", "-₹4.69", "-₹47,253"], ["Mumbai", "40.1", "51.0", "-₹12.34", "-₹1,10,718"],
  ["Gurugram", "23.4", "51.3", "-₹53.49", "-₹2,80,222"], ["Hyderabad", "22.6", "48.8", "-₹54.67", "-₹2,76,700"]],
 columns=["City", "Actual", "Break-even", "CM per order", "8-week CM"])
MEMO_END = [
 "<b>Evidence 3: free delivery added orders but lost margin.</b> Night orders per user rose 14.85%, but "
 "margin per assigned user was ₹19.57 worse. The weekly lift fell from 36.6% in week 1 to about zero in week 8.",
 "<b>Risks.</b> Store cost is saved only if it really stops when a store pauses. Closure effects on day orders "
 "are not tested. City actions are a judgment from 8 weeks of data, so review after the 4-week test.",
]

def memo_pdf():
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Table
    s, out = getSampleStyleSheet(), io.BytesIO()
    P = lambda t, k="BodyText": Paragraph(t.replace("₹", "Rs "), s[k])
    table = Table([list(MEMO_CITIES.columns)] + [[v.replace("₹", "Rs ") for v in r] for r in MEMO_CITIES.values.tolist()],
                  style=[("GRID", (0, 0), (-1, -1), .5, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.lavender)])
    SimpleDocTemplate(out).build([P(MEMO_TITLE, "Title")] + [P(t) for t in MEMO_TOP] + [table] + [P(t) for t in MEMO_END])
    return out.getvalue()

SIX = [
 ("Do night deliveries make or lose money for Zippto?",
  "They **lose money**: −₹7,14,893 over 56 nights, −₹24.36 per order. Day orders earn ₹94.88 each."),
 ("Which city has the most negative contribution margin per night order?",
  "**Hyderabad**, −₹54.67 per night order, followed by Gurugram at −₹53.49."),
 ("How does night delivery compare with day on on-time % and average order value?",
  "On-time: **Night 80.31%**, Day 66.58%. AOV: **Night ₹475.08**, Day ₹575.30."),
 ("Did free delivery increase night orders, and was it profitable?",
  "Orders per user rose **14.85%**, but margin per assigned user was **₹19.57 worse**. Do not roll it out to everyone."),
 ("What is the night repeat rate since launch?",
  "**85.72%** of night customers placed 2 or more orders (7,687 of 8,968)."),
 ("What should Zippto do next with night delivery?",
  "No blanket free delivery. Test Bengaluru and Mumbai for 4 weeks against break-even, and pause Gurugram and Hyderabad."),
]

def quick_answer(question):
    q = question.lower().strip()
    for full, reply in SIX:
        if q == full.lower():
            return reply
    if re.fullmatch(r"(hi+|hello+|hey+|vanakkam)[\s!.]*", q):
        return "Hello! How can I assist you today?"
    if q.startswith("why") or "should" in q:
        return None
    # Specific topics first, so that overlapping words match the right question.
    for i in (11, 10, 9, 1, 8, 7, 6, 5, 4, 3, 2, 0):
        if re.search(FAQ[i][1], q):
            return FAQ[i][2]
    return None

def stream_answer(question, context):
    system = ("You are Zippto Night Owl's analytics assistant. Use ONLY the supplied data. "
              "Never invent or recalculate figures. Say if unavailable. Use ₹. "
              "Answer in at most 3 short bullet points.")
    body = {"model": MODEL_NAME, "stream": True, "keep_alive": "30m",
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": f"DATA: {context}\nQUESTION: {question}"}],
            "options": {"temperature": 0.1, "num_predict": 140, "num_ctx": 2048}}
    req = urllib.request.Request(OLLAMA_URL, json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as response:
        for line in response:
            yield json.loads(line).get("message", {}).get("content", "")

m = metrics(city_f, hour_f, week_f, group_f)
f = m["filtered"]
summary = {"Total orders": m["all_orders"], "Delivered": m["total_orders"],
           "Active customers": m["customers"], "GMV": f"₹{m['total_gmv']:,.0f}",
           "Net GMV": f"₹{m['net_gmv']:,.0f}", "AOV": f"₹{m['aov']:,.2f}",
           "Contribution margin": f"₹{m['contribution_margin']:,.0f}",
           "CM/order": f"₹{m['cm_per_order']:,.2f}", "On-time %": f"{m['on_time_pct']:.2f}",
           "Repeat %": f"{m['repeat_rate']:.2f}"}

if page in ("Home", "Analytics"):
    st.title("Welcome back" if page == "Home" else "Analytics")
    st.caption("Zippto night delivery performance and profitability")
    g1, g2, g3, g4 = badges()
    cards([("🛒 Total orders", f"{m['all_orders']:,}" + g1, "delivered + cancelled"),
           ("👥 Active customers", f"{m['customers']:,}" + g2, "delivered or cancelled"),
           ("✅ Delivered orders", f"{m['total_orders']:,}" + g3, f"{m['on_time_pct']:.1f}% on time"),
           ("💰 Contribution margin", f"₹{m['contribution_margin']/1e5:,.2f} L" + g4,
            f"₹{m['cm_per_order']:,.2f} per order")])
    st.caption("Badges: last complete week vs the week before.")
    cards([("GMV", f"₹{m['total_gmv']/1e7:,.2f} Cr", f"₹{m['net_gmv']/1e7:,.2f} Cr after refunds"),
           ("Average order value", f"₹{m['aov']:,.2f}", "delivered orders"),
           ("Margin per order", f"₹{m['cm_per_order']:,.2f}", "after store cost"),
           ("Repeat rate", f"{m['repeat_rate']:.1f}%", "2 or more orders")])

if page == "Home":
    wk = f.groupby("week_start")[["net_revenue", "rider_cost"]].sum()
    main, side = st.columns([2.2, 1])
    with main:
        fig = go.Figure()
        for col, label, color in [("net_revenue", "Net revenue (before refunds)", "#6c72ff"),
                                  ("rider_cost", "Rider cost", "#57c3ff")]:
            fig.add_scatter(x=wk.index, y=wk[col], name=label, fill="tozeroy",
                            line=dict(color=color, shape="spline"))
        show(fig, "Weekly revenue vs rider cost", 552)
    ct = city_table()
    with side:
        show(go.Figure(go.Bar(x=ct.City, y=ct["CM/order"], marker_color="#6c72ff")), "CM per order (₹)")
        hr = f.groupby("order_hour").size()
        show(go.Figure(go.Scatter(x=hr.index, y=hr.values, line_color="#57c3ff")), "Orders by hour")
    st.subheader("Reports overview")
    st.dataframe(ct, hide_index=True, width="stretch")
    st.download_button("Export data", ct.to_csv(index=False), "city_overview.csv")

elif page == "Analytics":
    t1, t2, t3 = st.tabs(["City & Hour", "Experiment", "Order drill-down"])
    with t1:
        ct = city_table()
        st.dataframe(ct, hide_index=True, width="stretch")
        hr = f.groupby("order_hour").gmv.sum()
        show(go.Figure(go.Bar(x=hr.index, y=hr.values, marker_color="#57c3ff")), "GMV by hour")
        pdf_box("analytics", "Zippto Analytics (current filters)",
                [("Summary", pd.DataFrame(summary.items(), columns=["Metric", "Value"])), ("Cities", ct)])
    with t2:
        st.caption("Saved experiment outputs; sidebar filters do not apply.")
        for name in ["m4_group_summary", "m4_statistical_tests", "m4_weekly_novelty"]:
            st.subheader(name[3:].replace("_", " ").title())
            st.dataframe(pd.read_csv(ROOT / f"outputs/{name}.csv"), hide_index=True, width="stretch")
    with t3:
        q = st.text_input("Search order or customer ID")
        d = f
        if q:
            d = f[f.order_id.astype(str).str.contains(q, case=False, regex=False)
                  | f.customer_id.astype(str).str.contains(q, case=False, regex=False)]
        st.caption(f"{len(d):,} orders; showing up to 500")
        st.dataframe(d.head(500), hide_index=True, width="stretch")

elif page == "Decision Lab":
    st.title("Decision Lab")
    st.caption("All weeks, night orders only. Change the plan and compare.")
    def preset(cities, fee):
        st.session_state.update(open_c=cities, extra=fee)
    p1, p2, p3 = st.columns(3)
    p1.button("What happened", on_click=preset, args=(CITIES, 0), width="stretch")
    p2.button("₹25 extra night fee", on_click=preset, args=(CITIES, 25), width="stretch")
    p3.button("Bengaluru only", on_click=preset, args=([c for c in CITIES if c == "Bengaluru"], 0), width="stretch")
    st.session_state.setdefault("open_c", CITIES)
    st.session_state.setdefault("extra", 0)
    c1, c2 = st.columns([1, 1.4])
    with c1:
        open_c = st.multiselect("Cities open at night", CITIES, key="open_c")
        store = st.slider("Store cost per night (₹)", 1500, 3500, 2300, 50)
        extra = st.slider("Extra delivery fee per night order (₹)", 0, 40, key="extra")
        rider = st.slider("Rider cost change (%)", -30, 30, 0)
        orders = st.slider("Night order change (%) - your assumption", -40, 40, 0)
    rows = []
    for c in CITIES:
        x = metrics([c], [NIGHT], WEEKS, GROUPS)
        actual, fixed = x["contribution_margin"], x["total_store_cost"]
        k = 1 + orders / 100
        variable = actual + fixed - x["rider_cost"] * rider / 100 + extra * x["total_orders"]
        plan = variable * k - fixed * store / 2300 if c in open_c else 0
        rows.append({"City": c, "Actual (₹)": round(actual), "Plan (₹)": round(plan)})
    r = pd.DataFrame(rows)
    total, base = r["Plan (₹)"].sum(), r["Actual (₹)"].sum()
    with c2:
        cards([("Plan night margin", f"₹{total:,.0f}", f"₹{total - base:+,.0f} vs actual")])
        show(go.Figure(go.Bar(x=r.City, y=r["Plan (₹)"], marker_color="#6c72ff")), "Plan margin by city")
    losing = r[r["Plan (₹)"] < 0].City.tolist()
    st.info("Still losing money: " + ", ".join(losing) if losing else "No open city loses money in this plan.")
    st.caption("Scenario estimate, not a forecast. Fee effect on demand is NOT modelled; set the order change yourself.")
    assume = pd.DataFrame({"Assumption": ["Open cities", "Store cost", "Extra fee", "Rider change", "Order change"],
                           "Value": [", ".join(open_c), f"₹{store}", f"₹{extra}", f"{rider}%", f"{orders}%"]})
    pdf_box("decision_plan", "Zippto Decision Plan", [("Assumptions", assume), ("Night margin", r)])

elif page == "Reports":
    st.title("Reports")
    memo_tab, qa_tab = st.tabs(["CFO Memo", "12 Business Questions"])
    with memo_tab:
        st.subheader(MEMO_TITLE)
        for t in MEMO_TOP:
            st.markdown(t.replace("<b>", "**").replace("</b>", "**"))
        st.dataframe(MEMO_CITIES, hide_index=True, width="stretch")
        for t in MEMO_END:
            st.markdown(t.replace("<b>", "**").replace("</b>", "**"))
        st.download_button("⬇ Download CFO memo (PDF)", memo_pdf(), "Zippto_CFO_memo.pdf", "application/pdf")
    with qa_tab:
        qa = pd.read_csv(ROOT / "data/processed/m3_answers.csv", encoding="utf-8-sig")
        qa["answer"] = [a.replace("**", "") for _, _, a in FAQ]
        for q, (_, _, a) in zip(qa.question, FAQ):
            with st.expander(q):
                st.markdown(a)
        pdf_box("business_questions", "Zippto: Business Questions", [("Answers", qa[["question", "answer"]])])

else:
    st.title("AI Assistant")
    st.caption("Local Qwen. Answers use the current sidebar filters.")
    chat = st.session_state.setdefault("chat", [])
    cols, asked = st.columns(3), None
    for n, (question, _) in enumerate(SIX):
        if cols[n % 3].button(question, width="stretch", key=f"six{n}"):
            asked = question
    box = st.container(height=420, border=True)
    asked = st.chat_input("Ask about your data") or asked
    for msg in chat:
        box.chat_message(msg["role"]).write(msg["content"])
    if asked:
        box.chat_message("user").write(asked)
        try:
            answer = quick_answer(asked)
            if answer:
                box.chat_message("assistant").markdown(answer)
            else:
                context = {"filtered_metrics": summary, "cities": city_table().to_dict("records")}
                answer = box.chat_message("assistant").write_stream(stream_answer(asked, context))
            chat += [{"role": "user", "content": asked}, {"role": "assistant", "content": answer}]
        except Exception as error:
            box.error(str(error))