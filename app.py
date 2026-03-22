"""
Fluorescence Spectroscopy & OMP Analysis Portal — Streamlit application.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# --- SAYFA AYARLARI ---
st.set_page_config(
    page_title="OMP Analysis Portal",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- GÖRSEL TASARIM (DARK MODE & YÜKSEK KONTRAST) ---
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', 'Segoe UI', sans-serif; }
    .stApp { background-color: #0e1117; color: #fafafa; }
    [data-testid="stSidebar"] { background-color: #1a1c24 !important; }
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p { color: #ffffff !important; font-weight: 500; }
    h1, h2, h3 { color: #4dabff !important; font-family: 'Inter', sans-serif; }
    .stTabs [data-baseweb="tab"] { color: #afb1b6; }
    .stTabs [aria-selected="true"] { color: #4dabff !important; border-bottom-color: #4dabff !important; }
    div[data-testid="stMetric"] { background-color: #262730 !important; border: 1px solid #3d4050; }
    div[data-testid="stMetric"] label { color: #afb1b6 !important; }
    div[data-testid="stMetric"] [data-testid="stMetricValue"] { color: #fafafa !important; }
    </style>
""",
    unsafe_allow_html=True,
)

# --- REFERANS VERİLERİ (Paradina-Fernández et al., 2023) ---
POLLUTANT_REF = {
    "Ciprofloxacin (CIP)": {"ex": 269, "em": 410, "mw": 331.34},
    "Naproxen (NAP)": {"ex": 329, "em": 350, "mw": 230.26},
    "Zolpidem (ZOL)": {"ex": 308, "em": 382, "mw": 307.40},
    "CUSTOM (User Defined)": {"ex": 0, "em": 0, "mw": 1.0},
}

# --- SIDEBAR: DİNAMİK VERİ GİRİŞİ ---
st.sidebar.title("🔬 Input Panel")

st.sidebar.subheader("Field & Organic Parameters")
input_ph = st.sidebar.number_input("pH Level", value=7.50, step=0.01, format="%.2f")
input_turb = st.sidebar.number_input(
    "Turbidity (NTU)", value=0.5, step=0.1, min_value=0.0, help="Nephelometric turbidity"
)
input_doc = st.sidebar.number_input(
    "DOC (mg/L)", value=5.0, step=0.1, help="Dissolved Organic Carbon"
)
input_temp = st.sidebar.number_input("Temperature (°C)", value=22.0, step=0.1)

st.sidebar.markdown("---")

st.sidebar.subheader("Lab Analysis Settings")
target_omp = st.sidebar.selectbox("Select Target Compound", list(POLLUTANT_REF.keys()))

if target_omp == "CUSTOM (User Defined)":
    c_name = st.sidebar.text_input("New Analyte Name", "Compound X")
    c_mw = st.sidebar.number_input(
        "Molar Mass (g/mol)", value=100.0, step=0.01, min_value=1e-6
    )
    c_ex = st.sidebar.number_input("Peak Ex (nm)", value=300, step=1)
    c_em = st.sidebar.number_input("Peak Em (nm)", value=400, step=1)
    current_mw = c_mw
    display_name = c_name.strip() or "Custom analyte"
    display_peaks = f"λ_ex: {c_ex} / λ_em: {c_em}"
else:
    current_mw = POLLUTANT_REF[target_omp]["mw"]
    display_name = target_omp
    display_peaks = (
        f"λ_ex: {POLLUTANT_REF[target_omp]['ex']} / λ_em: {POLLUTANT_REF[target_omp]['em']}"
    )

input_fluor = st.sidebar.number_input(
    f"{display_name} Intensity (A.U.)", value=100.0, step=0.1
)

st.sidebar.markdown("---")
with st.sidebar.expander("📖 Methodology Info"):
    st.markdown(f"**Current:** {display_name}")
    st.caption(f"Peaks: {display_peaks}")
    st.caption(f"Molar Mass: {current_mw} g/mol")
    for comp, info in POLLUTANT_REF.items():
        if comp == "CUSTOM (User Defined)":
            continue
        st.caption(f"{comp}: λ_ex {info['ex']} nm, λ_em {info['em']} nm (Paradina-Fernández et al., 2023)")
    st.markdown(
        "<small>Murphy Laboratory Standard Procedures — custom peaks/MW user-defined when applicable.</small>",
        unsafe_allow_html=True,
    )

