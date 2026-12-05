import math
from pathlib import Path
import pandas as pd, streamlit as st, altair as alt

ROOT = Path(__file__).resolve().parent.parent
st.set_page_config(page_title="Suryavolt · Silent Fleet", page_icon=":material/bolt:", layout="wide")

@st.cache_data
def load():
    area  = pd.read_csv(ROOT/"outputs/area_ranking.csv", index_col=0)
    cuts  = pd.read_csv(ROOT/"outputs/cut_durations.csv")
    homes = pd.read_csv(ROOT/"outputs/households.csv", index_col=0)
    calls = pd.read_csv(ROOT/"outputs/call_list.csv", index_col=0)
    cat   = pd.read_csv(ROOT/"data/catalogue.csv")
    dev   = pd.read_csv(ROOT/"data/devices.csv")
    daily = pd.read_parquet(ROOT/"data_clean/daily.parquet",
                            columns=["device_id","date","soh","temp_max","soc_min","E01","outage_n"])
    daily["date"] = pd.to_datetime(daily["date"])
    return area, cuts, homes, calls, cat, dev, daily
area, cuts, homes, calls, cat, dev, daily = load()

# ---------- Real, cited figures ----------
YIELD, EXPORT_RATE, PV_PER_KWP, SQFT_PER_KWP = 4.12, 3.89, 42000, 100
def subsidy(kwp):  # PM Surya Ghar: ₹30k/kW first 2 kW, ₹18k 3rd kW, max ₹78k
    return min(kwp, 2)*30000 + max(0, min(kwp, 3) - 2)*18000
APPL = {"Lights":60, "Fans":150, "TV":100, "Wi-Fi":15,
        "Laptop":65, "Fridge":150, "Water pump":750, "AC":1300}
MOTORS = {"Fridge", "Water pump", "AC"}
ROOF = {"No roof I can use":0, "Small (1 car-park)":150, "Medium (2 car-parks)":300, "Large (terrace)":600}
rs = lambda x: f"₹{x:,.0f}"
def ym(m):
    if m is None: return "Never"
    if m < 1: return "Under 1 month"
    y, mo = divmod(int(round(m)), 12)
    return (f"{y} yr " if y else "") + (f"{mo} mo" if mo else "")

