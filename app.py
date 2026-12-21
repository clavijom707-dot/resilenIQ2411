import streamlit as st
import requests
import datetime
import math
from zoneinfo import ZoneInfo

st.set_page_config(page_title="resilenIQ2411 | Inteligencia Acuícola", page_icon="🦐", layout="wide", initial_sidebar_state="expanded")
ZONA_EC = ZoneInfo("America/Guayaquil")

def ahora_ec():
    return datetime.datetime.now(ZONA_EC)

st.markdown("""<style>
#MainMenu, footer, [data-testid="stAppDeployButton"], [data-testid="stDecoration"], .stAppDeployButton, .viewerBadge_container__1QSob, [data-testid="manage-app-button"] { display: none !important; }
header[data-testid="stHeader"] { background: transparent !important; display: flex !important; visibility: visible !important; }
[data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapseButton"], [data-testid="collapsedControl"], [data-testid="stSidebarCollapsedControl"] { display: flex !important; visibility: visible !important; opacity: 1 !important; color: #00e5ff !important; background-color: #0f1926 !important; border: 1px solid #00e5ff !important; border-radius: 8px !important; }
html, body, [data-testid="stAppViewContainer"], .stApp { background-color: #0b131e !important; color: #ffffff !important; }
.block-container { padding-top: 1.5rem !important; }
h1, h2, h3, p, span, label { color: #ffffff !important; }
.big-title { font-size: 3.1rem; font-weight: 900; color: #00e5ff !important; text-align: center; margin-bottom: 0; }
.sub-title { font-size: 1.1rem; color: #94a3b8 !important; text-align: center; margin-bottom: 20px; }
.stTextInput input, .stNumberInput input, .stSelectbox div[data-baseweb="select"] { background-color: #162232 !important; color: #ffffff !important; border: 1px solid #00e5ff !important; border-radius: 8px !important; }
.stButton > button { background-color: #00e5ff !important; color: #0b131e !important; font-weight: 900 !important; border-radius: 8px !important; border: none !important; }
[data-testid="stSidebar"] { background-color: #0f1926 !important; }
.sello-tiempo { background-color: #00e5ff; color: #0b131e; font-weight: bold; padding: 6px 14px; border-radius: 8px; font-size: 0.9rem; display: inline-block; margin-bottom: 12px; }
</style>""", unsafe_allow_html=True)

ZONAS_CAMARONERAS_EC = {
    "Durán / Taura (Guayas)": (-2.28, -79.75),
    "Naranjal / Balao (Guayas)": (-2.67, -79.62),
    "Puná / Golfo de Guayaquil": (-2.83, -80.02),
    "Machala / Santa Rosa (El Oro)": (-3.35, -79.96),
    "Bahía / San Vicente (Manabí)": (-0.60, -80.42),
    "Pedernales / Cojimíes (Manabí)": (0.07, -80.05),
    "San Lorenzo / Muisne (Esmeraldas)": (1.28, -78.83)
}

PRECIOS_EMPACADORA_EC = {
    "10g (Cola 71/90)": 1.65,
    "12g (Cola 61/70)": 1.85,
    "15g (Cola 51/60)": 2.15,
    "18g (Cola 41/50)": 2.45,
    "22g (Cola 36/40)": 2.75,
    "26g (Cola 31/35)": 3.05
}

@st.cache_data(ttl=1800)
def obtener_clima_satelital(lat, lon):
    try:
        host = "api.open-" + "meteo.com"
        url = f"https://{host}/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,cloud_cover,precipitation&hourly=cloud_cover,precipitation_probability&forecast_days=1&timezone=America%2FGuayaquil"
        res = requests.get(url, timeout=8).json()
        cur = res.get("current", {})
        hourly = res.get("hourly", {})
        nubes = hourly.get("cloud_cover", [50]*24)[12:18]
        lluvia = hourly.get("precipitation_probability", [0]*24)[18:24]
        nubosidad_tarde = sum(nubes) / max(len(nubes), 1)
        prob_lluvia_noche = max(lluvia) if lluvia else 0
        return {"temp_aire": cur.get("temperature_2m", 28.5), "nubosidad_tarde": round(nubosidad_tarde, 1), "prob_lluvia": prob_lluvia_noche, "ok": True}
    except Exception:
        return {"temp_aire": 28.5, "nubosidad_tarde": 45.0, "prob_lluvia": 20, "ok": False}

