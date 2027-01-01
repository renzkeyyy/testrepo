import os
import json
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="PSE Stock Updates", page_icon="📈", layout="centered")

# --- CORPORATE DARK TERMINAL STYLING ---
st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');

        header[data-testid="stHeader"], #MainMenu, footer,
        [data-testid="stToolbar"], [data-testid="stDecoration"],
        [data-testid="stStatusWidget"], [data-testid="stElementToolbar"] { display: none !important; }

        html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
            background-color: #0B0E14 !important; color: #EDF2F7 !important;
            font-family: 'IBM Plex Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
        }
        .block-container { padding: 1.25rem 1.5rem 1rem 1.5rem !important; max-width: 810px !important; }

        .popup-eyebrow {
            font-family: 'IBM Plex Mono', monospace; font-size: 0.68rem; font-weight: 500;
            text-transform: uppercase; letter-spacing: 0.12em; color: #64748B; margin-bottom: 0.2rem;
        }
        .popup-title {
            font-size: 1.4rem; font-weight: 600; color: #F8FAFC;
            margin: 0; line-height: 1.2; letter-spacing: -0.02em;
        }
        .popup-subtitle {
            font-family: 'IBM Plex Mono', monospace; font-size: 0.78rem;
            color: #8A96A8; margin-top: 0.3rem;
        }
        .header-divider { border: 0; border-top: 1px solid #1F2733; margin: 0.85rem 0; }

        .breadth-wrap {
            background: #11161F; border: 1px solid #1F2733; border-radius: 8px;
            padding: 0.5rem 0.75rem 0.58rem; margin-bottom: 0.75rem;
        }
        .breadth-header {
            display: flex; justify-content: space-between; align-items: center;
            margin-bottom: 0.38rem; font-family: 'IBM Plex Mono', monospace;
            font-size: 0.7rem; letter-spacing: 0.06em;
        }
        .breadth-label { color: #64748B; text-transform: uppercase; font-weight: 500; }
        .breadth-counts { display: flex; gap: 0.75rem; font-weight: 500; }
        .breadth-up { color: #22C55E; } .breadth-flat { color: #94A3B8; } .breadth-down { color: #EF4444; }
        .breadth-track {
            display: flex; width: 100%; height: 5px; background: #1F2733;
            border-radius: 999px; overflow: hidden; gap: 2px;
        }
        .breadth-seg-up { background: #22C55E; height: 100%; }
        .breadth-seg-flat { background: #64748B; height: 100%; }
        .breadth-seg-down { background: #EF4444; height: 100%; }

        /* Clean, unclipped table frame */
        [data-testid="stDataFrame"] {
            background: transparent !important; border: none !important;
            padding: 0 !important; box-shadow: none !important;
        }
        [data-testid="stDataFrame"] > div { border-radius: 8px !important; }

        /* Hide Copy icon & Statistics inside three-dot column menu */
        [data-testid="stDataFrameColumnMenu"] [aria-label*="copy" i],
        [data-testid="stDataFrameColumnMenu"] [title*="copy" i],
        [data-testid="stDataFrameColumnMenu"] [data-testid*="copy" i],
        [data-testid="stDataFrameColumnMenu"] [data-testid*="stat" i],
        [data-testid="stDataFrameColumnMenu"] [aria-label*="stat" i],
        #portal button[aria-label*="copy" i], #portal button[title*="copy" i],
        #portal [data-testid*="copy" i], #portal [data-testid*="stat" i],
        #portal [aria-label*="stat" i], #portal [class*="Stat" i] { display: none !important; }

        [data-testid="stPopover"] > button, button[kind="secondary"] {
            background: #11161F !important; border: 1px solid #283344 !important;
            color: #E2E8F0 !important; border-radius: 8px !important;
            font-size: 0.82rem !important; font-weight: 500 !important; min-height: 2.2rem !important;
        }
        [data-testid="stPopover"] > button:hover, button[kind="secondary"]:hover {
            background: #171E2B !important; border-color: #475569 !important; color: #FFFFFF !important;
        }
        [data-testid="stPopoverBody"] {
            background: #11161F !important; border: 1px solid #283344 !important;
            border-radius: 8px !important; padding: 0.55rem 0.8rem !important;
        }
        .sort-menu-header {
            font-family: 'IBM Plex Mono', monospace; font-size: 0.68rem; text-transform: uppercase;
            letter-spacing: 0.1em; color: #64748B; margin-bottom: 0.4rem;
            padding-bottom: 0.35rem; border-bottom: 1px solid #1F2733;
        }
        button[kind="primary"] {
            background: #1D4ED8 !important; border: 1px solid #2563EB !important;
            color: #FFFFFF !important; border-radius: 8px !important;
            font-size: 0.85rem !important; font-weight: 600 !important;
        }
        button[kind="primary"]:hover { background: #2563EB !important; border-color: #3B82F6 !important; }

        [data-testid="stMetric"] {
            background: #11161F; border: 1px solid #1F2733; border-radius: 8px; padding: 0.6rem 0.75rem;
        }
        [data-testid="stMetricLabel"] {
            font-family: 'IBM Plex Mono', monospace !important; font-size: 0.68rem !important;
            text-transform: uppercase; letter-spacing: 0.08em; color: #8A96A8 !important;
        }
        [data-testid="stMetricValue"] {
            font-family: 'IBM Plex Mono', monospace !important; font-size: 1.05rem !important;
            font-weight: 600 !important; color: #F8FAFC !important; font-variant-numeric: tabular-nums;
        }
        [data-testid="stMetricDelta"] { font-family: 'IBM Plex Mono', monospace !important; font-size: 0.76rem !important; }
        [data-testid="stDialog"] > div > div {
            background: #0B0E14 !important; border: 1px solid #283344 !important; border-radius: 10px !important;
        }
        .modal-company { font-size: 1.2rem; font-weight: 600; color: #F8FAFC; margin-bottom: 0.15rem; }
        .modal-ticker-tag {
            font-family: 'IBM Plex Mono', monospace; font-size: 0.76rem; color: #93C5FD;
            background: #172554; border: 1px solid #1E3A8A; padding: 0.12rem 0.48rem;
            border-radius: 5px; margin-left: 0.45rem; vertical-align: middle;
        }
        .footer-hint { font-size: 0.78rem; color: #64748B; padding-top: 0.5rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- CONFIG & STATE ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FILE_PATH = os.path.join(BASE_DIR, "test_data.xlsx")
SORT_OPTIONS = {
    "Default (Sheet Order)": "Sort",
    "Change % (High → Low)": "Sort: Change ↓",
    "Change % (Low → High)": "Sort: Change ↑",
    "Price (High → Low)": "Sort: Price ↓",
    "Company (A → Z)": "Sort: A → Z",
}
for k, v in {
    "last_selected_cell": None,
    "table_key": 0,
    "sort_option": "Default (Sheet Order)",
    "prev_sort_option": "Default (Sheet Order)",
}.items():
    st.session_state.setdefault(k, v)


# --- DATA HELPERS ---
def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = [str(c).strip() for c in df.columns]
    rules = [("date", "Date"), ("company", "Company Name"), ("ticker", "Ticker Symbol"),
             ("symbol", "Ticker Symbol"), ("price", "Last Traded Price"),
             ("change", "Percent Change"), ("percent", "Percent Change")]
    col_map = {c: target for c in df.columns for key, target in rules if key in c.lower()}
    return df.rename(columns=col_map)


def load_workbook_data():
    if not os.path.exists(FILE_PATH):
        st.error(f"**Workbook Not Found:** Could not locate `test_data.xlsx` in `{BASE_DIR}`.")
        st.stop()
    try:
        xl = pd.ExcelFile(FILE_PATH, engine="openpyxl")
        raw_sheet = "RawData" if "RawData" in xl.sheet_names else xl.sheet_names[0]
        raw_df = normalize_columns(pd.read_excel(xl, sheet_name=raw_sheet))
        history_df = (
            normalize_columns(pd.read_excel(xl, sheet_name="History"))
            if "History" in xl.sheet_names
            else pd.DataFrame(columns=["Date", "Company Name", "Ticker Symbol", "Last Traded Price", "Percent Change"])
        )
        for df, drop_na in ((raw_df, True), (history_df, False)):
            if "Ticker Symbol" in df.columns:
                if drop_na:
                    df.dropna(subset=["Ticker Symbol"], inplace=True)
                    df.reset_index(drop=True, inplace=True)
                df["Ticker Symbol"] = df["Ticker Symbol"].astype(str).str.strip()
            for col in ("Last Traded Price", "Percent Change"):
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors="coerce")
        return raw_df, history_df
    except PermissionError:
        st.error("**Workbook Locked:** Close `test_data.xlsx` in Excel and try again.")
        st.stop()
    except Exception as e:
        st.error(f"**Workbook Unreadable:** `{e}`")
        st.stop()


def get_latest_logged_date(raw_df: pd.DataFrame, history_df: pd.DataFrame) -> str:
    dates = []
    for df in (raw_df, history_df):
        if "Date" in df.columns:
            valid = df.dropna(subset=["Last Traded Price"]) if "Last Traded Price" in df.columns else df
            parsed = pd.to_datetime(valid["Date"], errors="coerce").dropna()
            if not parsed.empty:
                dates.append(parsed.max())
    if dates:
        return max(dates).strftime("%b %d, %Y").upper()
    if "Date" in raw_df.columns and not raw_df["Date"].dropna().empty:
        return str(raw_df["Date"].dropna().iloc[0]).upper()
    return "—"


def color_percent_change(val):
    if pd.isna(val):
        return ""
    if val > 0:
        return "color: #22C55E; font-weight: 600;"
    if val < 0:
        return "color: #EF4444; font-weight: 600;"
    return "color: #94A3B8;"


def build_peso_display_df(df: pd.DataFrame, cols: list[str]):
    """Pre-format prices as Peso strings so Streamlit never adds a numeric 'Format' menu."""
    out = pd.DataFrame()
    for c in cols:
        if c not in df.columns:
            continue
        if c == "Last Traded Price":
            out[c] = [f"₱{x:,.2f}" if pd.notna(x) else "—" for x in df[c]]
        elif c == "Percent Change":
            out[c] = [f"{x:+.2f}%" if pd.notna(x) else "—" for x in df[c]]
        else:
            out[c] = df[c].fillna("—").astype(str).tolist()
    styled = out.style
    if "Percent Change" in out.columns and "Percent Change" in df.columns:
        raw_chg = df["Percent Change"].tolist()
        styled = styled.apply(lambda _: [color_percent_change(v) for v in raw_chg], subset=["Percent Change"])
    return out, styled


# --- INTERACTIVE ZOOMABLE & PANNABLE CHART (CLAMPED SCALE) ---
def render_interactive_chart(ticker_hist: pd.DataFrame, hi: float, lo: float, avg: float, first: float, ret: float):
    chg_col = ticker_hist["Percent Change"].fillna(0.0) if "Percent Change" in ticker_hist.columns else [0.0] * len(ticker_hist)
    payload = {
        "pts": [
            {"d": str(d), "a": str(a), "p": float(p), "c": float(c)}
            for d, a, p, c in zip(ticker_hist["Date"], ticker_hist["AxisDate"], ticker_hist["Last Traded Price"], chg_col)
        ],
        "hi": float(hi), "lo": float(lo), "avg": float(avg), "first": float(first), "ret": float(ret),
    }
    safe_json = json.dumps(payload).replace("</", "<\\/")

    components.html(
        f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600&display=swap');
        *{{box-sizing:border-box;margin:0;padding:0;user-select:none}}
        body{{background:transparent;color:#EDF2F7;font-family:'IBM Plex Sans',sans-serif;overflow:hidden}}
        .card{{background:#0F141D;border:1px solid #1F2733;border-radius:8px;padding:10px 12px 8px}}
        .bar{{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px;flex-wrap:wrap}}
        .leg{{display:flex;gap:11px;font:10.5px 'IBM Plex Mono',monospace;color:#8A96A8}}
        .leg span{{display:inline-flex;align-items:center;gap:4px}}
        .dot{{width:7px;height:7px;border-radius:50%;display:inline-block}}
        .ctrls{{display:flex;align-items:center;gap:5px;font:10.5px 'IBM Plex Mono',monospace}}
        .hint{{font:11px 'IBM Plex Sans',sans-serif;color:#64748B;margin-right:4px}}
        .badge{{color:#94A3B8;background:#161D29;border:1px solid #253041;border-radius:5px;padding:2px 6px;min-width:38px;text-align:center}}
        .btn{{background:#161D29;border:1px solid #283344;color:#E2E8F0;border-radius:5px;height:22px;padding:0 7px;font:11px 'IBM Plex Mono',monospace;cursor:pointer}}
        .btn:hover:not(:disabled){{background:#1E2838;border-color:#475569}} .btn:disabled{{opacity:.35;cursor:default}}
        .stage{{position:relative;width:100%;height:312px;touch-action:none;cursor:crosshair}}
        .stage.pan{{cursor:grab}} .stage.drag{{cursor:grabbing}}
        svg{{display:block;width:100%;height:100%}}
        .tt{{position:absolute;pointer-events:none;background:rgba(11,14,20,.96);border:1px solid #334155;border-radius:6px;
            padding:6px 9px;font:11px/1.5 'IBM Plex Mono',monospace;color:#F8FAFC;opacity:0;transition:opacity .08s;white-space:nowrap}}
        </style></head><body><div class="card">
        <div class="bar">
            <div class="leg">
                <span><i style="width:11px;border-top:1.5px dashed #94A3B8;display:inline-block"></i>AVG</span>
                <span><i class="dot" style="background:#22C55E"></i>HIGH</span>
                <span><i class="dot" style="background:#EF4444"></i>LOW</span>
                <span><i class="dot" style="border:1.5px solid #F8FAFC"></i>LATEST</span>
            </div>
            <div class="ctrls">
                <span class="hint">Scroll/pinch zoom · Drag pan</span>
                <button class="btn" id="out">−</button><span class="badge" id="zl">1.0×</span>
                <button class="btn" id="in">+</button><button class="btn" id="rst">Reset</button>
            </div>
        </div>
        <div class="stage" id="st"><svg id="svg"></svg><div class="tt" id="tt"></div></div>
        </div><script>
        const P={safe_json}, D=P.pts, N=D.length, TC=P.ret>=0?"#22C55E":"#EF4444";
        const st=document.getElementById("st"), svg=document.getElementById("svg"), tt=document.getElementById("tt");
        const bIn=document.getElementById("in"), bOut=document.getElementById("out"), bRst=document.getElementById("rst"), zl=document.getElementById("zl");
        const padX=N<=1?.5:.45, MINX=-padX, MAXX=(N-1)+padX, FULL=Math.max(1,MAXX-MINX);
        const MAXZ=N<=1?1:Math.min(6,Math.max(2,FULL/1.8)), MINSP=FULL/MAXZ;
        let vS=MINX, vE=MAXX, hov=null, drag=false, dX0=0, dS0=0, dE0=0;
        const fP=v=>"₱"+Number(v).toLocaleString("en-US",{{minimumFractionDigits:2,maximumFractionDigits:2}});
        const fC=v=>(v>0?"+":"")+Number(v).toFixed(2)+"%";
        const clamp=(s,e)=>{{let sp=Math.min(FULL,Math.max(MINSP,e-s));if(s<MINX){{s=MINX;e=s+sp}}if(e>MAXX){{e=MAXX;s=e-sp}}return[Math.max(MINX,s),Math.min(MAXX,e)]}};
        const sc=()=>FULL/Math.max(1e-4,vE-vS);
        const zoom=(f,a)=>{{const sp=vE-vS, ns=Math.min(FULL,Math.max(MINSP,sp/f)), ax=vS+a*sp;[vS,vE]=clamp(ax-a*ns,ax-a*ns+ns);draw()}};
        const mk=(t,at,tx)=>{{const n=document.createElementNS("http://www.w3.org/2000/svg",t);for(const k in at)n.setAttribute(k,at[k]);if(tx!==undefined)n.textContent=tx;return n}};

        function draw(){{
            const r=st.getBoundingClientRect(), W=Math.max(320,Math.floor(r.width)), H=Math.max(260,Math.floor(r.height));
            const s=sc(); zl.textContent=s.toFixed(1)+"×";
            bOut.disabled=bRst.disabled=s<=1.01; bIn.disabled=s>=MAXZ-.02;
            st.classList.toggle("pan",s>1.01&&!drag);
            const ML=66, MR=14, MT=14, MB=24, PW=W-ML-MR, GAP=14, PH=Math.round((H-MT-MB-GAP)*.69), PB=MT+PH, BT=PB+GAP, BH=H-MB-BT, BB=BT+BH;
            const x=i=>ML+((i-vS)/(vE-vS))*PW;
            const vis=D.filter((_,i)=>i>=Math.floor(vS)-1&&i<=Math.ceil(vE)+1), ref=vis.length?vis:D;
            let p0=Math.min(...ref.map(d=>d.p)), p1=Math.max(...ref.map(d=>d.p));
            if(s<=1.05){{p0=Math.min(p0,P.avg,P.first);p1=Math.max(p1,P.avg,P.first)}}
            const pd=(p1-p0)>0?(p1-p0)*.22:Math.max(1,Math.abs(p1)*.03); p0-=pd; p1+=pd;
            const yP=v=>PB-((v-p0)/(p1-p0))*PH;
            const mc=Math.max(...ref.map(d=>Math.abs(d.c)),.5)*1.25, yB=v=>BB-((v+mc)/(2*mc))*BH, y0=yB(0);

            svg.setAttribute("viewBox",`0 0 ${{W}} ${{H}}`); svg.innerHTML="";
            const defs=mk("defs",{{}}), gr=mk("linearGradient",{{id:"ag",x1:0,y1:0,x2:0,y2:1}});
            gr.append(mk("stop",{{offset:"0%","stop-color":TC,"stop-opacity":".22"}}),mk("stop",{{offset:"100%","stop-color":"#0F141D","stop-opacity":"0"}}));
            const cp=mk("clipPath",{{id:"cp"}}); cp.append(mk("rect",{{x:ML,y:MT-14,width:PW,height:PH+28}}));
            const cb=mk("clipPath",{{id:"cb"}}); cb.append(mk("rect",{{x:ML,y:BT,width:PW,height:BH}}));
            defs.append(gr,cp,cb); svg.append(defs);

            svg.append(mk("rect",{{x:ML,y:MT,width:PW,height:PH,fill:"#0B0E14",rx:4}}),mk("rect",{{x:ML,y:BT,width:PW,height:BH,fill:"#0B0E14",rx:4}}));
            for(let k=0;k<4;k++){{
                const tv=p0+(p1-p0)*(k+0.5)/4, y=yP(tv);
                svg.append(mk("line",{{x1:ML,y1:y,x2:ML+PW,y2:y,stroke:"#18202C"}}),
                    mk("text",{{x:ML-8,y:y+3.5,"text-anchor":"end",fill:"#8A96A8","font-family":"IBM Plex Mono","font-size":"10"}},
                    "₱"+tv.toLocaleString("en-US",{{maximumFractionDigits:tv>=100?0:2}})));
            }}
            [mc*.75,0,-mc*.75].forEach(tv=>{{
                const y=yB(tv);
                svg.append(mk("line",{{x1:ML,y1:y,x2:ML+PW,y2:y,stroke:tv===0?"#334155":"#18202C"}}),
                    mk("text",{{x:ML-8,y:y+3.5,"text-anchor":"end",fill:"#64748B","font-family":"IBM Plex Mono","font-size":"9.5"}},
                    tv===0?"0%":(tv>0?"+":"")+tv.toFixed(1)+"%"));
            }});
            svg.append(mk("text",{{x:ML+8,y:MT+12,fill:"#475569","font-family":"IBM Plex Mono","font-size":"9","letter-spacing":".08em"}},"CLOSE (PHP)"),
                mk("text",{{x:ML+8,y:BT+11,fill:"#475569","font-family":"IBM Plex Mono","font-size":"9","letter-spacing":".08em"}},"DAILY %"));

            const pg=mk("g",{{"clip-path":"url(#cp)"}});
            pg.append(mk("line",{{x1:ML,y1:yP(P.first),x2:ML+PW,y2:yP(P.first),stroke:"#475569","stroke-dasharray":"2 4"}}));
            const yA=yP(P.avg);
            pg.append(mk("line",{{x1:ML,y1:yA,x2:ML+PW,y2:yA,stroke:"#94A3B8","stroke-width":1.2,"stroke-dasharray":"5 4"}}),
                mk("text",{{x:ML+PW-6,y:yA-6,"text-anchor":"end",fill:"#CBD5E1","font-family":"IBM Plex Mono","font-size":"9.5"}},"AVG "+fP(P.avg)));
            if(N>=2){{
                const pts=D.map((d,i)=>[x(i),yP(d.p)]), ld=pts.map((p,i)=>(i?"L":"M")+p[0].toFixed(1)+" "+p[1].toFixed(1)).join(" ");
                pg.append(mk("path",{{d:ld+` L${{pts[N-1][0].toFixed(1)}} ${{PB}} L${{pts[0][0].toFixed(1)}} ${{PB}} Z`,fill:"url(#ag)"}}),
                    mk("path",{{d:ld,fill:"none",stroke:TC,"stroke-width":2.2,"stroke-linejoin":"round"}}));
            }}
            let hiI=0, loI=0; D.forEach((d,i)=>{{if(d.p>D[hiI].p)hiI=i;if(d.p<D[loI].p)loI=i}});
            if(PW/(vE-vS)>=12) D.forEach((d,i)=>pg.append(mk("circle",{{cx:x(i),cy:yP(d.p),r:hov===i?4.5:3,fill:TC,stroke:"#0B0E14","stroke-width":1.2}})));
            if(N>=2&&P.hi!==P.lo){{
                [[hiI,"H "+fP(P.hi),"#4ADE80",-10],[loI,"L "+fP(P.lo),"#F87171",14]].forEach(([idx,lb,col,dy])=>{{
                    const cx=x(idx), cy=yP(D[idx].p), anc=cx<ML+64?"start":cx>ML+PW-64?"end":"middle";
                    pg.append(mk("circle",{{cx,cy,r:4.6,fill:col,stroke:"#0B0E14","stroke-width":1.5}}),
                        mk("text",{{x:cx,y:cy+dy,"text-anchor":anc,fill:col,"font-family":"IBM Plex Mono","font-size":"9.5","font-weight":"600"}},lb));
                }});
            }}
            pg.append(mk("circle",{{cx:x(N-1),cy:yP(D[N-1].p),r:6,fill:"none",stroke:"#F8FAFC","stroke-width":1.7}}));
            svg.append(pg);

            const bg=mk("g",{{"clip-path":"url(#cb)"}}), bw=Math.max(3,Math.min(26,(PW/Math.max(1,vE-vS))*.44));
            D.forEach((d,i)=>{{
                const yv=yB(d.c);
                bg.append(mk("rect",{{x:x(i)-bw/2,y:Math.min(y0,yv),width:bw,height:Math.max(1.5,Math.abs(yv-y0)),rx:2,
                    fill:d.c>=0?"#22C55E":"#EF4444",opacity:hov===null||hov===i?.92:.45}}));
            }});
            svg.append(bg);

            const fI=Math.max(0,Math.ceil(vS)), lI=Math.min(N-1,Math.floor(vE)), step=Math.max(1,Math.ceil((lI-fI+1)/Math.max(2,Math.floor(PW/58))));
            for(let i=fI;i<=lI;i+=step){{
                const cx=x(i); if(cx<ML+8||cx>ML+PW-8)continue;
                svg.append(mk("text",{{x:cx,y:BB+15,"text-anchor":"middle",fill:"#8A96A8","font-family":"IBM Plex Mono","font-size":"10"}},D[i].a));
            }}
            if(hov!==null){{
                const cx=x(hov);
                if(cx>=ML&&cx<=ML+PW) svg.append(
                    mk("line",{{x1:cx,y1:MT,x2:cx,y2:BB,stroke:"#475569","stroke-dasharray":"3 3"}}),
                    mk("circle",{{cx,cy:yP(D[hov].p),r:5,fill:"#F8FAFC",stroke:TC,"stroke-width":2}}));
            }}
        }}

        st.addEventListener("wheel",e=>{{
            e.preventDefault(); const r=st.getBoundingClientRect(), pw=Math.max(1,r.width-80);
            if(!e.ctrlKey&&Math.abs(e.deltaX)>Math.abs(e.deltaY)&&sc()>1.01){{
                const dx=(e.deltaX/pw)*(vE-vS); [vS,vE]=clamp(vS+dx,vE+dx); draw(); return;
            }}
            zoom(Math.exp(-e.deltaY*(e.ctrlKey?.013:.0022)),Math.max(0,Math.min(1,(e.clientX-r.left-66)/pw)));
        }},{{passive:false}});
        st.addEventListener("mousedown",e=>{{if(sc()<=1.01)return;drag=true;dX0=e.clientX;dS0=vS;dE0=vE;st.classList.add("drag");tt.style.opacity=0}});
        window.addEventListener("mousemove",e=>{{if(!drag)return;const pw=Math.max(1,st.getBoundingClientRect().width-80),dx=-((e.clientX-dX0)/pw)*(dE0-dS0);[vS,vE]=clamp(dS0+dx,dE0+dx);draw()}});
        window.addEventListener("mouseup",()=>{{if(!drag)return;drag=false;st.classList.remove("drag");draw()}});
        st.addEventListener("mousemove",e=>{{
            if(drag||!N)return; const r=st.getBoundingClientRect(), rx=e.clientX-r.left, pw=Math.max(1,r.width-80);
            if(rx<66||rx>r.width-14){{hov=null;tt.style.opacity=0;draw();return}}
            hov=Math.max(0,Math.min(N-1,Math.round(vS+((rx-66)/pw)*(vE-vS)))); draw();
            const d=D[hov], cc=d.c>0?"#4ADE80":d.c<0?"#F87171":"#94A3B8";
            tt.innerHTML=`<div style="color:#94A3B8;font-size:10px">${{d.d}}</div><div>CLOSE: <b>${{fP(d.p)}}</b></div><div>CHANGE: <b style="color:${{cc}}">${{fC(d.c)}}</b></div>`;
            tt.style.opacity=1; tt.style.left=(rx+14+150>r.width?rx-158:rx+14)+"px";
            tt.style.top=Math.max(8,Math.min(r.height-74,e.clientY-r.top-32))+"px";
        }});
        st.addEventListener("mouseleave",()=>{{hov=null;tt.style.opacity=0;draw()}});
        st.addEventListener("dblclick",()=>{{vS=MINX;vE=MAXX;draw()}});
        bIn.onclick=()=>zoom(1.38,.5); bOut.onclick=()=>zoom(1/1.38,.5); bRst.onclick=()=>{{vS=MINX;vE=MAXX;draw()}};
        new ResizeObserver(draw).observe(st); draw();
        </script></body></html>""",
        height=366,
        scrolling=False,
    )


# --- MODAL OVERLAY ---
@st.dialog("Equity Trend Overview", width="large")
def show_history_modal(selected_row: pd.Series, history_df: pd.DataFrame):
    ticker = selected_row.get("Ticker Symbol", "N/A")
    company = selected_row.get("Company Name", ticker)
    latest_price = selected_row.get("Last Traded Price", float("nan"))
    latest_change = selected_row.get("Percent Change", float("nan"))

    st.markdown(f'<div class="modal-company">{company}<span class="modal-ticker-tag">{ticker}</span></div>', unsafe_allow_html=True)

    hist = history_df[history_df["Ticker Symbol"] == ticker].copy()
    if not hist.empty and "Date" in hist.columns:
        hist["DateDT"] = pd.to_datetime(hist["Date"], errors="coerce")
        hist = hist.dropna(subset=["DateDT", "Last Traded Price"]).sort_values("DateDT").drop_duplicates("DateDT", keep="last")
        hist["Date"] = hist["DateDT"].dt.strftime("%Y-%m-%d")
        hist["AxisDate"] = hist["DateDT"].dt.strftime("%b %d")

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Latest", f"₱{latest_price:,.2f}" if pd.notna(latest_price) else "—", f"{latest_change:+.2f}%" if pd.notna(latest_change) else None)

    if not hist.empty:
        hi, lo, avg = hist["Last Traded Price"].max(), hist["Last Traded Price"].min(), hist["Last Traded Price"].mean()
        first, last = hist["Last Traded Price"].iloc[0], hist["Last Traded Price"].iloc[-1]
        ret = ((last - first) / first * 100) if first else 0.0
        c2.metric("Period High", f"₱{hi:,.2f}")
        c3.metric("Period Low", f"₱{lo:,.2f}")
        c4.metric("Average", f"₱{avg:,.2f}")
        c5.metric("Period Return", f"{ret:+.2f}%")
    else:
        for col, lbl in zip((c2, c3, c4, c5), ("Period High", "Period Low", "Average", "Period Return")):
            col.metric(lbl, "—")

    st.markdown('<hr class="header-divider">', unsafe_allow_html=True)

    if hist.empty:
        st.info(f"No historical entries logged for **{ticker}** yet.")
    else:
        view_mode = st.segmented_control("View Mode", ["Chart", "Table"], default="Chart", label_visibility="collapsed")
        if view_mode == "Table":
            t_df, t_styled = build_peso_display_df(hist, ["Date", "Last Traded Price", "Percent Change"])
            st.dataframe(
                t_styled,
                width="stretch",
                hide_index=True,
                height=min(320, 42 + len(t_df) * 35),
                column_config={
                    "Date": st.column_config.TextColumn("Date", width="small"),
                    "Last Traded Price": st.column_config.TextColumn("Close Price", width="medium"),
                    "Percent Change": st.column_config.TextColumn("Change (%)", width="small"),
                },
            )
        else:
            render_interactive_chart(hist, hi, lo, avg, first, ret)

    st.write("")
    if st.button("Close", width="stretch"):
        st.session_state.last_selected_cell = None
        st.session_state.table_key += 1
        st.rerun()


# --- MAIN POP-UP VIEW ---
raw_df, history_df = load_workbook_data()
session_date_label = get_latest_logged_date(raw_df, history_df)

title_col, sort_col = st.columns([2.6, 1], vertical_alignment="bottom")
with title_col:
    st.markdown('<div class="popup-eyebrow">Philippine Stock Exchange • Watchlist</div>', unsafe_allow_html=True)
    st.markdown('<div class="popup-title">PSE Market Updates</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="popup-subtitle">LATEST LOGGED CLOSE: {session_date_label}</div>', unsafe_allow_html=True)
with sort_col:
    with st.popover(SORT_OPTIONS.get(st.session_state.sort_option, "Sort"), icon=":material/swap_vert:", width="stretch"):
        st.markdown('<div class="sort-menu-header">Order Watchlist By</div>', unsafe_allow_html=True)
        st.radio("Sort Order", list(SORT_OPTIONS.keys()), key="sort_option", label_visibility="collapsed")

st.markdown('<hr class="header-divider">', unsafe_allow_html=True)

# Market Breadth Strip
if "Percent Change" in raw_df.columns:
    chgs = raw_df["Percent Change"].dropna()
    up, flat, down = int((chgs > 0).sum()), int((chgs == 0).sum()), int((chgs < 0).sum())
    tot = up + flat + down
    if tot > 0:
        segs = "".join(
            f'<div class="breadth-seg-{cls}" style="width:{cnt / tot * 100:.2f}%;"></div>'
            for cls, cnt in (("up", up), ("flat", flat), ("down", down)) if cnt
        )
        st.markdown(
            f'<div class="breadth-wrap"><div class="breadth-header"><span class="breadth-label">Market Breadth</span>'
            f'<span class="breadth-counts"><span class="breadth-up">{up} UP</span><span class="breadth-flat">{flat} FLAT</span>'
            f'<span class="breadth-down">{down} DOWN</span></span></div><div class="breadth-track">{segs}</div></div>',
            unsafe_allow_html=True,
        )

sort_option = st.session_state.sort_option
if sort_option != st.session_state.prev_sort_option:
    st.session_state.prev_sort_option = sort_option
    st.session_state.last_selected_cell = None
    st.session_state.table_key += 1

SORT_MAP = {
    "Change % (High → Low)": ("Percent Change", False),
    "Change % (Low → High)": ("Percent Change", True),
    "Price (High → Low)": ("Last Traded Price", False),
    "Company (A → Z)": ("Company Name", True),
}
sorted_df = raw_df.copy()
if sort_option in SORT_MAP and SORT_MAP[sort_option][0] in sorted_df.columns:
    col, asc = SORT_MAP[sort_option]
    sorted_df = sorted_df.sort_values(col, ascending=asc, na_position="last")
sorted_df = sorted_df.reset_index(drop=True)

display_df, styled_df = build_peso_display_df(
    sorted_df, ["Company Name", "Ticker Symbol", "Last Traded Price", "Percent Change"]
)

event = st.dataframe(
    styled_df,
    key=f"watchlist_table_{st.session_state.table_key}",
    width="stretch",
    hide_index=True,
    height=min(520, 42 + len(display_df) * 35),
    on_select="rerun",
    selection_mode=["single-cell", "single-column"],
    column_config={
        "Company Name": st.column_config.TextColumn("Company Name", width="large"),
        "Ticker Symbol": st.column_config.TextColumn("Ticker", width="small"),
        "Last Traded Price": st.column_config.TextColumn("Close Price", width="medium"),
        "Percent Change": st.column_config.TextColumn("Change (%)", width="small"),
    },
)

if event.selection.columns:
    st.session_state.last_selected_cell = None
    st.session_state.table_key += 1
    st.rerun()

if event.selection.cells:
    cell = tuple(event.selection.cells[0])
    if cell != st.session_state.last_selected_cell:
        st.session_state.last_selected_cell = cell
        show_history_modal(sorted_df.iloc[cell[0]], history_df)
else:
    st.session_state.last_selected_cell = None

st.write("")
hint_col, btn_col = st.columns([3.2, 1])
with hint_col:
    st.markdown('<div class="footer-hint">Select any row to inspect historical price performance and range markers.</div>', unsafe_allow_html=True)
with btn_col:
    if st.button("Got it", type="primary", width="stretch"):
        os._exit(0)