# --- RAPORLAMA VE KAYIT ÖZELLİĞİ ---
# Tek µg/L kaynağı (key=mass_ugl): hem Unit Converter hem CSV aynı değeri kullanır; sidebar üstte olduğu için CSV güncel kalır.
st.sidebar.markdown("---")
st.sidebar.subheader("💾 Data Archiving")

mass_ugl = st.sidebar.number_input(
    "Mass concentration (µg/L) — shared with Unit Converter",
    min_value=0.0,
    value=10.0,
    step=0.1,
    key="mass_ugl",
    help="Single field: drives nmol/L in Unit Converter and in the CSV export.",
)
molar_val = (mass_ugl * 1000.0) / current_mw

# Mevcut girişleri bir tabloda topla
current_report = pd.DataFrame(
    {
        "Timestamp": [pd.Timestamp.now().strftime("%d-%m-%Y %H:%M")],
        "Analyte": [display_name],
        "pH": [input_ph],
        "Turbidity (NTU)": [input_turb],
        "DOC (mg/L)": [input_doc],
        "Temperature (C)": [input_temp],
        "Fluor. Intensity": [input_fluor],
        "Mass (ug/L)": [mass_ugl],
        "Molar Conc (nmol/L)": [f"{molar_val:.4f}"],
    }
)

# CSV Dosyasına dönüştür
csv_report = current_report.to_csv(index=False).encode("utf-8")

# Dosya adında güvenli karakterler
_safe = "".join(c if c.isalnum() or c in "._- " else "_" for c in display_name).strip().replace(" ", "_")[
    :80
]

# İndirme Butonu
st.sidebar.download_button(
    label="📥 Download Results as CSV",
    data=csv_report,
    file_name=f"OMP_Analysis_{_safe}.csv",
    mime="text/csv",
    help="Click to save current inputs and results to your computer.",
)

# --- ANA PANEL ---
st.title("Fluorescence Spectroscopy & OMP Analysis Portal")

tabs = st.tabs(
    ["💧 Water Monitoring", "🔄 Unit Converter", "📉 LOD / LOQ", "📊 Prediction Analysis"]
)

# --- TAB 1: WATER MONITORING (GÜNCELLENMİŞ DÖRTLÜ YAPI) ---
with tabs[0]:
    st.subheader(f"Analytical Conditions: {display_name}")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("pH Level", f"{input_ph:.2f}")
    c2.metric("Turbidity", f"{input_turb:.2f} NTU")
    c3.metric("DOC", f"{input_doc:.1f} mg/L")
    c4.metric("Temperature", f"{input_temp:.1f} °C")

    st.caption(f"**{display_name} fluorescence intensity:** {input_fluor:.1f} A.U.")

    st.markdown("---")

    # Bulanıklık kontrolü (spektroskopi için ideal: < 1.0 NTU)
    if input_turb > 1.0:
        st.warning(
            f"⚠️ **Pre-treatment Required:** Turbidity is high ({input_turb:.2f} NTU). "
            "Samples should be filtered (0.45 µm) to avoid light scattering."
        )
    else:
        st.success(
            "✅ **Optical Clarity:** Turbidity is within acceptable limits for direct fluorescence measurement."
        )

    # 1. pH Kontrolü (Genel Standart: 7.0 - 8.0)
    if 7.0 <= input_ph <= 8.0:
        st.success(
            "✅ **pH Status:** Level is within the standard analytical window (neutral to slightly alkaline)."
        )
    else:
        st.warning(
            f"⚠️ **pH Note:** Current level ({input_ph:.2f}) is outside the typical reference range for this method."
        )

    # 2. Sıcaklık Kontrolü (Genel Laboratuvar Standartı: 15-25 °C)
    if 15.0 <= input_temp <= 25.0:
        st.success(
            "✅ **Temperature Status:** Ambient laboratory conditions are stable."
        )
    else:
        st.info(
            "ℹ️ **Temperature Note:** Thermal variance detected. Ensure consistency across sequential measurements."
        )

    # 3. DOC Kontrolü (Girişim Riski Analizi)
    if input_doc > 10.0:
        st.warning(
            "⚠️ **DOC Note:** High organic carbon levels may increase spectral background noise."
        )
    else:
        st.success(
            "✅ **DOC Status:** Organic background levels are within manageable thresholds."
        )

