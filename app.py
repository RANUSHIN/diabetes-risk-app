import streamlit as st
import plotly.graph_objects as go
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

st.set_page_config(page_title="Diabetes Risk Prediction System", layout="wide")

# -----------------------------
# CSS: clean UI + readable titles (fix white text issue)
# -----------------------------
CSS = """
<style>
.stApp { background: #eef3f2; }
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header {visibility: hidden;}

/* top banner */
.hero{
  background: linear-gradient(90deg,#11b7a3 0%,#28c58d 100%);
  border-radius: 14px;
  padding: 18px 22px;
  color: #fff;
  box-shadow: 0 6px 18px rgba(0,0,0,.12);
  margin-bottom: 18px;
  position: relative;
  overflow: hidden;
}
.hero:before,.hero:after{
  content:"";
  position:absolute;
  border-radius:50%;
  background: rgba(255,255,255,.14);
}
.hero:before{ width:140px;height:140px; right:40px; top:-40px;}
.hero:after{ width:220px;height:220px; right:-70px; top:-90px;}
.hero h1{
  font-size: 34px;
  margin: 0;
  line-height: 1.2;
  text-align: center;
  font-weight: 800;
  letter-spacing: .2px;
}
.hero p{
  margin: 6px 0 0 0;
  text-align: center;
  opacity: .95;
  font-size: 16px;
}

/* cards */
.card{
  background:#f7fbfb;
  border-radius:14px;
  padding: 14px 14px 10px 14px;
  box-shadow: 0 6px 18px rgba(0,0,0,.10);
  border: 1px solid rgba(0,0,0,.04);
}
.card-head{
  display:flex;
  justify-content: space-between;
  align-items:center;
  padding: 4px 4px 10px 4px;
  color:#6b7280;
  font-weight: 700;
  font-size: 14px;
}
.kebab{
  color:#9ca3af;
  font-weight: 900;
  letter-spacing: 2px;
}

/* form label style */
.form-label{
  color:#6b7280;
  font-size: 13px;
  font-weight: 600;
  text-align: right;
  padding-right: 6px;
}

/* soften inputs */
div[data-baseweb="input"] input,
div[data-baseweb="select"] > div {
  border-radius: 8px !important;
}

/* buttons */
.stButton button, .stDownloadButton button{
  width: auto !important;
  border-radius: 10px;
  padding: 10px 18px;
  font-weight: 800;
  background: #0aa37f !important;
  border: 0 !important;
  color: white !important;
}
.stButton button:hover, .stDownloadButton button:hover{
  background: #079172 !important;
}

/* results typography */
.risk-title{ font-size: 28px; font-weight: 800; margin-top: 6px; }
.risk-score-label{ color:#6b7280; font-weight: 700; margin-top: 6px;}
.risk-score-num{ color:#f97316; font-size: 30px; font-weight: 900; line-height: 1.1; }

/* IMPORTANT: force readable text (fix white text issue) */
.title-strong{
  color:#111827 !important;   /* near-black */
  font-weight: 900 !important;
}
.section-strong{
  color:#111827 !important;
  font-weight: 900 !important;
}
.muted-strong{
  color:#374151 !important;
  font-weight: 800 !important;
}

/* recommendation box */
.softbox{
  background: #eef2f2;
  border-radius: 12px;
  padding: 14px 14px;
  border: 1px solid rgba(0,0,0,.04);
  margin-top: 10px;
}
.item{
  display:flex;
  gap:10px;
  align-items:flex-start;
  margin: 6px 0;
  color:#4b5563;
  font-size: 13px;
}
.dot-green{ width:8px;height:8px;border-radius:50%; background:#22c55e; margin-top:6px;}
.dot-orange{ width:8px;height:8px;border-radius:50%; background:#f97316; margin-top:6px;}

/* center the action buttons like the mock */
.btn-row{
  display:flex;
  justify-content:center;
  margin-top: 12px;
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# -----------------------------
# Risk thresholds (align with report: prob <0.2 / 0.2-0.5 / >0.5)
# Use score 0-100 for gauge, so 20/50 correspond to 0.20/0.50
# -----------------------------
LOW_SCORE = 20
HIGH_SCORE = 50

def risk_level_from_score(score: int) -> str:
    if score < LOW_SCORE:
        return "Low Risk"
    elif score <= HIGH_SCORE:
        return "Medium Risk"
    return "High Risk"

def compute_risk_score(age, bmi, hba1c, glucose, smoking, hypertension, heart_disease) -> int:
    # Placeholder scoring (replace with model probability later)
    score = 10
    if glucose >= 126: score += 25
    if hba1c >= 6.5: score += 25
    if age >= 60: score += 15
    if bmi >= 28: score += 15
    if smoking in ["Former Smoker", "Current Smoker", "Ever Smoker"]: score += 5
    if hypertension == "Yes": score += 3
    if heart_disease == "Yes": score += 4
    return max(0, min(100, score))

def make_gauge(score: int):
    fig = go.Figure(go.Indicator(
        mode="gauge",
        value=score,
        gauge={
            "axis": {"range": [0, 100]},
            "bar": {"color": "rgba(0,0,0,0)"},
            "steps": [
                {"range": [0, LOW_SCORE], "color": "#19a974"},
                {"range": [LOW_SCORE, HIGH_SCORE], "color": "#f4a261"},
                {"range": [HIGH_SCORE, 100], "color": "#e63946"},
            ],
            "threshold": {"line": {"color": "#f59e0b", "width": 5}, "thickness": 0.85, "value": score},
        },
        domain={"x": [0, 1], "y": [0, 1]},
    ))
    fig.update_layout(
        margin=dict(l=5, r=5, t=10, b=0),
        height=220,
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig

def build_pdf_report(input_dict: dict, score: int, level: str, recs: list[str], factors: list[str]) -> bytes:
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, height - 60, "Diabetes Risk Prediction Report")

    c.setFont("Helvetica", 11)
    y = height - 95
    c.drawString(50, y, f"Risk Level: {level}")
    y -= 18
    c.drawString(50, y, f"Risk Score (0-100): {score}")
    y -= 26

    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "Input Data")
    y -= 18
    c.setFont("Helvetica", 11)
    for k, v in input_dict.items():
        c.drawString(60, y, f"- {k}: {v}")
        y -= 16

    y -= 10
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "Recommendations")
    y -= 18
    c.setFont("Helvetica", 11)
    for r in recs:
        c.drawString(60, y, f"- {r}")
        y -= 16

    y -= 10
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "Top Risk Factors")
    y -= 18
    c.setFont("Helvetica", 11)
    for f in factors:
        c.drawString(60, y, f"- {f}")
        y -= 16

    c.showPage()
    c.save()
    return buf.getvalue()

def get_recs_and_factors(age, bmi, hba1c, glucose, smoking, hypertension, heart_disease):
    factors = []
    if hba1c >= 6.5: factors.append("Elevated HbA1c Level")
    if glucose >= 126: factors.append("High Blood Glucose")
    if bmi >= 28: factors.append("High BMI (Obesity)")
    if age >= 60: factors.append("Older Age")
    if smoking in ["Former Smoker", "Current Smoker", "Ever Smoker"]: factors.append(smoking)
    if hypertension == "Yes": factors.append("Hypertension")
    if heart_disease == "Yes": factors.append("Heart Disease")

    score = compute_risk_score(age, bmi, hba1c, glucose, smoking, hypertension, heart_disease)
    level = risk_level_from_score(score)

    if level == "High Risk":
        recs = [
            "Monitor blood sugar levels regularly.",
            "Adopt a healthy diet and exercise routine.",
            "Schedule follow-up medical checkups."
        ]
    elif level == "Medium Risk":
        recs = [
            "Improve diet and increase physical activity.",
            "Consider periodic glucose / HbA1c re-check.",
            "Follow more closely if comorbidities exist."
        ]
    else:
        recs = [
            "Maintain a healthy lifestyle.",
            "Routine checkups are sufficient."
        ]

    return score, level, recs, factors[:4]

# -----------------------------
# Banner
# -----------------------------
st.markdown("""
<div class="hero">
  <h1>Diabetes Risk Prediction System</h1>
  <p>Predict your risk based on clinical data.</p>