def fase_lunar_aguaje():
    fecha_ref = datetime.date(2025, 11, 20)
    dias = (ahora_ec().date() - fecha_ref).days % 29.53
    if dias < 3 or (13.5 <= dias <= 16.5) or dias > 27.5:
        return "🌕 AGUAJE ACTIVO (Muda masiva / Mayor sensibilidad)", True
    return "🌗 Quiebra / Marea Normal (Alimentación estable)", False

def motor_caja_negra_camaron(datos, clima, es_aguaje):
    has = datos["hectareas"]
    densidad = datos["densidad"]
    peso_g = datos["peso_g"]
    superv = datos["supervivencia"] / 100.0
    ox_tarde = datos["oxigeno_tarde"]
    temp_agua = datos["temp_agua"]
    bandejas_pct = datos["bandejas_pct"]
    aireadores_ha = datos["aireadores_ha"]

    camarones_vivos = has * 10000 * densidad * superv
    biomasa_kg = (camarones_vivos * peso_g) / 1000.0
    biomasa_lbs = biomasa_kg * 2.20462

    if peso_g < 4: pct_alim = 0.055
    elif peso_g < 8: pct_alim = 0.038
    elif peso_g < 12: pct_alim = 0.028
    elif peso_g < 16: pct_alim = 0.022
    else: pct_alim = 0.017

    racion_base_kg = biomasa_kg * pct_alim
    sacos_base = racion_base_kg / 25.0

    factor_carga = (biomasa_lbs / max(has, 0.5)) / 3500.0
    factor_temp = max(0.8, (temp_agua - 24.0) / 5.0)
    factor_nubes = 1.0 + (clima["nubosidad_tarde"] / 200.0)
    rescate_aireacion = aireadores_ha * 0.38
    caida_nocturna = (2.1 * factor_carga * factor_temp * factor_nubes) - rescate_aireacion
    ox_madrugada_est = round(max(0.5, ox_tarde - max(0.6, caida_nocturna)), 2)

    riesgo_mort = 8.0
    if ox_madrugada_est < 2.2: riesgo_mort += 42.0
    elif ox_madrugada_est < 3.0: riesgo_mort += 22.0
    if bandejas_pct < 65: riesgo_mort += 28.0
    elif bandejas_pct < 80: riesgo_mort += 12.0
    if temp_agua > 31.0 or temp_agua < 24.5: riesgo_mort += 14.0
    if clima["prob_lluvia"] >= 60: riesgo_mort += 10.0
    if es_aguaje: riesgo_mort += 8.0
    riesgo_mort = round(min(95.0, riesgo_mort), 1)

    factor_ajuste = 1.0
    if bandejas_pct < 70: factor_ajuste -= 0.30
    elif bandejas_pct < 85: factor_ajuste -= 0.15
    if ox_madrugada_est < 2.8: factor_ajuste -= 0.25
    if es_aguaje: factor_ajuste -= 0.15
    if clima["prob_lluvia"] >= 65: factor_ajuste -= 0.15
    factor_ajuste = max(0.0, factor_ajuste)

    sacos_sugeridos = round(sacos_base * factor_ajuste, 1)
    sacos_ahorrados = round(max(0.0, sacos_base - sacos_sugeridos), 1)

    if ox_madrugada_est < 2.3 or riesgo_mort >= 55:
        semaforo = "ROJO"
        orden = "🚨 ALERTA CRÍTICA: Encender el 100% de aireadores desde las 9:00 p.m. Suspender ración nocturna y verificar recambio de agua al amanecer."
    elif ox_madrugada_est < 3.1 or riesgo_mort >= 30:
        semaforo = "AMARILLO"
        orden = f"⚠️ PRECAUCIÓN PREVENTIVA: Encender aireación de apoyo desde las 11:00 p.m. Reducir ración a {sacos_sugeridos} sacos hoy (ahorro de {sacos_ahorrados} sacos)."
    else:
        semaforo = "VERDE"
        orden = f"✅ OPERACIÓN ÓPTIMA: Mantener aireación estándar y distribuir {sacos_sugeridos} sacos en 3 tomas."

    return {
        "biomasa_lbs": round(biomasa_lbs, 0),
        "sacos_base": round(sacos_base, 1),
        "sacos_sugeridos": sacos_sugeridos,
        "sacos_ahorrados": sacos_ahorrados,
        "ox_madrugada": ox_madrugada_est,
        "semaforo": semaforo,
        "orden": orden,
        "riesgo_mort_privado": riesgo_mort
    }