# --- TAB 2: UNIT CONVERTER ---
with tabs[1]:
    st.subheader(f"Molar Conversion for {display_name}")
    st.caption(display_peaks)
    mass_val = float(st.session_state.mass_ugl)
    st.info(
        f"**Mass (µg/L):** {mass_val:.4f} — edit this value in the sidebar under **Data Archiving** "
        "(one shared field for conversion and CSV export)."
    )

    molar_val = (mass_val * 1000.0) / current_mw

    st.markdown(f"### Result: **{molar_val:.4f} nmol L⁻¹**")
    st.latex(
        r"\mathrm{nmol\,L^{-1}} = \frac{\mu\mathrm{g\,L^{-1}} \times 1000}{M_W\,(\mathrm{g\,mol^{-1}})}"
    )
    st.info(f"Using molecular weight: **{current_mw:.6g}** g mol⁻¹")

# --- TAB 3: LOD / LOQ ---
with tabs[2]:
    st.subheader("Method Sensitivity (ICH Q2-R1)")
    st.info("Limit of detection and quantification from residual standard deviation (σ) and calibration slope (S).")

    col_a, col_b = st.columns(2)
    sigma = col_a.number_input(
        "Std Dev of Residuals (σ)", value=0.05, format="%.4f", min_value=0.0
    )
    slope = col_b.number_input("Calibration Slope (S)", value=1.0, format="%.4f")

    if slope != 0:
        s_abs = abs(slope)
        lod = (3.3 * sigma) / s_abs
        loq = (10.0 * sigma) / s_abs
        col_res1, col_res2 = st.columns(2)
        col_res1.metric("LOD (Detection Limit)", f"{lod:.6g} (conc. unit)")
        col_res2.metric("LOQ (Quant. Limit)", f"{loq:.6g} (conc. unit)")
        st.caption("LOD = 3.3 σ / |S| · LOQ = 10 σ / |S| (units follow your calibration concentration axis).")
    else:
        st.error("Calibration slope (S) must be non-zero.")

# --- TAB 4: PREDICTION ANALYSIS ---
with tabs[3]:
    st.subheader(f"Accuracy Validation: {display_name}")
    st.write(
        "Parity plot with 1:1 reference (dashed) and ±20% relative error bounds (dotted), consistent with common external-validation reporting."
    )

    df_demo = pd.DataFrame(
        {"Actual": [10, 20, 30, 40, 50], "Predicted": [11, 18, 35, 42, 49]}
    )

    a = df_demo["Actual"].astype(float).values
    p = df_demo["Predicted"].astype(float).values
    hi = max(np.max(a), np.max(p))
    limit = float(max(hi * 1.1, 1.0))
    xs = np.linspace(0.0, limit, 100)

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=[0, limit],
            y=[0, limit],
            mode="lines",
            name="1:1 line",
            line=dict(color="rgba(255,255,255,0.85)", dash="dash"),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=1.2 * xs,
            mode="lines",
            name="+20% error",
            line=dict(color="rgba(77,171,255,0.45)", dash="dot"),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=0.8 * xs,
            mode="lines",
            name="−20% error",
            line=dict(color="rgba(77,171,255,0.45)", dash="dot"),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=a,
            y=p,
            mode="markers",
            name="Validation samples",
            marker=dict(size=12, color="#4dabff", line=dict(width=1, color="#0e1117")),
        )
    )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0e1117",
        plot_bgcolor="#1a1c24",
        xaxis_title="Actual conc. (µg/L)",
        yaxis_title="Predicted conc. (µg/L)",
        height=500,
        xaxis=dict(constrain="domain", gridcolor="rgba(255,255,255,0.08)"),
        yaxis=dict(
            scaleanchor="x",
            scaleratio=1,
            gridcolor="rgba(255,255,255,0.08)",
        ),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=48, r=24, t=48, b=48),
    )
    st.plotly_chart(fig, use_container_width=True)