# ---------- Theme ----------
T = dict(bg="#F5F3FA", card="#FFFFFF", soft="#EDE7FB", text="#140F2B", muted="#5B5670", line="#DDD3F7", acc="#7C3AED")
st.markdown(f"<style>:root{{--bg:{T['bg']};--card:{T['card']};--soft:{T['soft']};--text:{T['text']};"
            f"--muted:{T['muted']};--line:{T['line']};--acc:{T['acc']};}}</style>", unsafe_allow_html=True)
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@600;700&family=Inter:wght@400;500;600&display=swap');
.stApp {background:var(--bg);}
[data-testid="stHeader"], #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] {display:none !important;}
/* dropdown menus: always readable */
div[data-baseweb="popover"], div[data-baseweb="popover"] > div, ul[role="listbox"], li[role="option"] {background:var(--card) !important;}
div[data-baseweb="popover"] *, li[role="option"] * {color:var(--text) !important;}
li[role="option"]:hover, li[role="option"][aria-selected="true"] {background:var(--soft) !important;}
/* tabs */
button[data-baseweb="tab"] {color:var(--muted) !important;}
button[data-baseweb="tab"][aria-selected="true"] p {color:var(--acc) !important;}
div[data-baseweb="tab-highlight"] {background:linear-gradient(90deg,#7C3AED,#4F46E5) !important; height:3px;}
div[data-baseweb="tab-border"] {background:var(--line) !important;}
/* sliders, toggles, checkboxes in brand purple */
div[role="slider"] {background:var(--acc) !important; border-color:var(--acc) !important;}
[data-testid="stSliderThumbValue"], [data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"] {color:var(--text) !important;}
html, body, .stApp, p, label, span, li, div {font-family:'Inter',Arial,sans-serif; color:var(--text);}
h1,h2,h3,h4 {font-family:'Poppins',Arial,sans-serif !important; color:var(--text) !important;}
.block-container {padding-top:2.2rem; max-width:1250px;}
.eyebrow {color:var(--acc); font-weight:700; letter-spacing:.18em; font-size:12px; text-transform:uppercase; margin:0;}
.hero-title {font-family:'Poppins',Arial; font-size:36px; font-weight:700; margin:2px 0 2px; color:var(--text);}
.sub {color:var(--muted); font-size:15px; margin-bottom:4px;}
.step {display:flex; align-items:center; gap:10px; margin:16px 0 6px;}
.num {background:linear-gradient(135deg,#8B5CF6,#4F46E5); color:#fff !important; border-radius:50%; width:28px; height:28px; display:flex;
      align-items:center; justify-content:center; font-weight:700; font-size:14px;}
.steptxt {font-family:'Poppins',Arial; font-weight:600; font-size:17px;}
.note {background:var(--soft); border-radius:14px; padding:12px 16px; font-size:15px;}
.hero {background:linear-gradient(135deg,#7C3AED 0%,#5B21B6 55%,#312E81 100%); border-radius:20px; padding:22px 26px; margin-top:8px;}
.hero * {color:#fff !important;}
.hero .k {font-size:12px; letter-spacing:.15em; text-transform:uppercase; opacity:.85; margin:0;}
.hero .h {font-family:'Poppins',Arial; font-size:26px; font-weight:700; margin:4px 0 6px;}
.tiles {display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin-top:14px;}
.tile {background:rgba(255,255,255,.14); border-radius:14px; padding:12px 14px;}
.tile .l {font-size:12px; opacity:.85; margin:0;} .tile .v {font-family:'Poppins',Arial; font-size:22px; font-weight:700; margin:2px 0 0;}
.kpis {display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin:8px 0 14px;}
.kpi {background:linear-gradient(180deg,#FFFFFF 0%,#F8F5FF 100%); box-shadow:0 4px 14px rgba(76,29,149,.06); border:1px solid var(--line); border-radius:16px; padding:14px 16px;}
.kpi .v {font-family:'Poppins',Arial; font-size:30px; font-weight:700; margin:0; background:linear-gradient(90deg,#7C3AED,#4F46E5); -webkit-background-clip:text; -webkit-text-fill-color:transparent;}
.kpi .l {font-size:13px; color:var(--muted); margin:0;}
.cards {display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:14px;}
.card {background:var(--card); box-shadow:0 4px 14px rgba(76,29,149,.05); border:1px solid var(--line); border-radius:18px; padding:16px 18px;}
.card.best {border:2px solid var(--acc);}
.badge {display:inline-block; font-size:11px; font-weight:600; padding:3px 10px; border-radius:20px; margin:0 6px 8px 0;}
.b-ok {background:#22c55e26; color:#16a34a !important;} .b-no {background:#ef444426; color:#dc2626 !important;}
.b-amb {background:#f59e0b26; color:#d97706 !important;} .b-grey {background:#94a3b826; color:#64748b !important;}
.b-best {background:var(--acc); color:#fff !important;}
.card h4 {margin:0 0 4px; font-size:17px;} .card .w {font-size:13px; color:var(--muted); min-height:40px;}
.row {display:flex; justify-content:space-between; border-top:1px solid var(--line); padding:7px 0; font-size:14px;}
.row span:first-child {color:var(--muted);} .row span:last-child {font-weight:600; text-align:right;}
.say {border-left:none; background:var(--soft); border-radius:12px; padding:12px 14px; font-size:15px; font-style:italic;}
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div, input {background:var(--card) !important; color:var(--text) !important; border-color:var(--line) !important;}
div[data-testid="stExpander"] {background:var(--card); border:1px solid var(--line); border-radius:14px;}
button[data-baseweb="tab"] p {font-size:16px; font-weight:600;}
.use {background:var(--card); border:1px solid var(--line); border-radius:14px; padding:10px 16px; font-size:14px; color:var(--muted); margin:6px 0 12px;}
.use b {color:var(--text);}
.mini {background:var(--card); border:1px solid var(--line); border-radius:12px; padding:9px 14px; font-size:14px; line-height:1.35;}
.mini span {color:var(--muted); font-size:13px;}
.mini.sel {border:2px solid var(--acc); background:var(--soft);}
.grp {font-family:'Poppins',Arial; font-weight:600; font-size:15px; margin:12px 0 6px;}
.dot {display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:6px;}
.stButton button, .stDownloadButton button {background:var(--card); border:1px solid var(--acc); color:var(--acc) !important;
    border-radius:10px; font-weight:600;}
.stButton button p, .stDownloadButton button p {color:var(--acc) !important;}
.stButton button:hover, .stDownloadButton button:hover {background:linear-gradient(135deg,#7C3AED,#4F46E5); color:#fff !important;}
.stButton button:hover p, .stDownloadButton button:hover p {color:#fff !important;}
div[data-testid="stVerticalBlockBorderWrapper"] {background:var(--card); border-color:var(--line) !important; border-radius:18px;}
.topbar {background:linear-gradient(120deg,#140F2B 0%,#2E1065 55%,#6D28D9 100%); border-radius:22px; padding:22px 28px; margin-bottom:14px;
         box-shadow:0 10px 30px rgba(46,16,101,.25);}
.topbar * {color:#fff !important;}
.brand {display:flex; align-items:center; gap:12px; margin-bottom:10px;}
.brand .name {font-family:'Poppins',Arial; font-size:20px; font-weight:700; letter-spacing:.02em;}
.brand .tag {font-size:12px; opacity:.75; letter-spacing:.12em; text-transform:uppercase;}
.topbar .t {font-family:'Poppins',Arial; font-size:32px; font-weight:700; margin:0;}
.topbar .s {opacity:.8; font-size:15px; margin:4px 0 0;}
.legend {font-size:13px; color:var(--muted);}
.filters {background:var(--card); border:1px solid var(--line); border-radius:16px; padding:4px 16px 0; margin-bottom:12px;}
.root {display:inline-block; background:#140F2B; color:#fff !important; font-family:'Poppins',Arial; font-weight:600; padding:8px 22px; border-radius:30px; margin-bottom:6px;}
.why {font-size:14px; margin:4px 0 4px;}
.tree {height:14px; border-left:2px solid #CBD5E1; margin-left:60px;}
.why2 {font-size:13px; margin:0 0 4px; color:var(--muted) !important;}
.plan {width:100%; border-collapse:separate; border-spacing:0; background:var(--card); border:1px solid var(--line); border-radius:16px; overflow:hidden; font-size:14px;}
.plan th {background:var(--soft); color:var(--acc) !important; text-align:left; padding:10px 12px; font-size:12px; letter-spacing:.08em; text-transform:uppercase;}
.plan td {padding:12px; border-top:1px solid var(--line); vertical-align:top;}
.why2 b {color:var(--acc) !important;}
.hint {background:var(--soft); border-radius:10px; padding:9px 12px; font-size:13px; margin:-4px 0 4px;}
.chip {font-size:11px; font-weight:600; padding:2px 9px; border-radius:20px;}
.own {font-size:12px !important; color:var(--acc) !important;}
.mini {transition:all .15s;} .mini:hover {border-color:var(--acc);}
.barrow {display:grid; grid-template-columns:1.6fr 2fr .5fr; gap:10px; align-items:center; margin:8px 0;}
.bl {font-size:13px;} .bt {background:var(--soft); border-radius:8px; height:14px; overflow:hidden;}
.bf {height:14px; border-radius:8px;} .bv {font-weight:700; font-size:14px; text-align:right;}
.flow {display:flex; flex-wrap:wrap; align-items:center; gap:4px; margin:6px 0 10px;}
.fs {background:var(--soft); color:var(--acc) !important; font-weight:600; font-size:12px; padding:3px 9px; border-radius:20px;}
.arr {color:var(--muted) !important; font-size:13px;}
.rd .cat {font-size:11px; font-weight:700; letter-spacing:.12em; text-transform:uppercase; color:var(--acc) !important; margin:0 0 2px;}
.rd .u {font-size:13px; color:var(--muted) !important; font-weight:400;}
.ok, .bad {font-size:13px; border-radius:10px; padding:7px 10px; margin-top:6px;}
.ok {background:#16a34a14;} .ok b {color:#15803d !important; margin-right:6px;}
.bad {background:#dc262614;} .bad b {color:#b91c1c !important; margin-right:6px;}
.fcs {display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:10px;}
.fc {background:var(--card); border:1px solid var(--line); border-radius:12px; padding:10px 12px; font-size:13px;}
.fc b {display:block; color:var(--acc) !important; font-family:'Poppins',Arial; font-size:16px;}
.stButton button[kind="primary"] {background:linear-gradient(135deg,#7C3AED,#4F46E5) !important; border:none !important;}
.stButton button[kind="primary"] p {color:#fff !important;}
div[role="radiogroup"] label:has(input:checked) p {color:var(--acc) !important; font-weight:700;}
</style>""", unsafe_allow_html=True)
st.markdown("""<div class='topbar'><div class='brand'><svg width="40" height="40" viewBox="0 0 48 48"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#A78BFA"/><stop offset="1" stop-color="#6D28D9"/></linearGradient></defs><rect width="48" height="48" rx="12" fill="url(#g)"/><circle cx="24" cy="24" r="11" fill="none" stroke="#fff" stroke-width="2.5"/><path d="M26.5 13 L18 26 H23.5 L21.5 35 L30 22 H24.5 Z" fill="#FDE68A"/></svg><div><div class='name'>Suryavolt</div><div class='tag'>Power Systems · The Silent Fleet</div></div></div><p class='s'>Built from 12 months of readings from 54 connected homes in Bengaluru (May 2025 – Apr 2026).</p></div>""", unsafe_allow_html=True)

def step(n, txt): st.markdown(f"<div class='step'><div class='num'>{n}</div><div class='steptxt'>{txt}</div></div>", unsafe_allow_html=True)
def style(ch, h=260):
    return ch.properties(height=h).configure(background="transparent").configure_axis(
        labelColor=T["muted"], titleColor=T["text"], gridColor=T["line"], domainColor=T["line"]).configure_legend(
        labelColor=T["text"], titleColor=T["text"]).configure_view(stroke=None)

tab4, tab1, tab2, tab3 = st.tabs([":material/menu_book: Field guide", ":material/call: Who to call", ":material/map: Where to sell", ":material/shopping_cart: What to buy"])

# =====================================================================  1. WHO TO CALL
OWNERS = ["Customer care (phone call)", "Field technician (home visit)", "Sales (upgrade quote)", "Unassigned"]
OWNER_JOB = {"Customer care (phone call)": "Calls the customer, explains the issue and offers the ₹2,400 Battery Health Plan.",
             "Field technician (home visit)": "Visits the home: fixes inverter settings, moves heavy loads off backup, checks the battery.",
             "Sales (upgrade quote)": "Quotes a larger battery or a right-sized system.",
             "Unassigned": "Nobody owns this yet."}
STATUS = ["To call", "Called", "Visit booked", "Resolved"]
STATUS_NEXT = {"To call": "Next: make the first call today.", "Called": "Next: book the visit or send the quote.",
               "Visit booked": "Next: technician visits, then confirm the fix in the data.", "Resolved": "Done. Keep watching the readings."}
SCOL = {"To call":"#94A3B8", "Called":"#0EA5E9", "Visit booked":"#F59E0B", "Resolved":"#16A34A"}
W = st.session_state.setdefault("work", {})
def default_owner(r):
    o = str(r.offer).lower()
    if "visit" in o or "warranty" in o or "load" in o or "move" in o:
        return "Field technician (home visit)", "it needs someone at the home"
    if ("larger" in o or "upgrade" in o or "resize" in o) and "plan" not in o:
        return "Sales (upgrade quote)", "the fix is a bigger battery or system"
    return "Customer care (phone call)", "a phone call and the Health Plan can handle it"
def save(i):
    W[i] = {"owner": st.session_state[f"own_{i}"], "status": st.session_state[f"st_{i}"], "note": st.session_state[f"nt_{i}"]}
    st.toast(f"Saved: {i} is now '{W[i]['status']}', owner {W[i]['owner'].split(' (')[0]}", icon=":material/check_circle:")
def state_of(i, r): return W.get(i, {"owner": default_owner(r)[0], "status": "To call", "note": ""})

with tab1:
    _h1, _h2 = st.columns([6, 1])
    with _h2.popover("How to use", icon=":material/help:", use_container_width=True):
        st.markdown("**Who to call: how to use**\n\n1. Filter by area or battery type if you only cover some homes.\n2. In the call sheet, press **View →** on a home.\n3. On the right: read **what to say**, make the **offer**, and check **why**.\n4. Assign it to the right team and update the status. The progress bar at the top tracks the week.\n5. Download the call sheet to share with the team.")
    PCOL = {"Call THIS WEEK":"#DC2626", "Call this month":"#F59E0B", "Monitor":"#94A3B8"}
    PBADGE = {"Call THIS WEEK":"b-no", "Call this month":"b-amb", "Monitor":"b-grey"}
    allc = calls.join(dev.set_index("device_id")[["lat","lon"]])
    f1, f2, f3 = st.columns([1.3, 1.4, 1.8])
    fa = f1.selectbox("Area", ["All areas"] + sorted(allc.area.dropna().unique()), key="f_area1")
    fb = f2.radio("Battery type", ["All", "Lithium", "Lead-acid"], horizontal=True, key="f_bat1")
    cl = allc.copy()
    if fa != "All areas": cl = cl[cl.area == fa]
    if fb != "All": cl = cl[cl.battery_chemistry == ("lfp" if fb == "Lithium" else "lead_acid")]
    hl = {i: f"{i} · {r.area} · {r.model.replace('Suryavolt ','')} · {r.priority.replace('Call ','')}" for i, r in allc.iterrows()}
    fh = f3.selectbox(f"Find a home ({len(cl)} shown)", ["Choose a home…"] + list(cl.sort_values("score", ascending=False).index),
                      format_func=lambda i: hl.get(i, i), key=f"f_home1_{fa}_{fb}")
    if cl.empty:
        st.warning("No homes match these filters. Showing all homes."); cl = allc.copy()
    todo = cl[cl.priority != "Monitor"].sort_values("score", ascending=False)
    if fh != "Choose a home…":
        st.session_state.pick = fh
    if "pick" not in st.session_state or st.session_state.pick not in cl.index:
        st.session_state.pick = todo.index[0] if len(todo) else cl.index[0]

    done = sum(state_of(i, r)["status"] != "To call" for i, r in todo.iterrows())
    resolved = sum(state_of(i, r)["status"] == "Resolved" for i, r in todo.iterrows())
    vc = cl.priority.value_counts()
    st.markdown(f"""<div class='kpis'>
      <div class='kpi'><p class='v'>{vc.get('Call THIS WEEK',0)}</p><p class='l'>homes to call this week</p></div>
      <div class='kpi'><p class='v'>{vc.get('Call this month',0)}</p><p class='l'>homes to call this month</p></div>
      <div class='kpi'><p class='v'>{done} / {len(todo)}</p><p class='l'>contacted so far</p></div>
      <div class='kpi'><p class='v'>{resolved}</p><p class='l'>resolved</p></div>
    </div>""", unsafe_allow_html=True)
    st.progress(done / len(todo) if len(todo) else 1.0, text=f"Call sheet progress: {done} of {len(todo)} homes contacted")

    lcol, rcol = st.columns([1, 1.25], gap="large")
    with lcol:
        st.markdown("<p class='eyebrow'>Call sheet · press View to see the details</p>", unsafe_allow_html=True)
        if not len(todo):
            st.success("No home in this selection needs a call. Everything here looks healthy.")
        for pr, lab in [("Call THIS WEEK", "Call this week"), ("Call this month", "Call this month")]:
            sub = todo[todo.priority == pr]
            if not len(sub): continue
            st.markdown(f"<div class='grp'><span class='dot' style='background:{PCOL[pr]}'></span>{lab} ({len(sub)})</div>",
                        unsafe_allow_html=True)
            for i, r in sub.iterrows():
                stt = state_of(i, r)
                first = str(r.evidence).split(";")[0].strip()
                chip = f"<span class='chip' style='background:{SCOL[stt['status']]}22;color:{SCOL[stt['status']]}'>{stt['status']}</span>"
                ca, cb = st.columns([5, 1.3], vertical_alignment="center")
                ca.markdown(f"<div class='mini {'sel' if i == st.session_state.pick else ''}'>"
                            f"<div style='display:flex;justify-content:space-between'><b>{i} · {r.area}</b>{chip}</div>"
                            f"<span>{first}</span><br><span class='own'>Owner: {stt['owner'].split(' (')[0]}</span></div>", unsafe_allow_html=True)
                if cb.button("View →", key=f"o{i}", use_container_width=True, help="Show what to say, the offer and the evidence",
                             type="primary" if i == st.session_state.pick else "secondary"):
                    st.session_state.pick = i
                    st.rerun()
        exp = todo[["priority","area","model","evidence","what_to_say","offer"]].copy()
        exp["owner"] = [state_of(i, r)["owner"] for i, r in todo.iterrows()]
        exp["status"] = [state_of(i, r)["status"] for i, r in todo.iterrows()]
        exp["notes"] = [state_of(i, r)["note"] for i, r in todo.iterrows()]
        st.download_button("Download call sheet with owners and status", exp.to_csv().encode(), "call_sheet.csv",
                           icon=":material/download:", use_container_width=True)
        st.markdown("<p class='eyebrow' style='margin-top:18px'>Where they are</p>", unsafe_allow_html=True)
        mp = cl.dropna(subset=["lat","lon"]).copy()
        mp["color"] = mp.priority.map(PCOL); mp["size"] = mp.priority.map({"Call THIS WEEK":420, "Call this month":300, "Monitor":160})
        st.map(mp, latitude="lat", longitude="lon", color="color", size="size", zoom=9, height=300)
        st.markdown("<p class='legend'><span class='dot' style='background:#DC2626'></span>Call this week "
                    "<span class='dot' style='background:#F59E0B;margin-left:14px'></span>Call this month "
                    "<span class='dot' style='background:#94A3B8;margin-left:14px'></span>Healthy, keep watching</p>", unsafe_allow_html=True)
    with rcol:
        pick = st.session_state.pick
        r = allc.loc[pick]
        stt = state_of(pick, r)
        with st.container(border=True):
            ev = [e.strip() for e in str(r.evidence).split(";") if e.strip() and e.strip() != "nan"]
            chem = str(r.battery_chemistry).replace("lfp", "lithium (LFP)").replace("lead_acid", "lead-acid")
            st.markdown(f"<span class='badge {PBADGE.get(r.priority,'b-grey')}'>{r.priority}</span>"
                        f"<h3 style='margin:0'>{pick} · {r.area}</h3><p class='sub'>{r.model} · {chem} battery</p>",
                        unsafe_allow_html=True)
            if isinstance(r.what_to_say, str) and r.what_to_say:
                st.markdown("**1. Say this on the call**")
                st.markdown(f"<div class='say'>“{r.what_to_say}”</div>", unsafe_allow_html=True)
            if isinstance(r.offer, str) and r.offer:
                st.markdown(f"**2. Offer:** {r.offer}")
            st.markdown("**3. Why: what the data shows**")
            st.markdown("\n".join(f"- {e}" for e in ev) if ev else "- Nothing unusual this year.")

            st.markdown("<p class='eyebrow' style='margin-top:12px'>4. Who handles it</p>", unsafe_allow_html=True)
            sug, why = default_owner(r)
            st.selectbox("Assign to", OWNERS, index=OWNERS.index(stt["owner"]), key=f"own_{pick}", on_change=save, args=(pick,))
            cur_owner = st.session_state.get(f"own_{pick}", stt["owner"])
            st.markdown(f"<div class='hint'><b>Suggested: {sug.split(' (')[0]}</b>, because {why}.<br>{OWNER_JOB[cur_owner]}</div>",
                        unsafe_allow_html=True)
            st.markdown("<p class='eyebrow' style='margin-top:12px'>5. Progress</p>", unsafe_allow_html=True)
            st.radio("Status", STATUS, index=STATUS.index(stt["status"]), horizontal=True, key=f"st_{pick}", on_change=save, args=(pick,),
                     label_visibility="collapsed")
            st.caption(STATUS_NEXT[st.session_state.get(f"st_{pick}", stt["status"])] + "  ·  Changes save automatically, no submit needed.")
            st.text_area("Notes from the call or visit", value=stt["note"], key=f"nt_{pick}", on_change=save, args=(pick,),
                         placeholder="e.g. Customer agreed to a visit on Thursday; AC moved off the backup circuit.", height=80)

            hd = daily[daily.device_id == pick]
            if hd.soh.notna().any():
                y, t = "soh", "Battery health (%)"
            else:
                y, t = "soc_min", "Lowest charge each day (%)"
            base = alt.Chart(hd).encode(x=alt.X("date:T", title=None))
            c1 = base.mark_line(color=T["acc"], strokeWidth=2.5).encode(y=alt.Y(f"{y}:Q", title=None, scale=alt.Scale(zero=False)),
                                                                         tooltip=[alt.Tooltip("date:T"), alt.Tooltip(f"{y}:Q", format=".1f")])
            c2 = base.mark_line(color="#F59E0B", strokeWidth=1.5).encode(y=alt.Y("temp_max:Q", title=None, scale=alt.Scale(zero=False)),
                                                                        tooltip=[alt.Tooltip("date:T"), alt.Tooltip("temp_max:Q", format=".1f")])
            st.markdown(f"<p class='eyebrow' style='margin-top:10px'>{t}, over the year</p>", unsafe_allow_html=True)
            st.altair_chart(style(c1, 150), use_container_width=True, theme=None)
            st.markdown("<p class='eyebrow'>Max battery temperature (°C), over the year</p>", unsafe_allow_html=True)
            st.altair_chart(style(c2, 120), use_container_width=True, theme=None)

# =====================================================================  2. WHERE TO SELL
with tab2:
    _h1, _h2 = st.columns([6, 1])
    with _h2.popover("How to use", icon=":material/help:", use_container_width=True):
        st.markdown("**Where to sell: how to use**\n\nAreas are ranked by how many hours the power actually went off in our customers' homes.\n\n**Step 1** shows where cuts hurt most and a suggested budget split. **Step 2** says what to sell and what to avoid in each market. **Step 3** ranks every area. **Step 4** compares what we sold in one area with what fits.")
    ar = area.copy()
    ar["mkt"] = ar.segment.str[0]
    MCOL = {"A":"#7C3AED", "B":"#A78BFA", "C":"#94A3B8"}
    MNAME = {"A":"Long & frequent cuts", "B":"Long cuts, in bursts", "C":"Short blips"}
    MWHY = {"A":"7–14 hours a month without power. Customers want peace of mind every day.",
            "B":"Fewer cuts, but long ones that come in bad weeks.",
            "C":"Under 2 hours a month; 9 in 10 cuts end within about 20 minutes."}
    MSELL = {"A":"Solar hybrid, with the battery sized to the panels (at least 1 kWh per kW of solar)",
             "B":"Value backup inverter + long-backup tubular battery",
             "C":"Small pure-sine backup; sell solar to cut the bill, not as backup"}
    MAVOID = {"A":"Small batteries under big solar arrays: they wear out about 3× faster",
              "B":"Solar without a battery for backup: it switches off in a power cut",
              "C":"3,750 VA units: customers here use under 10% of them"}
    share = (ar.groupby("mkt").cut_hrs_per_month.sum() / ar.cut_hrs_per_month.sum() * 100).round(0)
    _A = ", ".join(ar[ar.mkt == "A"].sort_values("cut_hrs_per_month", ascending=False).index)
    _B = ", ".join(ar[ar.mkt == "B"].sort_values("cut_hrs_per_month", ascending=False).index)
    _C = ", ".join(ar[ar.mkt == "C"].sort_values("cut_hrs_per_month", ascending=False).index)
    _w, _b = ar.cut_hrs_per_month.idxmax(), ar.cut_hrs_per_month.idxmin()
    _gap = ar.cut_hrs_per_month.max() / max(ar.cut_hrs_per_month.min(), 0.01)
    _burst = ar.worst4wk_share.idxmax() if "worst4wk_share" in ar else "Jayanagar"
    _bv = ar.worst4wk_share.max()*100 if "worst4wk_share" in ar else 24
    st.markdown(f"""<div class='hero'><p class='k'>Is Bengaluru one market?</p>
    <p class='h'>No. The devices show three different markets.</p>
    <div class='tiles'>
     <div class='tile'><p class='l'>How long homes sit without power</p><p class='v'>{_gap:.0f}× gap</p><p class='l'>{_w} {ar.loc[_w,'cut_hrs_per_month']:.1f} h vs {_b} {ar.loc[_b,'cut_hrs_per_month']:.2f} h a month</p></div>
     <div class='tile'><p class='l'>How often the power goes</p><p class='v'>{ar.cuts_per_month.max():.0f} vs {ar.cuts_per_month.min():.0f}</p><p class='l'>cuts a month, worst vs best area</p></div>
     <div class='tile'><p class='l'>How long a cut lasts (9 in 10)</p><p class='v'>{ar.p90_min.max():.0f} vs {ar.p90_min.min():.0f} min</p><p class='l'>longest vs shortest area</p></div>
     <div class='tile'><p class='l'>Cuts that come in bad weeks</p><p class='v'>{_bv:.0f}%</p><p class='l'>of {_burst}'s cuts fell in just 4 weeks</p></div>
    </div></div>""", unsafe_allow_html=True)
    st.markdown("<p class='eyebrow' style='margin-top:22px'>Where to invest, what to sell, to whom, and why</p>", unsafe_allow_html=True)
    plan = [("A", f"Invest most (~{share.get('A',0):.0f}% of budget)", _A,
             "Homes and small shops that lose power almost daily. They buy peace of mind.",
             "Solar hybrid (Helios 2750 / 3750) with a LithiumCore battery of at least 1 kWh per kW of panels",
             "7–14 hours a month without power; long cuts. Solar cuts the bill, the battery covers the cuts."),
            ("B", f"Invest steadily (~{share.get('B',0):.0f}%)", _B,
             "Families caught out by a bad week of long cuts.",
             "Backup inverter (Aria Pro 1100 / Aria Max 1600) + TallTubular 150Ah for long backup",
             "Fewer cuts, but 25–30 minutes each and bunched together. Backup time matters more than solar."),
            ("C", f"Invest least (~{share.get('C',0):.0f}%)", _C,
             "Work-from-home and bill-conscious homes. Cuts are short; the bill is the pain.",
             "Small pure-sine backup (Aria Pro 1000, ₹7,600); grid-tie solar (Helios GT) for big bills. Not 3,750 VA units.",
             "Under 2 hours a month; 9 in 10 cuts end within ~20 minutes. Homes here use under 10% of a 3,750 VA unit.")]
    rows = "".join(f"<tr><td><span class='badge b-best' style='background:{MCOL[k]}'>Market {k}</span><br><b>{inv}</b></td>"
                   f"<td>{where}</td><td>{who}</td><td><b>{what}</b></td><td>{why}</td></tr>" for k, inv, where, who, what, why in plan)
    st.markdown(f"""<table class='plan'><thead><tr><th>Invest</th><th>Where</th><th>Sell to whom</th><th>What to sell</th><th>Why (from the devices)</th></tr></thead>
      <tbody>{rows}</tbody></table>""", unsafe_allow_html=True)
    st.caption("Budget split = each market's share of total outage hours. Assumption: budget should follow customer pain until real sales data is joined.")
    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)

    st.markdown("<p class='eyebrow'>Step 1 · Where the power goes off most</p>", unsafe_allow_html=True)
    l, rgt = st.columns([1.3, 1], gap="large")
    with l:
        bd = ar.reset_index().rename(columns={"index":"area"})
        bd["Market"] = bd.mkt.map(lambda k: f"{k} · {MNAME[k]}")
        bar = alt.Chart(bd).mark_bar(cornerRadiusEnd=4).encode(
            y=alt.Y("area:N", sort="-x", title=None),
            x=alt.X("cut_hrs_per_month:Q", title="Hours without power, per home per month"),
            color=alt.Color("Market:N", scale=alt.Scale(domain=[f"{k} · {MNAME[k]}" for k in "ABC"], range=[MCOL[k] for k in "ABC"]),
                            legend=alt.Legend(orient="bottom", title=None)),
            tooltip=["area", alt.Tooltip("cut_hrs_per_month:Q", format=".1f", title="Hours/month"),
                     alt.Tooltip("cuts_per_month:Q", format=".0f", title="Cuts/month"), alt.Tooltip("p90_min:Q", title="9 in 10 cuts under (min)")])
        st.altair_chart(style(bar, 380), use_container_width=True, theme=None)
    with rgt:
        st.markdown("<div class='card'><h4>Suggested marketing budget split</h4>"
                    "<p class='w'>Today the budget is split evenly. Splitting it by hours without power instead:</p>" +
                    "".join(f"<div class='barrow'><div class='bl'><b>Market {k}</b> · {MNAME[k]}</div>"
                            f"<div class='bt'><div class='bf' style='width:{share.get(k,0)}%;background:{MCOL[k]}'></div></div>"
                            f"<div class='bv'>{share.get(k,0):.0f}%</div></div>" for k in "ABC") +
                    "<p class='w' style='margin-top:10px'>Assumption: budget follows customer pain (outage hours). "
                    "Adjust once real sales data is joined.</p></div>", unsafe_allow_html=True)

    st.markdown("<p class='eyebrow' style='margin-top:22px'>Step 2 · What to sell in each market</p>", unsafe_allow_html=True)
    cards = ""
    for k in "ABC":
        names = ", ".join(ar[ar.mkt == k].sort_values("cut_hrs_per_month", ascending=False).index)
        cards += (f"<div class='card'><span class='badge b-best' style='background:{MCOL[k]}'>Market {k}</span>"
                  f"<h4>{MNAME[k]}</h4><p class='w'>{names}</p>"
                  f"<div class='row'><span>What happens</span><span>{MWHY[k]}</span></div>"
                  f"<div class='row'><span>Sell</span><span>{MSELL[k]}</span></div>"
                  f"<div class='row'><span>Avoid</span><span>{MAVOID[k]}</span></div></div>")
    st.markdown(f"<div class='cards'>{cards}</div>", unsafe_allow_html=True)

    st.markdown("<p class='eyebrow' style='margin-top:22px'>Step 3 · Area ranking</p>", unsafe_allow_html=True)
    tb = ar.sort_values("cut_hrs_per_month", ascending=False).reset_index().rename(columns={"index":"area"})
    tb.insert(0, "Rank", range(1, len(tb) + 1))
    tb["Market"] = tb.mkt.map(lambda k: f"{k} · {MNAME[k]}")
    tb["Right-sized backup"] = tb.rec_inverter + " + " + tb.rec_battery
    show = tb[["Rank","area","Market","cuts_per_month","cut_hrs_per_month","p90_min","load_p95_w","Right-sized backup","rec_price"]].rename(columns={
        "area":"Area","cuts_per_month":"Cuts / month","cut_hrs_per_month":"Hours without power / month",
        "p90_min":"9 in 10 cuts end within (min)","load_p95_w":"Typical peak load (W)","rec_price":"Backup price (₹)"})
    st.dataframe(show, hide_index=True, use_container_width=True,
                 column_config={"Hours without power / month": st.column_config.ProgressColumn(format="%.1f", min_value=0,
                                    max_value=float(ar.cut_hrs_per_month.max())),
                                "Cuts / month": st.column_config.NumberColumn(format="%.0f"),
                                "Backup price (₹)": st.column_config.NumberColumn(format="₹%d")})

    st.markdown("<p class='eyebrow' style='margin-top:22px'>Step 4 · Check one area: what we sold vs what fits</p>", unsafe_allow_html=True)
    an = st.selectbox("Area", list(tb.area), key="area_pick2")
    x = ar.loc[an]
    st.markdown(f"""<div class='card'><h4>{an} · Market {x.mkt}: {MNAME[x.mkt]}</h4>
      <div class='row'><span>Power cuts per month (typical home)</span><span>{x.cuts_per_month:.0f}</span></div>
      <div class='row'><span>9 in 10 cuts are over within</span><span>{x.p90_min:.0f} min</span></div>
      <div class='row'><span>Typical peak load in these homes</span><span>{x.load_p95_w:.0f} W</span></div>
      <div class='row'><span>What fits (right-sized backup)</span><span>{x.rec_inverter} + {x.rec_battery} · {rs(x.rec_price)}</span></div>
      <div class='row'><span>What we have actually sold here</span><span>{x.models_sold}</span></div></div>""", unsafe_allow_html=True)

# =====================================================================  3. WHAT TO BUY
with tab3:
    _h1, _h2 = st.columns([6, 1])
    with _h2.popover("How to use", icon=":material/help:", use_container_width=True):
        st.markdown("**What to buy: how to use**\n\nUse this with the customer across the table. Answer the 6 questions together; the honest recommendation and every option, in rupees and months, appear below. Staff can adjust the grid price and load under **Advanced**.")
    left, right = st.columns([1.05, 1], gap="large")
    with left:
        step(1, "Who is the customer?")
        real = st.radio("customer", ["A home from our data", "A new walk-in customer"], horizontal=True,
                        label_visibility="collapsed").startswith("A home")
        if real:
            labels = {i: f"{i} · {r.area} · owns {r.model.replace('Suryavolt ','')}" for i, r in homes.iterrows()}
            ids = list(homes.index)
            hid = st.selectbox("home", ids, index=ids.index("SV-0043") if "SV-0043" in ids else 0,
                               format_func=lambda i: labels[i], label_visibility="collapsed")
            h = homes.loc[hid]; d_area, d_bill, d_load = h.area, int(round(h.units_month*8, -2)), int(h.load_p95_w)
        else:
            hid, h, d_area, d_bill, d_load = "walkin", None, area.index[0], 1600, None
        step(2, "Where do you live?")
        a_name = st.selectbox("area", list(area.index), index=list(area.index).index(d_area), label_visibility="collapsed")
        step(3, "Your monthly electricity bill")
        bill = st.slider("bill", 0, 10000, min(d_bill, 10000), 100, format="₹%d", key=f"b{hid}", label_visibility="collapsed")
    with right:
        step(4, "How much can you spend today?")
        budget = st.slider("budget", 0, 400000, 60000, 5000, format="₹%d", key=f"bu{hid}", label_visibility="collapsed")
        step(5, "Roof space for solar panels")
        roof = ROOF[st.radio("roof", list(ROOF), index=2, horizontal=True, label_visibility="collapsed")]
        step(6, "What must keep running in a power cut?")
        gcols = st.columns(4)
        must = [k for i, k in enumerate(APPL) if gcols[i % 4].checkbox(k, value=k in ["Lights","Fans","TV","Wi-Fi"], key=f"a{k}")]
    with st.expander("Advanced (for staff)", icon=":material/tune:"):
        ac1, ac2 = st.columns(2)
        rate = ac1.number_input("Grid price, all-in (₹ per unit)", value=8.0, step=0.1)
        prot_w = ac2.number_input("Power to keep on (watts)", value=int(d_load if real else max(sum(APPL[x] for x in must), 50)),
                                  step=50, key=f"w{hid}", help="Real homes: measured from the device. Walk-ins: from the ticked items.")

    need_w = prot_w * (1.5 if MOTORS & set(must) else 1.25)
    a, dur = area.loc[a_name], cuts.loc[cuts.area == a_name, "dur_min"]
    units = max(bill / rate, 1)
    covered = lambda mins: (dur <= mins).mean()*100 if len(dur) else 0
    ups = cat[cat.category=="home_ups"].sort_values("price_inr")
    tub = cat[cat.sku.str.startswith("BAT-TUB")].sort_values("usable_kwh")
    lfp = cat[cat.sku.str.startswith("BAT-LFP")].sort_values("usable_kwh")
    gti = cat[cat.category=="grid_tie_solar"].sort_values("price_inr")
    hyb = cat[cat.category=="solar_hybrid"].sort_values("price_inr")
    need_kwh = prot_w * a.p90_min / 60 / 1000

    opts = [dict(name="Buy nothing new", what="Keep what you have today.", up=0, sub=0, save=0, hrs=0, repl=0, kind="none")]
    if real and h.system_type == "solar_hybrid" and pd.notna(h.get("midday_grid_w")) and h.midday_grid_w > 200:
        opts.append(dict(name="Fix your settings", kind="fix",
            what=f"Your system uses grid power at midday (~{h.midday_grid_w:.0f} W) even when the sun is out. A ₹600 visit fixes it.",
            up=600, sub=0, save=h.midday_grid_w*5*30/1000*rate, hrs=0, repl=0))
    inv = ups[ups.rated_w >= need_w].head(1)
    if not inv.empty:
        inv = inv.iloc[0]; n = int(inv.system_voltage_v // 12)
        b = tub[tub.usable_kwh*n >= need_kwh].head(1); b = (b if not b.empty else tub.tail(1)).iloc[0]
        opts.append(dict(name="Backup inverter", kind="ups",
            what=f"{inv.product_name.replace('Suryavolt ','')} + {n} battery. Keeps the lights on. Does not lower your bill.",
            up=inv.price_inr + n*b.price_inr, sub=0, save=0, hrs=b.usable_kwh*n*1000/prot_w, repl=2*n*b.price_inr))
    kwp = max(1, min(round(units/(YIELD*30)), int(roof // SQFT_PER_KWP), 6))
    gen = kwp*YIELD*30
    sol = min(gen, units)*rate + max(gen-units, 0)*EXPORT_RATE
    if roof >= SQFT_PER_KWP:
        g = gti[gti.max_pv_wp >= kwp*1000].head(1)
        if not g.empty:
            g = g.iloc[0]
            opts.append(dict(name=f"Solar panels ({kwp} kW)", kind="solar",
                what="Lowers your bill. Switches OFF during a power cut (safety rule).",
                up=kwp*PV_PER_KWP + g.price_inr, sub=subsidy(kwp), save=sol, hrs=0, repl=0))
        hv = hyb[(hyb.max_pv_wp >= kwp*1000) & (hyb.rated_w >= need_w)].head(1)
        if not hv.empty:
            hv = hv.iloc[0]
            bl = lfp[lfp.system_voltage_v == hv.system_voltage_v].head(1).iloc[0]
            nb = math.ceil(max(kwp*1.0, need_kwh) / bl.usable_kwh)
            opts.append(dict(name=f"Solar + battery ({kwp} kW)", kind="hybrid",
                what="Lowers your bill AND keeps the lights on.",
                up=kwp*PV_PER_KWP + hv.price_inr + nb*bl.price_inr, sub=subsidy(kwp), save=0.9*sol,
                hrs=nb*bl.usable_kwh*1000/prot_w, repl=0))
    for o in opts:
        o["net"] = o["up"] - o["sub"]
        o["pay"] = o["net"]/o["save"] if o["save"] > 0 else None
        o["cov"] = covered(o["hrs"]*60)
        o["ten"] = o["save"]*120 - o["net"] - o["repl"]
        o["fits"] = o["up"] <= budget
    needs_backup = a.cut_hrs_per_month >= 5 or bool(MOTORS & set(must))
    ok = [o for o in opts if o["fits"]]
    pool = [o for o in ok if o["cov"] >= 90 or o["kind"] == "fix"] if needs_backup else ok
    best = max(pool or ok, key=lambda o: o["ten"])

    st.markdown(f"<div class='note' style='margin-top:18px'><b>{a_name}</b>: about <b>{a.cuts_per_month:.0f} power cuts a month</b>, "
                f"and 9 in 10 are over within <b>{a.p90_min:.0f} minutes</b>. This home uses about <b>{units:.0f} units</b> a month.</div>",
                unsafe_allow_html=True)
    ten_txt = ("ahead by " if best["ten"] >= 0 else "costs ") + rs(abs(best["ten"]))
    st.markdown(f"""<div class='hero'><p class='k'>Our honest recommendation</p><p class='h'>{best['name']}</p>
    <p style='margin:0;font-size:15px'>{best['what']}</p>
    <div class='tiles'>
     <div class='tile'><p class='l'>Pay today</p><p class='v'>{rs(best['up'])}</p></div>
     <div class='tile'><p class='l'>Saves every month</p><p class='v'>{rs(best['save'])}</p></div>
     <div class='tile'><p class='l'>Pays for itself in</p><p class='v'>{ym(best['pay']) if best['save'] else '—'}</p></div>
     <div class='tile'><p class='l'>Over 10 years</p><p class='v'>{ten_txt}</p></div>
    </div></div>""", unsafe_allow_html=True)

    st.markdown("<p class='eyebrow' style='margin-top:26px'>Compare</p><h3 style='margin-top:0'>Every option, side by side</h3>", unsafe_allow_html=True)
    cards = ""
    for o in sorted(opts, key=lambda o: o is not best):
        badges = ("<span class='badge b-best'>Best for you</span>" if o is best else "") + \
                 ("<span class='badge b-ok'>Within budget</span>" if o["fits"] else "<span class='badge b-no'>Over budget</span>")
        lights = f"Yes, {o['hrs']:.1f} h" if o["hrs"] > 0 else ("Keeps current" if o["kind"] in ("none", "fix") and real else "No")
        cards += f"""<div class='card {"best" if o is best else ""}'>{badges}<h4>{o['name']}</h4><p class='w'>{o['what']}</p>
          <div class='row'><span>Pay today</span><span>{rs(o['up'])}</span></div>
          <div class='row'><span>Government gives back</span><span>{rs(o['sub'])}</span></div>
          <div class='row'><span>Saves every month</span><span>{rs(o['save'])}</span></div>
          <div class='row'><span>Pays for itself in</span><span>{ym(o['pay']) if o['save'] else '—'}</span></div>
          <div class='row'><span>Lights on in a power cut?</span><span>{lights}</span></div></div>"""
    st.markdown(f"<div class='cards'>{cards}</div>", unsafe_allow_html=True)

    st.markdown("<p class='eyebrow' style='margin-top:26px'>Payback</p><h3 style='margin-top:0'>Which option pays you back, and how much</h3>", unsafe_allow_html=True)
    paying = [o for o in opts if o["save"] > 0]
    fast = min(paying, key=lambda o: o["pay"]) if paying else None
    most = max(opts, key=lambda o: o["ten"])
    msg = (f"<b>Fastest payback:</b> {fast['name']} ({ym(fast['pay'])}). " if fast else "No option here lowers the bill. ") + \
          (f"<b>Most money after 10 years:</b> {most['name']} ({rs(most['ten'])})." if most["ten"] > 0 else
           "<b>Over 10 years no option pays for itself</b>, so only buy for backup, not to save money.")
    st.markdown(f"<div class='note'>{msg}</div>", unsafe_allow_html=True)
    COL = {"none":"#94A3B8", "fix":T["acc"], "ups":"#F59E0B", "solar":"#0EA5E9", "hybrid":"#22C55E"}
    pb1, pb2 = st.columns(2, gap="large")
    with pb1:
        st.markdown("<p class='eyebrow' style='margin-top:12px'>How fast it pays for itself (months, shorter is better)</p>", unsafe_allow_html=True)
        if paying:
            dp = pd.DataFrame([dict(Option=o["name"], Months=round(o["pay"], 1), Label=ym(o["pay"]), Kind=o["kind"]) for o in paying])
            ch = alt.Chart(dp).mark_bar(cornerRadiusEnd=4).encode(
                y=alt.Y("Option:N", sort="x", title=None), x=alt.X("Months:Q", title=None),
                color=alt.Color("Kind:N", scale=alt.Scale(domain=list(COL), range=list(COL.values())), legend=None),
                tooltip=["Option", "Label"])
            txt = ch.mark_text(align="left", dx=5, color=T["text"]).encode(text="Label:N")
            st.altair_chart(style(ch + txt, 60 + 46*len(dp)), use_container_width=True, theme=None)
        else:
            st.caption("None of these options lowers the electricity bill.")
        nosave = [o["name"] for o in opts if o["save"] == 0 and o["kind"] != "none"]
        if nosave: st.caption("No bill saving (backup only): " + ", ".join(nosave))
    with pb2:
        st.markdown("<p class='eyebrow' style='margin-top:12px'>Money in your pocket after 10 years (₹, more is better)</p>", unsafe_allow_html=True)
        dg = pd.DataFrame([dict(Option=o["name"], Gain=o["ten"], Label=("+" if o["ten"] >= 0 else "−") + rs(abs(o["ten"])),
                                Col="#16A34A" if o["ten"] > 0 else ("#94A3B8" if o["ten"] == 0 else "#DC2626")) for o in opts])
        ch = alt.Chart(dg).mark_bar(cornerRadiusEnd=4).encode(
            y=alt.Y("Option:N", sort="-x", title=None), x=alt.X("Gain:Q", title=None, axis=alt.Axis(format="~s")),
            color=alt.Color("Col:N", scale=None), tooltip=["Option", "Label"])
        txt = ch.mark_text(align="left", dx=5, color=T["text"]).encode(text="Label:N")
        st.altair_chart(style(ch + txt, 60 + 46*len(dg)), use_container_width=True, theme=None)
        st.caption("Bill savings over 10 years, minus what you pay (after subsidy) and any battery replacements. Red = you are out of pocket.")
    st.markdown("<div class='note'>The government subsidy (PM Surya Ghar) arrives <b>after</b> installation, "
                "so the full amount is paid first. Solar earns about 25% less in the monsoon months (Jun–Sep).</div>",
                unsafe_allow_html=True)
    with st.expander("How we worked this out (assumptions & sources)"):
        st.markdown("""
- **Solar output** 4.12 kWh per kW per day: measured from Suryavolt's own grid-tie units (May 2025–Apr 2026).
- **Subsidy**: PM Surya Ghar, ₹30,000/kW for the first 2 kW + ₹18,000 for the 3rd kW, max ₹78,000. Batteries add nothing.
- **Selling extra solar**: ₹3.89/unit (KERC rooftop tariff, Aug 2026). **Grid price**: ₹8/unit all-in (adjustable).
- **Prices**: Suryavolt catalogue. Panels ₹42,000 per kW; ~100 sq ft of roof per kW.
- **Backup** sized to ride 9 in 10 of the area's cuts at this home's load, with 25% headroom (50% with motors).
- Solar + battery saves 90% of panels-only (battery losses). Lead-acid batteries replaced about every 4 years.
- **Real homes**: monthly units estimated from the inverter's load (backup-only circuits under-count).
""")

# =====================================================================  4. FIELD GUIDE
with tab4:
    _h1, _h2 = st.columns([6, 1])
    with _h2.popover("How to use", icon=":material/help:", use_container_width=True):
        st.markdown("**Field guide**\n\nStart with the product families to see what each machine does. "
                    "Then pick a group of readings, or jump to one, to see its unit, why it is recorded, and what healthy and worrying look like.")
    _h1.markdown("<p class='eyebrow'>Field guide</p><h3 style='margin-top:0'>What the machines do, and how to read them</h3>", unsafe_allow_html=True)

    # ---------- 1. Product hierarchy ----------
    st.markdown("<p class='eyebrow' style='margin-top:6px'>1 · The Suryavolt range</p>", unsafe_allow_html=True)
    st.markdown("<div class='why'><b>Why three kinds?</b> Homes differ in power cuts, bill size and roof space.</div>", unsafe_allow_html=True)
    FAM = [("home_ups", "Home UPS", "Aria", "#7C3AED", "#EDE7FB", ["Mains", "Inverter", "Battery", "Home"],
            "Stores mains power and runs the home during a cut.", "Homes with frequent cuts and no roof, or a tight budget.", "Lead-acid", "Yes", "No"),
           ("solar_hybrid", "Solar hybrid", "Helios", "#4F46E5", "#E0E7FF", ["Roof + Mains", "Inverter", "Battery", "Home"],
            "Uses the roof first, stores the rest, and backs up during a cut.", "Homes with a roof, a high bill AND frequent cuts.", "Lithium (LFP)", "Yes", "Yes"),
           ("grid_tie_solar", "Grid-tie solar", "Helios GT", "#9333EA", "#F3E8FF", ["Roof", "Inverter", "Home + BESCOM"],
            "Powers the home by day and sells the extra to BESCOM.", "Homes with a roof and a high bill, where cuts are rare.", "None", "No", "Yes")]
    cards = ""
    for key, name, brand, col, tint, flow, does, forwho, batt, backup, bill in FAM:
        items = cat[cat.category == key].sort_values("price_inr")
        models = ", ".join(items.product_name.str.replace("Suryavolt ", ""))
        rng = f"{rs(items.price_inr.min())} – {rs(items.price_inr.max())}"
        fl = "<span class='arr'>→</span>".join(f"<span class='fs' style='color:{col} !important'>{x}</span>" for x in flow)
        yes = lambda v: f"<span style='color:{'#15803d' if v == 'Yes' else '#b91c1c'} !important;font-weight:700'>{v}</span>"
        cards += (f"<div class='card' style='background:{tint};border-color:{tint}'><h4 style='color:{col} !important'>{name} · {brand}</h4>"
                  f"<div class='flow'>{fl}</div>"
                  f"<div class='row'><span>Works in a power cut?</span><span>{yes(backup)}</span></div>"
                  f"<div class='row'><span>Cuts the bill?</span><span>{yes(bill)}</span></div>"
                  f"<div class='row'><span>Price</span><span>{rng}</span></div></div>")
    st.markdown(f"<div class='cards'>{cards}</div>", unsafe_allow_html=True)
    adds = cat[cat.category.isin(["battery", "solar_kit", "service"])]
    with st.expander("Add-ons: batteries, panels and services", icon=":material/add_circle:"):
        st.dataframe(adds[["category","product_name","usable_kwh","price_inr","description"]].rename(columns={
            "category":"Type","product_name":"Product","usable_kwh":"Usable kWh","price_inr":"Price (₹)","description":"Note"}),
            hide_index=True, use_container_width=True, column_config={"Price (₹)": st.column_config.NumberColumn(format="₹%d")})

    # ---------- 2. Readings, grouped ----------
    st.markdown("<p class='eyebrow' style='margin-top:22px'>2 · What each reading means</p>", unsafe_allow_html=True)
    G = [("Power in", "Grid voltage", "V", "Mains voltage reaching the home.", "Spots power cuts and bad supply.", "216–244 V", "Under 100 V = power cut; out of range = E05"),
         ("Power in", "Grid power", "W", "Power taken from the mains. Negative = selling solar.", "Shows if solar is used or wasted.", "Low at midday in solar homes", "High at midday in a solar home = wrong settings"),
         ("Power in", "Solar power", "W", "Power coming from the roof panels.", "Proves the panels are producing.", "Close to panel size around noon", "Low on clear days = dirty or shaded panels"),
         ("Power out", "Load", "W", "Power the house is using right now.", "Sizing the right product; overload warnings.", "Under 80% of the inverter rating", "At or above the rating = E01 overload trip"),
         ("Battery now", "Battery voltage", "V", "The battery's 'pressure'; tracks charge.", "Cross-checks the charge reading.", "12.6–12.8 V per 12 V block at rest", "Under 11.8 V per 12 V block"),
         ("Battery now", "Battery current", "A", "Flow out of (+) or into (−) the battery.", "Shows charging vs discharging.", "Follows the load", "Old gateway units: sign is reversed"),
         ("Battery now", "State of charge (SOC)", "%", "How full the battery is right now.", "Tells how much backup time is left.", "Lead-acid stays above 50%", "Lead-acid below 50%; lithium below 5%"),
         ("Battery now", "Depth of discharge (DoD)", "%", "How far the battery was drained (100 − SOC).", "The biggest driver of battery wear.", "Lead-acid ≤ 50%; lithium ≤ 90%", "Deeper than that, every day"),
         ("Battery health", "State of health (SOH)", "%", "Capacity left compared with when new (lithium BMS, daily).", "Warns before the customer has to call.", "Above 90%; falls 2–3% a year", "Falling 5% a year or more"),
         ("Battery health", "Battery temperature", "°C", "Heat at the battery.", "Heat ages batteries faster than anything else.", "20–35 °C", "Above 40 °C, or rising week after week"),
         ("Battery health", "Cell imbalance", "mV", "Gap between the strongest and weakest cell (lithium).", "Early sign of a failing pack.", "Under 30 mV", "Over 80 mV"),
         ("Battery health", "Cycle count", "", "Full charge-and-drain cycles so far.", "Wear and warranty tracking.", "Rises slowly", "Drops to 0 = battery replaced or counter reset"),
         ("Status & alarms", "Battery status", "", "Charging, discharging or idle.", "What the battery is doing now.", "Matches the grid", "Discharging while the grid is on"),
         ("Status & alarms", "Fault code", "", "Alarm raised by the inverter (E00–E06).", "Explains trips and shutdowns.", "E00 (no fault)", "Repeated E01 (overload) or E03 (battery empty)")]
    GCOL = {"Power in":"#4F46E5", "Power out":"#4F46E5", "Battery now":"#7C3AED", "Battery health":"#7C3AED", "Status & alarms":"#9333EA"}
    g1, g2 = st.columns([2.2, 1.3])
    groups = ["All"] + list(dict.fromkeys(g[0] for g in G))
    fc = g1.radio("Group", groups, horizontal=True, key="f_cat4", label_visibility="collapsed")
    fq = g2.selectbox("Jump to a reading", ["All readings"] + [g[1] for g in G], key="f_rd4", label_visibility="collapsed")
    sel = [g for g in G if (fc == "All" or g[0] == fc) and (fq == "All readings" or g[1] == fq)]
    for grp in dict.fromkeys(g[0] for g in sel):
        st.markdown(f"<div class='grp' style='color:{GCOL[grp]} !important'><span class='dot' style='background:{GCOL[grp]}'></span>{grp}</div>", unsafe_allow_html=True)
        cards = ""
        for c, name, unit, what, why, good, bad in [g for g in sel if g[0] == grp]:
            cards += (f"<div class='card rd' title='{what}'><h4>{name}{(' <span class=u>(' + unit + ')</span>') if unit else ''}</h4>"
                      f"<p class='why2'>{why}</p>"
                      f"<div class='ok'><b>Healthy</b> {good}</div><div class='bad'><b>Worrying</b> {bad}</div></div>")
        st.markdown(f"<div class='cards'>{cards}</div>", unsafe_allow_html=True)

    # ---------- 3. SOH vs DoD ----------
    st.markdown("<p class='eyebrow' style='margin-top:22px'>3 · The two numbers that decide a battery's life</p>", unsafe_allow_html=True)
    st.markdown("""<div class='cards'>
      <div class='card'><h4>State of health (SOH): how much battery is left</h4><p class='w' style='min-height:0'>Like a phone battery that held a full day when new but now lasts until lunch. Only lithium batteries report it.</p>
        <div class='ok'><b>Healthy</b> Above 90%, losing 2–3% a year</div><div class='bad'><b>Worrying</b> Losing 5% a year or more: plan a replacement before it fails</div></div>
      <div class='card'><h4>Depth of discharge (DoD): how hard it is used</h4><p class='w' style='min-height:0'>Like how far you run a car's fuel tank down. Draining it deep every day wears it out much faster.</p>
        <div class='ok'><b>Healthy</b> Lead-acid ≤ 50% a day; lithium ≤ 90%</div><div class='bad'><b>Worrying</b> Deeper than that, every day: the battery is too small for the home</div></div>
    </div>""", unsafe_allow_html=True)

    # ---------- 4. Fault codes ----------
    st.markdown("<p class='eyebrow' style='margin-top:22px'>4 · Fault codes</p>", unsafe_allow_html=True)
    FC = [("E00","No fault"),("E01","Output overload"),("E02","Battery too hot"),("E03","Battery empty, output switched off"),
          ("E04","Battery cell imbalance"),("E05","Mains voltage out of range"),("E06","Sensor fault")]
    st.markdown("<div class='fcs'>" + "".join(f"<div class='fc'><b>{c}</b><span>{d}</span></div>" for c, d in FC) + "</div>", unsafe_allow_html=True)
    with st.expander("About the data (for analysts)", icon=":material/info:"):
        st.markdown("12 first-generation units report temperature in °F, time in UTC and battery current with the opposite sign, "
                    "and the platform's combined file left them out. They were converted and merged: 54 homes, 5.65 million readings. "
                    "Values such as 255% charge or −40 °C are 'no reading' codes from the device and were blanked.")