with st.sidebar:
    st.markdown("### 🦐 resilenIQ2411")
    st.caption("Inteligencia Predictiva Acuícola — Ecuador")
    finca_nombre = st.text_input("Nombre de la Finca:", value="Camaronera San Mateo")
    zona_sel = st.selectbox("Ubicación / Zona:", list(ZONAS_CAMARONERAS_EC.keys()))
    lat, lon = ZONAS_CAMARONERAS_EC[zona_sel]
    clima = obtener_clima_satelital(lat, lon)
    lunar_txt, es_aguaje = fase_lunar_aguaje()

    st.info(f"🛰️ **Clima Satelital ({zona_sel.split('(')[0].strip()}):**\n* Temp. Aire: **{clima['temp_aire']}°C**\n* Nubosidad Tarde: **{clima['nubosidad_tarde']}%**\n* Lluvia Nocturna: **{clima['prob_lluvia']}%**\n* Marea: **{lunar_txt}**")
    st.divider()
    modo_admin = st.toggle("🔐 Vista Privada Dueño SaaS (Mortalidad Oculta)", value=False)

st.markdown('<p class="big-title">🦐 resilenIQ2411</p><p class="sub-title">Copiloto Predictivo de Oxígeno, Balanceado y Cosecha (100% IA)</p>', unsafe_allow_html=True)
st.markdown(f"<div class='sello-tiempo'>🕒 Hora Ecuador: {ahora_ec().strftime('%d/%m/%Y - %H:%M')} | 📍 {finca_nombre}</div>", unsafe_allow_html=True)

tab_cliente, tab_pro = st.tabs(["🚦 Plan Esencial: Semáforo & Ración Diaria", "💰 Plan Gerencial Pro: Biomasa, FCA & Utilidad ($)"])

with tab_cliente:
    st.markdown("#### 📋 Lectura de Campo (4:00 p.m.) — Predicción Nocturna Automática")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        piscina_id = st.text_input("Piscina:", value="Piscina 04")
        hectareas = st.number_input("Hectáreas (ha):", min_value=0.5, value=8.5, step=0.5)
    with c2:
        densidad = st.number_input("Densidad (larvas/m²):", min_value=1, value=14, step=1)
        peso_g = st.number_input("Peso Promedio (gramos):", min_value=0.5, value=11.5, step=0.5)
    with c3:
        oxigeno_tarde = st.number_input("Oxígeno 4:00 p.m. (mg/L):", min_value=1.0, max_value=12.0, value=5.4, step=0.1)
        temp_agua = st.number_input("Temperatura Agua (°C):", min_value=20.0, max_value=36.0, value=29.2, step=0.2)
    with c4:
        bandejas_pct = st.number_input("Consumo Bandejas (%):", min_value=0, max_value=100, value=78, step=5)
        aireadores_ha = st.number_input("Aireadores por ha:", min_value=0.0, max_value=12.0, value=2.0, step=0.5)

    col_ex1, col_ex2 = st.columns(2)
    with col_ex1: salinidad = st.number_input("Salinidad (ppt):", min_value=0.0, max_value=45.0, value=18.0, step=1.0)
    with col_ex2: supervivencia = st.number_input("Supervivencia Estimada (%):", min_value=20.0, max_value=100.0, value=82.0, step=1.0)

    if st.button("⚡ Ejecutar Diagnóstico Predictivo & Semáforo", use_container_width=True):
        datos_in = {
            "hectareas": hectareas, "densidad": densidad, "peso_g": peso_g,
            "supervivencia": supervivencia, "oxigeno_tarde": oxigeno_tarde,
            "temp_agua": temp_agua, "salinidad": salinidad,
            "bandejas_pct": bandejas_pct, "aireadores_ha": aireadores_ha
        }
        res = motor_caja_negra_camaron(datos_in, clima, es_aguaje)

        color_hex = "#00ff87" if res["semaforo"] == "VERDE" else ("#ffd166" if res["semaforo"] == "AMARILLO" else "#ff4757")
        icono_sem = "🟢" if res["semaforo"] == "VERDE" else ("🟡" if res["semaforo"] == "AMARILLO" else "🔴")

        st.markdown(
            f"<div style='background-color:#162232; border:2px solid {color_hex}; border-radius:12px; padding:20px; margin-top:15px;'>"
            f"<h2 style='color:{color_hex}; margin-top:0;'>{icono_sem} SEMÁFORO {res['semaforo']} — {piscina_id}</h2>"
            f"<p style='font-size:1.15rem; font-weight:bold;'>{res['orden']}</p></div>",
            unsafe_allow_html=True
        )

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Oxígeno Proyectado 4:00 a.m.", f"{res['ox_madrugada']} mg/L", delta=f"{round(res['ox_madrugada'] - oxigeno_tarde, 2)} mg/L")
        m2.metric("Ración Sugerida Hoy", f"{res['sacos_sugeridos']} sacos", delta=f"-{res['sacos_ahorrados']} sacos ahorro" if res["sacos_ahorrados"] > 0 else "Ración completa")
        m3.metric("Biomasa Viva Estimada", f"{res['biomasa_lbs']:,.0f} lbs")
        m4.metric("Ahorro Balanceado Hoy", f"${round(res['sacos_ahorrados'] * 34.5, 2)} USD")

        if modo_admin:
            st.warning(f"🔐 **MOTOR PRIVADO ADMIN (Oculto al cliente):** Índice de Riesgo de Mortalidad a 48h = **{res['riesgo_mort_privado']}%** | Ración teórica sin ajuste = {res['sacos_base']} sacos.")

