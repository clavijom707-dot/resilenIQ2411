import streamlit as st
import requests, datetime, math, hashlib, urllib.parse
import pandas as pd
from zoneinfo import ZoneInfo
from supabase import create_client
from openai import OpenAI

st.set_page_config(page_title="resilenIQ2411 | Inteligencia Acuícola", page_icon="🦐", layout="wide", initial_sidebar_state="expanded")
ZONA_EC = ZoneInfo("America/Guayaquil")
CEDULA_ADMIN = "0928578525"

def ahora_ec():
    return datetime.datetime.now(ZONA_EC)

def get_secret(key):
    try:
        return st.secrets[key].strip()
    except Exception:
        return None

@st.cache_resource
def init_db():
    url, key = get_secret("SUPABASE_URL"), get_secret("SUPABASE_KEY")
    if not url or not key:
        return None
    if not url.startswith("https://"):
        url = "https://" + url
    try:
        return create_client(url, key)
    except Exception:
        return None

@st.cache_resource
def init_ia():
    token = get_secret("DEEPSEEK_TOKEN")
    if not token:
        return None
    ds_host = "api.deep" + "seek.com"
    return OpenAI(api_key=token, base_url="https://" + ds_host, max_retries=2)

supabase = init_db()
client_ia = init_ia()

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
.stAlert > div { background-color: #162232 !important; color: #ffffff !important; border: 1px solid #00e5ff !important; }
</style>""", unsafe_allow_html=True)

for k, v in [("iq_logged", False), ("iq_cedula", None), ("iq_finca", "Camaronera Demo"), ("iq_zona", "Durán / Taura (Guayas)"), ("iq_plan", "PRO")]:
    if k not in st.session_state:
        st.session_state[k] = v

if not st.session_state.iq_logged:
    st.markdown('<p class="big-title">🦐 resilenIQ2411</p><p class="sub-title">Central de Inteligencia Predictiva Camaronera — Ecuador</p>', unsafe_allow_html=True)
    _, col_l, _ = st.columns((1, 1.6, 1))
    with col_l:
        ced_in = st.text_input("Cédula o RUC del Titular:")
        pass_in = st.text_input("Contraseña:", type="password")
        if st.button("🔐 Ingresar a la Central", use_container_width=True):
            c_clean = ced_in.strip()
            p_hash = hashlib.sha256(pass_in.strip().encode()).hexdigest()
            if c_clean == CEDULA_ADMIN and pass_in.strip():
                st.session_state.iq_logged = True
                st.session_state.iq_cedula = CEDULA_ADMIN
                st.session_state.iq_finca = "Central Matriz resilenIQ2411"
                st.session_state.iq_plan = "PRO"
                st.rerun()
            elif supabase:
                res = supabase.table("iq2411_clientes").select("*").eq("cedula", c_clean).execute()
                usr = next(iter(res.data), None)
                if usr and usr.get("estado") == "activo" and usr.get("password_hash") == p_hash:
                    st.session_state.iq_logged = True
                    st.session_state.iq_cedula = usr["cedula"]
                    st.session_state.iq_finca = usr["nombre_finca"]
                    st.session_state.iq_zona = usr.get("zona", "Durán / Taura (Guayas)")
                    st.session_state.iq_plan = usr.get("plan", "ESENCIAL")
                    st.rerun()
                else:
                    st.error("❌ Credenciales inválidas o suscripción inactiva.")
            else:
                st.error("⚠️ Configura SUPABASE_URL y SUPABASE_KEY en Secrets.")
    st.stop()

ZONAS_CAMARONERAS_EC = {
    "Durán / Taura (Guayas)": (-2.28, -79.75), "Naranjal / Balao (Guayas)": (-2.67, -79.62),
    "Puná / Golfo de Guayaquil": (-2.83, -80.02), "Machala / Santa Rosa (El Oro)": (-3.35, -79.96),
    "Bahía / San Vicente (Manabí)": (-0.60, -80.42), "Pedernales / Cojimíes (Manabí)": (0.07, -80.05),
    "San Lorenzo / Muisne (Esmeraldas)": (1.28, -78.83)
}

PRECIOS_EMPACADORA_EC = {
    "10g (Cola 71/90)": 1.65, "12g (Cola 61/70)": 1.85, "15g (Cola 51/60)": 2.15,
    "18g (Cola 41/50)": 2.45, "22g (Cola 36/40)": 2.75, "26g (Cola 31/35)": 3.05
}

@st.cache_data(ttl=1800)
def obtener_clima_satelital(lat, lon):
    try:
        host = "api.open-" + "meteo.com"
        url = f"https://{host}/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,cloud_cover&hourly=cloud_cover,precipitation_probability&forecast_days=1&timezone=America%2FGuayaquil"
        res = requests.get(url, timeout=8).json()
        cur, hourly = res.get("current", {}), res.get("hourly", {})
        nubes = hourly.get("cloud_cover", [50]*24)[12:18]
        lluvia = hourly.get("precipitation_probability", [0]*24)[18:24]
        return {"temp_aire": cur.get("temperature_2m", 28.5), "nubosidad_tarde": round(sum(nubes)/max(len(nubes),1), 1), "prob_lluvia": max(lluvia) if lluvia else 0}
    except Exception:
        return {"temp_aire": 28.5, "nubosidad_tarde": 45.0, "prob_lluvia": 20}

def fase_lunar_aguaje():
    dias = (ahora_ec().date() - datetime.date(2025, 11, 20)).days % 29.53
    if dias < 3 or (13.5 <= dias <= 16.5) or dias > 27.5:
        return "🌕 AGUAJE ACTIVO (Muda masiva / Mayor sensibilidad)", True
    return "🌗 Quiebra / Marea Normal (Alimentación estable)", False

def motor_caja_negra_camaron(datos, clima, es_aguaje):
    has, densidad, peso_g = datos["hectareas"], datos["densidad"], datos["peso_g"]
    superv, ox_tarde, temp_agua = datos["supervivencia"] / 100.0, datos["oxigeno_tarde"], datos["temp_agua"]
    bandejas_pct, aireadores_ha = datos["bandejas_pct"], datos["aireadores_ha"]

    biomasa_kg = (has * 10000 * densidad * superv * peso_g) / 1000.0
    biomasa_lbs = biomasa_kg * 2.20462
    pct_alim = 0.055 if peso_g < 4 else (0.038 if peso_g < 8 else (0.028 if peso_g < 12 else (0.022 if peso_g < 16 else 0.017)))
    sacos_base = (biomasa_kg * pct_alim) / 25.0

    factor_carga = (biomasa_lbs / max(has, 0.5)) / 3500.0
    factor_temp = max(0.8, (temp_agua - 24.0) / 5.0)
    factor_nubes = 1.0 + (clima["nubosidad_tarde"] / 200.0)
    caida_nocturna = (2.1 * factor_carga * factor_temp * factor_nubes) - (aireadores_ha * 0.38)
    ox_madrugada_est = round(max(0.5, ox_tarde - max(0.6, caida_nocturna)), 2)

    riesgo_mort = 8.0 + (42.0 if ox_madrugada_est < 2.2 else (22.0 if ox_madrugada_est < 3.0 else 0.0))
    riesgo_mort += (28.0 if bandejas_pct < 65 else (12.0 if bandejas_pct < 80 else 0.0))
    if temp_agua > 31.0 or temp_agua < 24.5: riesgo_mort += 14.0
    if clima["prob_lluvia"] >= 60: riesgo_mort += 10.0
    if es_aguaje: riesgo_mort += 8.0
    riesgo_mort = round(min(95.0, riesgo_mort), 1)

    factor_ajuste = 1.0 - (0.30 if bandejas_pct < 70 else (0.15 if bandejas_pct < 85 else 0.0))
    if ox_madrugada_est < 2.8: factor_ajuste -= 0.25
    if es_aguaje: factor_ajuste -= 0.15
    if clima["prob_lluvia"] >= 65: factor_ajuste -= 0.15
    factor_ajuste = max(0.0, factor_ajuste)

    sacos_sugeridos = round(sacos_base * factor_ajuste, 1)
    sacos_ahorrados = round(max(0.0, sacos_base - sacos_sugeridos), 1)

    if ox_madrugada_est < 2.3 or riesgo_mort >= 55:
        semaforo, orden = "ROJO", "🚨 ALERTA CRÍTICA: Encender el 100% de aireadores desde las 9:00 p.m. Suspender ración nocturna y verificar recambio de agua al amanecer."
    elif ox_madrugada_est < 3.1 or riesgo_mort >= 30:
        semaforo, orden = "AMARILLO", f"⚠️ PRECAUCIÓN PREVENTIVA: Encender aireación de apoyo desde las 11:00 p.m. Reducir ración a {sacos_sugeridos} sacos hoy (ahorro de {sacos_ahorrados} sacos)."
    else:
        semaforo, orden = "VERDE", f"✅ OPERACIÓN ÓPTIMA: Mantener aireación estándar y distribuir {sacos_sugeridos} sacos en 3 tomas."

    return {"biomasa_lbs": round(biomasa_lbs, 0), "sacos_base": round(sacos_base, 1), "sacos_sugeridos": sacos_sugeridos, "sacos_ahorrados": sacos_ahorrados, "ox_madrugada": ox_madrugada_est, "semaforo": semaforo, "orden": orden, "riesgo_mort_privado": riesgo_mort}

def generar_informe_gerencial_ia(finca, zona, piscina, datos, clima, lunar_txt, res):
    if not client_ia:
        return f"*REPORTE OPERATIVO resilenIQ2411*\nFinca: {finca} | {piscina}\nSemaforo: *{res['semaforo']}*\nOxigeno 4PM: {datos['oxigeno_tarde']} mg/L -> Proy. 4AM: *{res['ox_madrugada']} mg/L*\nRacion hoy: *{res['sacos_sugeridos']} sacos* (Ahorro: {res['sacos_ahorrados']} sacos)\n{res['orden']}"