</div>
""", unsafe_allow_html=True)

if "result" not in st.session_state:
    st.session_state.result = None

left, right = st.columns([1.12, 1.0], gap="large")

# -----------------------------
# Left: Inputs
# -----------------------------
with left:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-head"><div>Input Data</div><div class="kebab">···</div></div>', unsafe_allow_html=True)

    with st.form("input_form"):
        def row(label, widget_fn):
            a, b = st.columns([0.9, 2.2])
            with a:
                st.markdown(f'<div class="form-label">{label}</div>', unsafe_allow_html=True)
            with b:
                return widget_fn()

        age = row("Age:", lambda: st.number_input("", min_value=0, max_value=120, value=38, step=1, label_visibility="collapsed"))
        gender = row("Gender:", lambda: st.selectbox("", ["Female", "Male", "Other"], index=0, label_visibility="collapsed"))
        bmi = row("BMI:", lambda: st.number_input("", min_value=10.0, max_value=60.0, value=27.3, step=0.1, label_visibility="collapsed"))
        hba1c = row("HbA1c level (%):", lambda: st.number_input("", min_value=3.0, max_value=15.0, value=5.6, step=0.1, label_visibility="collapsed"))
        glucose = row("Blood Glucose (mg/dL):", lambda: st.number_input("", min_value=40.0, max_value=600.0, value=136.0, step=1.0, label_visibility="collapsed"))
        smoking = row("Smoking History:", lambda: st.selectbox("", ["Never Smoked","Former Smoker","Current Smoker","Ever Smoker","No Info"], index=1, label_visibility="collapsed"))
        hypertension = row("Hypertension:", lambda: st.selectbox("", ["No","Yes"], index=1, label_visibility="collapsed"))
        heart_disease = row("Heart Disease:", lambda: st.selectbox("", ["No","Yes"], index=0, label_visibility="collapsed"))

        # center button
        c1, c2, c3 = st.columns([1, 1.6, 1])
        with c2:
            submitted = st.form_submit_button("Predict Risk")

    if submitted:
        score, level, recs, factors = get_recs_and_factors(age, bmi, hba1c, glucose, smoking, hypertension, heart_disease)
        st.session_state.result = {
            "score": score,
            "level": level,
            "recs": recs,
            "factors": factors,
            "input": {
                "Age": age,
                "Gender": gender,
                "BMI": bmi,
                "HbA1c (%)": hba1c,
                "Blood Glucose (mg/dL)": glucose,
                "Smoking History": smoking,
                "Hypertension": hypertension,
                "Heart Disease": heart_disease,
            }
        }

    st.markdown("</div>", unsafe_allow_html=True)

# -----------------------------
# Right: Results
# -----------------------------
with right:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.markdown('<div class="card-head"><div>Results</div><div class="kebab">···</div></div>', unsafe_allow_html=True)

    if st.session_state.result is None:
        st.info("Enter input data and click Predict Risk.")
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        res = st.session_state.result
        score = res["score"]
        level = res["level"]
        recs = res["recs"]
        factors = res["factors"]

        gcol, tcol = st.columns([1.05, 1.0], gap="medium")
        with gcol:
            st.plotly_chart(make_gauge(score), use_container_width=True)
        with tcol:
            st.markdown(f'<div class="risk-title title-strong">{level}</div>', unsafe_allow_html=True)
            st.markdown('<div class="risk-score-label muted-strong">Risk Score:</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="risk-score-num">{score}</div>', unsafe_allow_html=True)

        st.markdown('<div class="softbox">', unsafe_allow_html=True)
        st.markdown('<div class="section-strong" style="font-size:16px; margin-bottom:10px;">Recommendation</div>', unsafe_allow_html=True)
        for r in recs:
            st.markdown(f'<div class="item"><div class="dot-green"></div><div>{r}</div></div>', unsafe_allow_html=True)

        st.markdown('<div class="section-strong" style="font-size:14px; margin-top:12px; margin-bottom:8px;">Top Risk Factors</div>', unsafe_allow_html=True)
        for f in factors:
            st.markdown(f'<div class="item"><div class="dot-orange"></div><div>{f}</div></div>', unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

        pdf_bytes = build_pdf_report(res["input"], score, level, recs, factors)

        # center download button
        d1, d2, d3 = st.columns([1, 1.6, 1])
        with d2:
            st.download_button(
                "Download Report",
                data=pdf_bytes,
                file_name="diabetes_risk_report.pdf",
                mime="application/pdf",
            )

        st.markdown("</div>", unsafe_allow_html=True)