with tab_pro:
    st.markdown("#### 💰 Proyección Financiera de Cosecha & Rentabilidad (Plan Gerencial Pro)")
    p1, p2, p3 = st.columns(3)
    with p1:
        talla_obj = st.selectbox("Talla Objetivo de Cosecha:", list(PRECIOS_EMPACADORA_EC.keys()), index=2)
        precio_lb = st.number_input("Precio Empacadora ($/lb):", min_value=0.50, value=PRECIOS_EMPACADORA_EC[talla_obj], step=0.05)
    with p2:
        sacos_acumulados = st.number_input("Sacos Consumidos Acumulados:", min_value=1.0, value=680.0, step=10.0)
        costo_saco = st.number_input("Costo Promedio por Saco ($ USD):", min_value=15.0, value=34.50, step=0.5)
    with p3:
        otros_costos_ha = st.number_input("Larva, Bombeo y Nómina ($/ha):", min_value=500.0, value=2800.0, step=100.0)

    biomasa_actual_lbs = (hectareas * 10000 * densidad * (supervivencia / 100.0) * peso_g / 1000.0) * 2.20462
    kg_balanceado = sacos_acumulados * 25.0
    kg_camaron = biomasa_actual_lbs / 2.20462
    fca_real = round(kg_balanceado / max(kg_camaron, 1.0), 2)

    ingreso_bruto = biomasa_actual_lbs * precio_lb
    costo_balanceado_tot = sacos_acumulados * costo_saco
    costo_operativo_tot = (otros_costos_ha * hectareas) + costo_balanceado_tot
    utilidad_neta = ingreso_bruto - costo_operativo_tot

    f1, f2, f3, f4 = st.columns(4)
    f1.metric("FCA Real Actual", f"{fca_real}", delta="Óptimo (< 1.35)" if fca_real <= 1.35 else "Alto (Revisar ración)", delta_color="inverse")
    f2.metric("Venta Bruta Estimada", f"${ingreso_bruto:,.2f} USD")
    f3.metric("Costo Total Corrida", f"${costo_operativo_tot:,.2f} USD")
    f4.metric("Utilidad Neta Proyectada", f"${utilidad_neta:,.2f} USD", delta=f"${round(utilidad_neta / max(hectareas, 0.5), 0):,.0f} / ha")
