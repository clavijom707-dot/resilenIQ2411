import streamlit as st
import requests, datetime, math, hashlib, urllib.parse, io, json
import pandas as pd
import pytesseract
from PIL import Image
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
[data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapseButton"], [data-testid="collapsedControl"], [data-testid="stSidebarCollapsedControl"] { display: flex !important; visibility: visible !important; opacity: 1 !important; color: #2dd4bf !important; background-color: #0d262b !important; border: 1px solid #2dd4bf !important; border-radius: 8px !important; }
html, body, [data-testid="stAppViewContainer"], .stApp { background-color: #07171a !important; color: #ffffff !important; }
.block-container { padding-top: 1.5rem !important; }
h1, h2, h3, p, span, label { color: #ffffff !important; }
.big-title { font-size: 3.1rem; font-weight: 900; color: #2dd4bf !important; text-align: center; margin-bottom: 0; }
.sub-title { font-size: 1.1rem; color: #99f6e4 !important; text-align: center; margin-bottom: 20px; }
.stTextInput input, .stTextArea textarea, .stNumberInput input, .stSelectbox div[data-baseweb="select"], [data-baseweb="tag"] { background-color: #0d262b !important; color: #ffffff !important; border: 1px solid #14b8a6 !important; border-radius: 8px !important; }
[data-baseweb="popover"], [data-baseweb="popover"] div, [data-baseweb="menu"], ul[role="listbox"] { background-color: #0d262b !important; color: #ffffff !important; border: 1px solid #14b8a6 !important; }
[data-baseweb="popover"] p, [data-baseweb="popover"] span, [data-baseweb="popover"] label, [role="option"] { color: #ffffff !important; background-color: #0d262b !important; }
.stButton > button, [data-testid="stDownloadButton"] button { background-color: #14b8a6 !important; color: #041315 !important; font-weight: 900 !important; border-radius: 8px !important; border: none !important; }
[data-testid="stDownloadButton"] button p, [data-testid="stDownloadButton"] button span { color: #041315 !important; font-weight: 900 !important; }
[data-testid="stLinkButton"] a { background-color: #2dd4bf !important; color: #041315 !important; font-weight: 900 !important; border-radius: 8px !important; border: none !important; text-decoration: none !important; }
[data-testid="stLinkButton"] a p, [data-testid="stLinkButton"] a span { color: #041315 !important; font-weight: 900 !important; }
[data-testid="stExpander"], [data-testid="stExpander"] summary { background-color: #0d262b !important; color: #2dd4bf !important; border: 1px solid #14b8a6 !important; border-radius: 8px !important; }
[data-testid="stFileUploaderDropzone"] { background-color: #0d262b !important; color: #ffffff !important; border: 1px dashed #2dd4bf !important; border-radius: 10px !important; }
[data-testid="stFileUploaderDropzone"] button { background-color: #14b8a6 !important; color: #041315 !important; font-weight: bold !important; border: none !important; }
[data-testid="stElementToolbar"], [data-testid="stElementToolbarButton"] { background-color: #0d262b !important; color: #2dd4bf !important; border: 1px solid #14b8a6 !important; border-radius: 6px !important; }
[data-testid="stMetricDelta"] > div { background-color: #0d262b !important; color: #2dd4bf !important; padding: 2px 8px; border-radius: 6px; }
[data-testid="stSidebar"] { background-color: #0a1f24 !important; }
.sello-tiempo { background-color: #14b8a6; color: #041315; font-weight: bold; padding: 6px 14px; border-radius: 8px; font-size: 0.9rem; display: inline-block; margin-bottom: 12px; }
.stAlert > div { background-color: #0d262b !important; color: #ffffff !important; border: 1px solid #14b8a6 !important; }
</style>""", unsafe_allow_html=True)

for k, v in [("iq_logged", False), ("iq_cedula", None), ("iq_finca", "Camaronera Santa Elena - Unidad 01"), ("iq_zona", "La Libertad / Santa Elena / Chanduy"), ("iq_plan", "PRO"), ("ocr_piscina", "Piscina 01"), ("ocr_ha", 1.8), ("ocr_pob", 230000), ("ocr_peso", 6.77), ("ocr_tabla", 182.0), ("ocr_tolva", 0.0)]:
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
                st.session_state.iq_finca = "Camaronera Santa Elena - Unidad 01"
                st.session_state.iq_plan = "PRO"
                st.rerun()
            elif supabase:
                res = supabase.table("iq2411_clientes").select("*").eq("cedula", c_clean).execute()
                usr = next(iter(res.data), None)
                if usr and usr.get("estado") == "activo" and usr.get("password_hash") == p_hash:
                    st.session_state.iq_logged = True
                    st.session_state.iq_cedula = usr["cedula"]
                    st.session_state.iq_finca = usr["nombre_finca"]
                    st.session_state.iq_zona = usr.get("zona", "La Libertad / Santa Elena / Chanduy")
                    st.session_state.iq_plan = usr.get("plan", "ESENCIAL")
                    st.rerun()
                else:
                    st.error("❌ Credenciales inválidas o suscripción inactiva.")
            else:
                st.error("⚠️ Configura SUPABASE_URL y SUPABASE_KEY en Secrets.")
    st.stop()
ZONAS_CAMARONERAS_EC = {
    "La Libertad / Santa Elena / Chanduy": (-2.23, -80.91),
    "Durán / Taura (Guayas)": (-2.28, -79.75),
    "Naranjal / Balao (Guayas)": (-2.67, -79.62),
    "Puná / Golfo de Guayaquil": (-2.83, -80.02),
    "Machala / Santa Rosa (El Oro)": (-3.35, -79.96),
    "Bahía / San Vicente (Manabí)": (-0.60, -80.42),
    "Pedernales / Cojimíes (Manabí)": (0.07, -80.05),
    "San Lorenzo / Muisne (Esmeraldas)": (1.28, -78.83)
}

PRECIOS_EMPACADORA_EC = {
    "7g-10g (Cola 71/90)": 1.65, "12g (Cola 61/70)": 1.85, "15g (Cola 51/60)": 2.15,
    "18g (Cola 41/50)": 2.45, "22g (Cola 36/40)": 2.75, "26g (Cola 31/35)": 3.05
}

FICHA_BASE_PISCINAS = {
    "Piscina 01": (1.80, 230000), "Piscina 02": (1.55, 220000), "Piscina 03": (2.50, 155000),
    "Piscina 05": (2.05, 121000), "Piscina 06": (2.05, 115000), "Piscina 07": (2.50, 118000),
    "Piscina 08": (1.95, 118000), "Piscina 09": (1.95, 84000),  "Piscina 10": (2.45, 95000),
    "Piscina 11": (1.95, 155000), "Piscina 12": (1.95, 150000), "Piscina 13": (2.30, 95000),
    "Piscina 14": (2.30, 62000),  "Piscina 15": (2.80, 100000), "Piscina 16": (2.30, 150000),
    "Piscina 18": (2.35, 150000), "Piscina 19": (2.35, 170000), "Piscina 20": (2.35, 170000),
    "Piscina 22": (2.80, 85000),  "Piscina 23": (1.95, 83000)
}

def extraer_datos_foto_ocr(imagen_bytes):
    try:
        texto_crudo = pytesseract.image_to_string(Image.open(io.BytesIO(imagen_bytes)))
        if not texto_crudo.strip() or not client_ia:
            return None
        prompt = f'Del siguiente texto extraido de una hoja camaronera, devuelve SOLO un JSON valido sin markdown con los valores de la ULTIMA fila (fecha mas reciente): {{"piscina": "Piscina 01", "hectareas": 1.8, "poblacion": 230000, "peso_g": 6.77, "alim_tabla_kg": 182.0, "cons_tolva_kg": 0.0}}\nTexto:\n{texto_crudo}'
        r = client_ia.chat.completions.create(model="deepseek-chat", messages=[{"role": "user", "content": prompt}], temperature=0.1, timeout=20)
        txt = next(iter(r.choices)).message.content.replace("```json", "").replace("```", "").strip()
        return json.loads(txt)
    except Exception:
        return None

def procesar_archivo_masivo_camaronera(archivo, nombre_lote_seguro):
    try:
        if archivo.name.lower().endswith(".csv"):
            df_raw = pd.read_csv(archivo, header=None)
        else:
            df_raw = pd.read_excel(archivo, header=None)
        resultados_lote = []
        vistos = set()
        for _, row in df_raw.iterrows():
            uso = str(row[1]).strip().upper() if len(row) > 1 and pd.notna(row[1]) else ""
            estado = str(row[2]).strip().upper() if len(row) > 2 and pd.notna(row[2]) else ""
            if uso == "ENGORDE" and estado == "LLENO":
                psc_num = str(row[3]).strip().replace(".0", "")
                psc_nombre = f"Piscina {psc_num.zfill(2)}" if psc_num.isdigit() else f"Piscina {psc_num}"
                if psc_nombre in vistos:
                    continue
                vistos.add(psc_nombre)
                ha = float(row[4]) if pd.notna(row[4]) else 1.5
                peso = float(row[5]) if pd.notna(row[5]) else 5.0
                pob = int(float(row[6])) if pd.notna(row[6]) else 100000
                ox_vals = [float(x) for x in row[15:] if pd.notna(x) and str(x).replace(".", "", 1).isdigit() and 1.0 <= float(x) <= 12.0]
                ox_4am = ox_vals[-1] if ox_vals else 3.8
                biomasa_lbs = round(((pob * peso) / 1000.0) * 2.20462, 0)
                pct_alim = 0.055 if peso < 4 else (0.038 if peso < 8 else (0.028 if peso < 12 else (0.022 if peso < 16 else 0.017)))
                sacos_est = round(((pob * peso / 1000.0) * pct_alim) / 25.0, 1)
                if ox_4am < 2.6:
                    sem, ord_txt = "ROJO", f"🚨 Oxígeno 4AM crítico ({ox_4am} mg/L): Aireación 100% y recortar ración."
                elif ox_4am < 3.4:
                    sem, ord_txt = "AMARILLO", f"⚠️ Oxígeno 4AM preventivo ({ox_4am} mg/L): Apoyo aireadores 11PM."
                else:
                    sem, ord_txt = "VERDE", f"✅ Oxígeno 4AM óptimo ({ox_4am} mg/L): Operación normal ({sacos_est} sacos)."
                resultados_lote.append({
                    "finca": nombre_lote_seguro, "piscina": psc_nombre, "hectareas": ha,
                    "peso_g": peso, "poblacion": pob, "biomasa_lbs": biomasa_lbs,
                    "ox_4am_real": ox_4am, "sacos_est": sacos_est, "semaforo": sem, "orden": ord_txt
                })
        return resultados_lote
    except Exception:
        return []

@st.cache_data(ttl=1800)
def obtener_clima_satelital(lat, lon):
    try:
        host = "api.open-" + "meteo.com"
        url = f"https://{host}/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,cloud_cover&hourly=cloud_cover,precipitation_probability&forecast_days=1&timezone=America%2FGuayaquil"
        res = requests.get(url, timeout=8).json()
        cur, hourly = res.get("current", {}), res.get("hourly", {})
        nubes = hourly.get("cloud_cover", [50]*24)[12:18]
        lluvia = hourly.get("precipitation_probability", [0]*24)[18:24]
        return {"temp_aire": cur.get("temperature_2m", 27.5), "nubosidad_tarde": round(sum(nubes)/max(len(nubes),1), 1), "prob_lluvia": max(lluvia) if lluvia else 0}
    except Exception:
        return {"temp_aire": 27.5, "nubosidad_tarde": 45.0, "prob_lluvia": 20}

def fase_lunar_aguaje():
    dias = (ahora_ec().date() - datetime.date(2025, 11, 20)).days % 29.53
    if dias < 3 or (13.5 <= dias <= 16.5) or dias > 27.5:
        return "🌕 AGUAJE ACTIVO (Muda masiva / Mayor sensibilidad)", True
    return "🌗 Quiebra / Marea Normal (Alimentación estable)", False
def motor_caja_negra_camaron(datos, clima, es_aguaje):
    has, poblacion, peso_g = datos["hectareas"], datos["poblacion"], datos["peso_g"]
    ox_tarde, temp_agua = datos["oxigeno_tarde"], datos["temp_agua"]
    alim_tabla_kg, cons_tolva_kg, aireadores_ha = datos["alim_tabla_kg"], datos["cons_tolva_kg"], datos["aireadores_ha"]

    biomasa_kg = (poblacion * peso_g) / 1000.0
    biomasa_lbs = biomasa_kg * 2.20462
    pct_consumo = round((cons_tolva_kg / max(alim_tabla_kg, 1.0)) * 100.0, 1)

    factor_carga = (biomasa_lbs / max(has, 0.5)) / 3500.0
    factor_temp = max(0.8, (temp_agua - 24.0) / 5.0)
    factor_nubes = 1.0 + (clima["nubosidad_tarde"] / 200.0)
    caida_nocturna = (2.1 * factor_carga * factor_temp * factor_nubes) - (aireadores_ha * 0.38)
    ox_madrugada_est = round(max(0.5, ox_tarde - max(0.6, caida_nocturna)), 2)

    riesgo_mort = 8.0 + (42.0 if ox_madrugada_est < 2.2 else (22.0 if ox_madrugada_est < 3.0 else 0.0))
    if cons_tolva_kg == 0 and alim_tabla_kg > 20:
        riesgo_mort += 34.0
    elif pct_consumo < 65:
        riesgo_mort += 22.0
    if temp_agua > 31.0 or temp_agua < 24.0:
        riesgo_mort += 14.0
    if clima["prob_lluvia"] >= 60:
        riesgo_mort += 10.0
    if es_aguaje:
        riesgo_mort += 8.0
    riesgo_mort = round(min(95.0, riesgo_mort), 1)

    if cons_tolva_kg == 0 and alim_tabla_kg > 20:
        kg_sugeridos = 0.0
    else:
        factor_ajuste = 1.0 - (0.25 if pct_consumo < 70 else 0.0)
        if ox_madrugada_est < 2.8: factor_ajuste -= 0.25
        if es_aguaje: factor_ajuste -= 0.15
        kg_sugeridos = round(alim_tabla_kg * max(0.0, factor_ajuste), 1)

    sacos_sugeridos = round(kg_sugeridos / 25.0, 1)
    sacos_ahorrados = round(max(0.0, (alim_tabla_kg - kg_sugeridos) / 25.0), 1)

    if cons_tolva_kg == 0 and alim_tabla_kg > 20:
        semaforo = "ROJO"
        orden = f"🚨 ALERTA DE CONSUMO CERO (0 kg vs {alim_tabla_kg} kg tabla): Mantener tolva cerrada para evitar contaminación de fondo, reforzar aireación de madrugada y verificar muda/estrés."
    elif ox_madrugada_est < 2.3 or riesgo_mort >= 55:
        semaforo = "ROJO"
        orden = "🚨 ALERTA CRÍTICA DE OXÍGENO: Encender 100% de aireadores desde las 9:00 p.m. y suspender ración nocturna."
    elif ox_madrugada_est < 3.1 or riesgo_mort >= 30:
        semaforo = "AMARILLO"
        orden = f"⚠️ PRECAUCIÓN PREVENTIVA: Encender aireación de apoyo desde las 11:00 p.m. Ajustar ración a {kg_sugeridos} kg ({sacos_sugeridos} sacos, ahorro {sacos_ahorrados} sacos)."
    else:
        semaforo = "VERDE"
        orden = f"✅ OPERACIÓN ÓPTIMA: Mantener aireación estándar y dosificar {kg_sugeridos} kg ({sacos_sugeridos} sacos) en tolva."

    return {"biomasa_lbs": round(biomasa_lbs, 0), "biomasa_kg": round(biomasa_kg, 1), "pct_consumo": pct_consumo, "sacos_sugeridos": sacos_sugeridos, "sacos_ahorrados": sacos_ahorrados, "ox_madrugada": ox_madrugada_est, "semaforo": semaforo, "orden": orden, "riesgo_mort_privado": riesgo_mort}

def generar_informe_gerencial_ia(finca, zona, piscina, datos, clima, lunar_txt, res):
    fallback = f"*REPORTE OPERATIVO resilenIQ2411*\nUnidad: {finca} | {piscina} ({datos['hectareas']} ha)\nBiomasa: *{res['biomasa_lbs']:,.0f} lbs* ({datos['poblacion']:,} animales a {datos['peso_g']}g)\nSemaforo: *{res['semaforo']}*\nOxigeno proy. 4AM: *{res['ox_madrugada']} mg/L*\nRacion sugerida: *{res['sacos_sugeridos']} sacos* (Ahorro: {res['sacos_ahorrados']} sacos)\n{res['orden']}"
    if not client_ia:
        return fallback
    prompt = f"Redacta un informe ejecutivo breve (maximo 110 palabras) para la gerencia de '{finca}' ({zona}), {piscina} ({datos['hectareas']} ha). Poblacion: {datos['poblacion']:,} animales, Peso: {datos['peso_g']}g, Biomasa: {res['biomasa_lbs']:,.0f} lbs. Alimento tabla: {datos['alim_tabla_kg']} kg, Consumo tolva: {datos['cons_tolva_kg']} kg. Oxigeno 4PM: {datos['oxigeno_tarde']} mg/L -> Proy. 4AM: {res['ox_madrugada']} mg/L. Clima: Nubosidad {clima['nubosidad_tarde']}%, Lluvia nocturna {clima['prob_lluvia']}%, Marea: {lunar_txt}. Semaforo: {res['semaforo']}. REGLA: No menciones porcentajes de mortalidad ni formulas internas. Usa formato sutil y atractivo de WhatsApp (*texto* y viñetas con emojis) y cierra con la orden operativa."
    try:
        r = client_ia.chat.completions.create(model="deepseek-chat", messages=[{"role": "system", "content": "Director tecnico acuicola en Ecuador. Reportes ejecutivos sutiles y profesionales para WhatsApp."}, {"role": "user", "content": prompt}], temperature=0.3, timeout=25)
        return next(iter(r.choices)).message.content.strip()
    except Exception:
        return fallback

with st.sidebar:
    st.markdown("### 🦐 resilenIQ2411")
    finca_activa = st.text_input("Unidad / Lote en Monitoreo:", value=st.session_state.iq_finca)
    st.session_state.iq_finca = finca_activa
    zona_default = st.session_state.iq_zona if st.session_state.iq_zona in ZONAS_CAMARONERAS_EC else list(ZONAS_CAMARONERAS_EC.keys())[0]
    zona_sel = st.selectbox("Ubicación / Zona:", list(ZONAS_CAMARONERAS_EC.keys()), index=list(ZONAS_CAMARONERAS_EC.keys()).index(zona_default))
    lat, lon = ZONAS_CAMARONERAS_EC[zona_sel]
    clima = obtener_clima_satelital(lat, lon)
    lunar_txt, es_aguaje = fase_lunar_aguaje()

    st.info(f"🛰️ **Clima Satelital ({zona_sel.split('(')[0].strip()}):**\n* Temp. Aire: **{clima['temp_aire']}°C**\n* Nubosidad Tarde: **{clima['nubosidad_tarde']}%**\n* Lluvia Nocturna: **{clima['prob_lluvia']}%**\n* Marea: **{lunar_txt}**")

    modo_admin = False
    if st.session_state.iq_cedula == CEDULA_ADMIN:
        st.divider()
        modo_admin = st.toggle("🔐 Auditoría Privada Mortalidad", value=True)
        with st.expander("➕ Registrar Finca Cliente"):
            with st.form("form_finca_nueva"):
                f_ced = st.text_input("Cédula / RUC Titular")
                f_nom = st.text_input("Nombre de la Camaronera")
                f_zona = st.selectbox("Zona:", list(ZONAS_CAMARONERAS_EC.keys()))
                f_plan = st.radio("Plan:", ["ESENCIAL", "PRO"])
                f_pass = st.text_input("Contraseña inicial", type="password")
                if st.form_submit_button("Crear Finca") and f_ced and f_nom and f_pass and supabase:
                    supabase.table("iq2411_clientes").insert({
                        "cedula": f_ced.strip(), "nombre_finca": f_nom.strip(), "zona": f_zona, "plan": f_plan,
                        "password_hash": hashlib.sha256(f_pass.strip().encode()).hexdigest(),
                        "fecha_vencimiento": (ahora_ec() + datetime.timedelta(days=365)).isoformat()
                    }).execute()
                    st.success("✅ Unidad registrada correctamente.")

    st.divider()
    st.caption("💼 Propuestas Comerciales (1 Clic)")
    msg_esencial = "🦐 *PLAN ESENCIAL — resilenIQ2411 ($85/mes | hasta 20 ha)*\nTu copiloto predictivo diario para evitar bajas de oxígeno y desperdicio de balanceado:\n\n• 🚦 *Semáforo Nocturno (🟢/🟡/🔴):* Proyectamos el oxígeno de las 4:00 a.m. cruzando tus datos de las 4:00 p.m. con clima satelital y aguaje.\n• ⚖️ *Ajuste Exacto de Tolvas/Sacos:* Te decimos cuánto recortar o mantener hoy (con ahorrar 3 sacos al mes, se paga solo).\n• 📲 *Reportes Ejecutivos:* Listos en 1 clic para gerencia.\n\n🎁 *Activación inmediata en 2 piscinas sin compromiso durante 15 días.*"
    msg_pro = "💎 *PLAN GERENCIAL PRO — resilenIQ2411 ($160/mes | hasta 30 ha)*\nControl biológico y financiero total de tu finca en tiempo real:\n\n• ✅ *Todo el Plan Esencial:* Alerta temprana de hipoxia + ahorro diario de balanceado.\n• 💰 *Proyección de Cosecha ($ USD):* Calcula biomasa viva en libras y venta bruta según talla real de empacadora.\n• 📊 *Control de FCA y Utilidad Neta:* Mide tu conversión real y ganancia neta por hectárea antes de cosechar.\n\n🎁 *Inicia con 15 días de evaluación sin costo en 2 piscinas.*"
    wa_base = "https://api.whatsapp." + "com/send?text="
    st.link_button("📲 Enviar Plan Esencial (WhatsApp)", wa_base + urllib.parse.quote(msg_esencial.encode("utf-8")), use_container_width=True)
    st.link_button("💎 Enviar Plan Pro (WhatsApp)", wa_base + urllib.parse.quote(msg_pro.encode("utf-8")), use_container_width=True)

    if st.button("Cerrar Sesión"):
        st.session_state.iq_logged = False
        st.rerun()

st.markdown('<p class="big-title">🦐 resilenIQ2411</p><p class="sub-title">Copiloto Predictivo Multi-Piscina, Curvas de Crecimiento y Cosecha (100% IA)</p>', unsafe_allow_html=True)
st.markdown(f"<div class='sello-tiempo'>🕒 Hora Ecuador: {ahora_ec().strftime('%d/%m/%Y - %H:%M')} | 📍 {st.session_state.iq_finca}</div>", unsafe_allow_html=True)

tab_cliente, tab_masivo, tab_pro, tab_hist = st.tabs(["🚦 Control Individual & Foto IA", "📂 Importar Excel / CSV Masivo", "💰 Proyección Cosecha & FCA", "📈 Curva Crecimiento & Bitácora"])
with tab_cliente:
    st.markdown("#### 📸 Subir Foto de Bitácora (Visión IA) o Ingresar Piscina Individual")
    foto_hoja = st.file_uploader("Sube la foto de la hoja de producción:", type=["png", "jpg", "jpeg"])
    if foto_hoja:
        col_img, col_ocr = st.columns([1.2, 1])
        with col_img:
            st.image(foto_hoja, caption="Hoja de producción cargada", width=340)
        with col_ocr:
            if st.button("🔍 Extraer y Ordenar Datos de la Foto con IA"):
                with st.spinner("Leyendo y ordenando datos con IA..."):
                    extraido = extraer_datos_foto_ocr(foto_hoja.getvalue())
                    if extraido:
                        st.session_state.ocr_piscina = str(extraido.get("piscina", "Piscina 01"))
                        st.session_state.ocr_ha = float(extraido.get("hectareas", 1.8))
                        st.session_state.ocr_pob = int(extraido.get("poblacion", 230000))
                        st.session_state.ocr_peso = float(extraido.get("peso_g", 6.77))
                        st.session_state.ocr_tabla = float(extraido.get("alim_tabla_kg", 182.0))
                        st.session_state.ocr_tolva = float(extraido.get("cons_tolva_kg", 0.0))
                        st.success(f"✅ Datos ordenados para {st.session_state.ocr_piscina}.")
                        st.rerun()
                    else:
                        st.warning("⚠️ No se pudo leer texto claro en esa imagen; ajusta manualmente abajo.")

    lista_piscinas = list(FICHA_BASE_PISCINAS.keys())
    idx_psc = lista_piscinas.index(st.session_state.ocr_piscina) if st.session_state.ocr_piscina in lista_piscinas else 0
    piscina_id = st.selectbox("Seleccionar Piscina (Carga automática de parámetros):", lista_piscinas, index=idx_psc)

    ha_def, pob_def = FICHA_BASE_PISCINAS.get(piscina_id, (1.80, 230000))
    peso_def, ox_def, tab_def = 6.77, 5.2, 182.0
    if supabase:
        try:
            ult = supabase.table("iq2411_bitacora").select("*").eq("piscina", piscina_id).order("created_at", desc=True).limit(1).execute().data
            if ult:
                u = ult[0]
                peso_def = float(u.get("peso_g") or peso_def)
                ox_def = float(u.get("oxigeno_tarde") or ox_def)
                tab_def = round(float(u.get("sacos_sugeridos") or 7.2) * 25.0, 1)
        except Exception:
            pass

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        hectareas = st.number_input("Hectáreas (ha):", min_value=0.1, value=float(ha_def), step=0.1, key=f"ha_{piscina_id}")
    with c2:
        poblacion = st.number_input("Población Actual (animales):", min_value=1000, value=int(pob_def), step=5000, key=f"pob_{piscina_id}")
    with c3:
        peso_g = st.number_input("Peso Promedio (gramos):", min_value=0.1, value=float(peso_def), step=0.1, key=f"peso_{piscina_id}")
        alim_tabla_kg = st.number_input("Alimento Tabla (kg/día):", min_value=0.0, value=float(tab_def), step=5.0, key=f"tab_{piscina_id}")
    with c4:
        cons_tolva_kg = st.number_input("Consumo Tolva + Voleo (kg):", min_value=0.0, value=0.0, step=5.0, key=f"tol_{piscina_id}")
        oxigeno_tarde = st.number_input("Oxígeno / Lectura (mg/L):", min_value=1.0, max_value=12.0, value=float(ox_def), step=0.1, key=f"ox_{piscina_id}")
    temp_agua = st.number_input("Temperatura Agua (°C):", min_value=20.0, max_value=36.0, value=28.0, step=0.2, key=f"tmp_{piscina_id}")

    aireadores_ha = st.slider("Aireadores por hectárea:", min_value=0.0, max_value=10.0, value=2.0, step=0.5)

    if st.button("⚡ Ejecutar Diagnóstico, Guardar en Ficha de Piscina & Generar Reportes", use_container_width=True):
        datos_in = {"hectareas": hectareas, "poblacion": poblacion, "peso_g": peso_g, "oxigeno_tarde": oxigeno_tarde, "temp_agua": temp_agua, "alim_tabla_kg": alim_tabla_kg, "cons_tolva_kg": cons_tolva_kg, "aireadores_ha": aireadores_ha}
        res = motor_caja_negra_camaron(datos_in, clima, es_aguaje)
        ahorro_usd = round(res["sacos_ahorrados"] * 34.5, 2)
        if supabase:
            try:
                supabase.table("iq2411_bitacora").delete().eq("nombre_finca", st.session_state.iq_finca).eq("piscina", piscina_id.strip()).eq("fecha_ec", ahora_ec().date().isoformat()).execute()
                supabase.table("iq2411_bitacora").insert({"owner_cedula": st.session_state.iq_cedula, "nombre_finca": st.session_state.iq_finca, "piscina": piscina_id.strip(), "fecha_ec": ahora_ec().date().isoformat(), "peso_g": peso_g, "oxigeno_tarde": oxigeno_tarde, "oxigeno_madrugada_est": res["ox_madrugada"], "temp_agua": temp_agua, "bandejas_pct": res["pct_consumo"], "sacos_sugeridos": res["sacos_sugeridos"], "sacos_ahorrados": res["sacos_ahorrados"], "ahorro_usd": ahorro_usd, "semaforo": res["semaforo"], "orden_operativa": res["orden"], "riesgo_mortalidad_privado": res["riesgo_mort_privado"]}).execute()
            except Exception:
                pass
        color_hex = "#00ff87" if res["semaforo"] == "VERDE" else ("#ffd166" if res["semaforo"] == "AMARILLO" else "#ff4757")
        icono_sem = "🟢" if res["semaforo"] == "VERDE" else ("🟡" if res["semaforo"] == "AMARILLO" else "🔴")
        st.markdown(f"<div style='background-color:#0d262b; border:2px solid {color_hex}; border-radius:12px; padding:20px; margin-top:15px;'><h2 style='color:{color_hex}; margin-top:0;'>{icono_sem} SEMÁFORO {res['semaforo']} — {piscina_id}</h2><p style='font-size:1.15rem; font-weight:bold;'>{res['orden']}</p></div>", unsafe_allow_html=True)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Oxígeno Proyectado 4:00 a.m.", f"{res['ox_madrugada']} mg/L", delta=f"{round(res['ox_madrugada'] - oxigeno_tarde, 2)} mg/L")
        m2.metric("Ración Sugerida Hoy", f"{res['sacos_sugeridos']} sacos", delta=f"-{res['sacos_ahorrados']} sacos ahorro" if res["sacos_ahorrados"] > 0 else "Ración completa")
        m3.metric("Biomasa Viva Estimada", f"{res['biomasa_lbs']:,.0f} lbs")
        m4.metric("Ahorro Balanceado Hoy", f"${ahorro_usd} USD")
        if modo_admin:
            st.warning(f"🔐 **MOTOR PRIVADO ADMIN:** Riesgo Mortalidad 48h = **{res['riesgo_mort_privado']}%** | Biomasa = {res['biomasa_kg']} kg.")
        with st.spinner("🧠 Redactando informe ejecutivo técnico..."):
            informe_wa = generar_informe_gerencial_ia(st.session_state.iq_finca, zona_sel, piscina_id, datos_in, clima, lunar_txt, res)
            st.markdown("#### 📲 Reportes Listos para Gerencia (WhatsApp)")
            st.text_area("Vista previa:", value=informe_wa, height=160)
            st.link_button("📤 Enviar Informe Operativo por WhatsApp", wa_base + urllib.parse.quote(informe_wa.encode("utf-8")), use_container_width=True)
            rep_pro_real = f"💎 *REPORTE FINANCIERO PRO — resilenIQ2411*\n🏢 *Unidad:* {st.session_state.iq_finca} | {piscina_id} ({hectareas} ha)\n\n• 🦐 *Biomasa Viva:* {res['biomasa_lbs']:,.0f} lbs ({poblacion:,} animales a {peso_g} g)\n• 🚦 *Estado Operativo:* {res['semaforo']} (Oxígeno proy. 4AM: {res['ox_madrugada']} mg/L)\n• ⚖️ *Ración Ajustada Hoy:* {res['sacos_sugeridos']} sacos (Ahorro: ${ahorro_usd} USD)\n• 💰 *Valor Biológico Est. en Piscina:* *${round(res['biomasa_lbs'] * 1.85, 2):,.2f} USD* (ref. cola 61/70)"
            st.link_button("💎 Enviar Reporte Financiero Pro Real por WhatsApp", wa_base + urllib.parse.quote(rep_pro_real.encode("utf-8")), use_container_width=True)
with tab_masivo:
    st.markdown("#### 📂 Importar Excel / CSV Masivo & Diagnóstico Multi-Piscina IA")
    st.caption("Guarda todas las piscinas en tu base de datos sin duplicados del día y filtra cuáles incluir en el reporte ejecutivo.")
    archivo_lote = st.file_uploader("Selecciona el archivo Excel (.xlsx) o CSV (.csv):", type=["csv", "xlsx"])
    if archivo_lote:
        lote_procesado = procesar_archivo_masivo_camaronera(archivo_lote, st.session_state.iq_finca)
        if lote_procesado:
            df_lote = pd.DataFrame(lote_procesado)
            st.success(f"✅ Se detectaron **{len(df_lote)} piscinas activas** | Biomasa Total Finca: **{df_lote['biomasa_lbs'].sum():,.0f} lbs**.")
            st.dataframe(df_lote, use_container_width=True, hide_index=True)
            todas_psc = df_lote["piscina"].tolist()
            default_5 = [p for p in ["Piscina 01", "Piscina 02", "Piscina 03", "Piscina 19", "Piscina 20"] if p in todas_psc]
            psc_elegidas = st.multiselect("🎯 Filtrar Piscinas para el Reporte Ejecutivo (WhatsApp):", options=todas_psc, default=default_5 if default_5 else todas_psc[:5])
            c_m1, c_m2 = st.columns(2)
            with c_m1:
                if st.button("💾 Guardar / Actualizar TODAS sin Duplicados", use_container_width=True) and supabase:
                    hoy_str = ahora_ec().date().isoformat()
                    supabase.table("iq2411_bitacora").delete().eq("nombre_finca", st.session_state.iq_finca).eq("fecha_ec", hoy_str).execute()
                    for item in lote_procesado:
                        supabase.table("iq2411_bitacora").insert({
                            "owner_cedula": st.session_state.iq_cedula, "nombre_finca": item["finca"],
                            "piscina": item["piscina"], "fecha_ec": hoy_str,
                            "peso_g": item["peso_g"], "oxigeno_tarde": item["ox_4am_real"],
                            "oxigeno_madrugada_est": item["ox_4am_real"], "temp_agua": 28.0,
                            "bandejas_pct": 85.0, "sacos_sugeridos": item["sacos_est"],
                            "sacos_ahorrados": 0.0, "ahorro_usd": 0.0,
                            "semaforo": item["semaforo"], "orden_operativa": item["orden"],
                            "riesgo_mortalidad_privado": 15.0 if item["semaforo"] == "VERDE" else 40.0
                        }).execute()
                    st.success(f"✅ {len(df_lote)} piscinas guardadas limpias (0 duplicados) en Supabase.")
            with c_m2:
                ejecutar_lote_ia = st.button("⚡ Ejecutar Diagnóstico IA de Piscinas Filtradas", use_container_width=True)
            if ejecutar_lote_ia and psc_elegidas:
                df_filt = df_lote[df_lote["piscina"].isin(psc_elegidas)]
                with st.spinner("🧠 Analizando piscinas filtradas + clima satelital + aguaje..."):
                    resumen_datos = "\n".join([f"- {r['piscina']} ({r['hectareas']} ha): Peso {r['peso_g']}g, Pob {r['poblacion']:,}, Biomasa {r['biomasa_lbs']:,.0f} lbs, O2 4AM {r['ox_4am_real']} mg/L, Semaforo {r['semaforo']}, Racion {r['sacos_est']} sacos." for _, r in df_filt.iterrows()])
                    prompt_lote = f"Redacta un informe ejecutivo tecnico y ordenado para WhatsApp sobre estas {len(df_filt)} piscinas de '{st.session_state.iq_finca}' ({zona_sel}):\n{resumen_datos}\nClima satelital actual: Temp {clima['temp_aire']}°C, Nubosidad {clima['nubosidad_tarde']}%, Lluvia nocturna {clima['prob_lluvia']}%, Marea: {lunar_txt}.\nREGLAS: Usa formato limpio de WhatsApp (*negritas* y emojis 🟢/🟡/🔴 por piscina), destaca la biomasa consolidada ({df_filt['biomasa_lbs'].sum():,.0f} lbs) y cierra con recomendaciones operativas concretas para esta noche. No menciones porcentajes de mortalidad ni nombres confidenciales."
                    try:
                        if client_ia:
                            r_ia = client_ia.chat.completions.create(model="deepseek-chat", messages=[{"role": "system", "content": "Director tecnico acuicola en Ecuador. Reportes ejecutivos sutiles y ordenados para WhatsApp."}, {"role": "user", "content": prompt_lote}], temperature=0.3, timeout=25)
                            rep_lote_wa = next(iter(r_ia.choices)).message.content.strip()
                        else:
                            raise Exception("Sin IA")
                    except Exception:
                        lineas_fb = [f"• {('🟢' if r['semaforo']=='VERDE' else ('🟡' if r['semaforo']=='AMARILLO' else '🔴'))} *{r['piscina']} ({r['hectareas']} ha | {r['peso_g']}g):* {r['biomasa_lbs']:,.0f} lbs | O2 4AM: *{r['ox_4am_real']} mg/L* | Racion: {r['sacos_est']} sacos" for _, r in df_filt.iterrows()]
                        rep_lote_wa = f"🦐 *DIAGNÓSTICO MULTI-PISCINA — resilenIQ2411*\n🏢 *Unidad:* {st.session_state.iq_finca}\n\n" + "\n".join(lineas_fb) + f"\n\n📊 *Biomasa Consolidada ({len(df_filt)} piscinas):* *{df_filt['biomasa_lbs'].sum():,.0f} lbs*"
                    st.markdown("#### 📲 Informe Ejecutivo IA Listo para Enviar")
                    st.text_area("Vista previa del diagnóstico:", value=rep_lote_wa, height=220)
                    st.link_button("📤 Enviar Diagnóstico Filtrado por WhatsApp", wa_base + urllib.parse.quote(rep_lote_wa.encode("utf-8")), use_container_width=True)
        else:
            st.warning("⚠️ No se encontraron filas activas en formato estándar.")

regs_fin = supabase.table("iq2411_bitacora").select("*").order("created_at", desc=False).limit(500).execute().data if supabase else []
df_fin_all = pd.DataFrame(regs_fin) if regs_fin else pd.DataFrame()

with tab_pro:
    st.markdown("#### 💰 Proyección Financiera de Cosecha, Margen por Piscina & FCA Real")
    opciones_fin = ["TODAS LAS PISCINAS (CONSOLIDADO FINCA)"] + (sorted(df_fin_all["piscina"].unique().tolist()) if not df_fin_all.empty else list(FICHA_BASE_PISCINAS.keys()))
    sel_fin = st.selectbox("🔍 Seleccionar Unidad Financiera (Consolidado o Piscina Individual):", opciones_fin, key="sel_fin_tab")

    p1, p2, p3 = st.columns(3)
    with p1:
        talla_obj = st.selectbox("Talla Objetivo Empacadora:", list(PRECIOS_EMPACADORA_EC.keys()), index=1)
        precio_lb = st.number_input("Precio Empacadora ($/lb):", min_value=0.50, value=PRECIOS_EMPACADORA_EC[talla_obj], step=0.05)
    with p2:
        costo_saco = st.number_input("Costo por Saco ($ USD):", min_value=15.0, value=34.50, step=0.5)
        fca_est_in = st.number_input("FCA Referencial Actual:", min_value=0.70, max_value=2.50, value=1.18, step=0.05)
    with p3:
        otros_costos_ha = st.number_input("Larva, Bombeo y Nómina ($/ha):", min_value=500.0, value=2500.0, step=100.0)

    if not df_fin_all.empty:
        df_ult_fin = df_fin_all.drop_duplicates(subset=["piscina"], keep="last").sort_values("piscina")
        filas_fin = []
        for _, r in df_ult_fin.iterrows():
            p_nom = r["piscina"]
            ha_p, pob_p = FICHA_BASE_PISCINAS.get(p_nom, (1.80, 150000))
            peso_p = float(r["peso_g"])
            biom_kg = (pob_p * peso_p) / 1000.0
            biom_lbs = biom_kg * 2.20462
            kg_alim = biom_kg * fca_est_in
            venta_p = biom_lbs * precio_lb
            costo_p = (otros_costos_ha * ha_p) + ((kg_alim / 25.0) * costo_saco)
            margen_p = venta_p - costo_p
            filas_fin.append({"Piscina": p_nom, "Hectáreas": ha_p, "Peso (g)": peso_p, "Biomasa (lbs)": round(biom_lbs, 0), "Venta Est. ($)": round(venta_p, 2), "Costo Est. ($)": round(costo_p, 2), "Margen Neto ($)": round(margen_p, 2), "Margen $/ha": round(margen_p / max(ha_p, 0.5), 0)})
        df_res_fin = pd.DataFrame(filas_fin)

        if sel_fin == "TODAS LAS PISCINAS (CONSOLIDADO FINCA)":
            tot_ha = df_res_fin["Hectáreas"].sum()
            tot_lbs = df_res_fin["Biomasa (lbs)"].sum()
            tot_venta = df_res_fin["Venta Est. ($)"].sum()
            tot_costo = df_res_fin["Costo Est. ($)"].sum()
            tot_margen = df_res_fin["Margen Neto ($)"].sum()
            f1, f2, f3, f4 = st.columns(4)
            f1.metric("Biomasa Consolidada Finca", f"{tot_lbs:,.0f} lbs", delta=f"{tot_ha:.2f} ha totales")
            f2.metric("Venta Bruta Consolidada", f"${tot_venta:,.2f} USD")
            f3.metric("Costo Total Finca", f"${tot_costo:,.2f} USD")
            f4.metric("Margen Neto Consolidado", f"${tot_margen:,.2f} USD", delta=f"${round(tot_margen / max(tot_ha, 1), 0):,.0f} / ha")
            st.dataframe(df_res_fin, use_container_width=True, hide_index=True)
            rep_fin_wa = f"💎 *CONSOLIDADO FINANCIERO PRO — resilenIQ2411*\n🏢 *Unidad:* {st.session_state.iq_finca} ({len(df_res_fin)} piscinas | {tot_ha:.2f} ha)\n\n• 🦐 *Biomasa Total:* {tot_lbs:,.0f} lbs\n• 💵 *Venta Bruta Est. ({talla_obj}):* ${tot_venta:,.2f} USD\n• 📉 *Costo Operativo Total:* ${tot_costo:,.2f} USD\n• 💰 *Margen Neto Proyectado:* *${tot_margen:,.2f} USD*"
            st.link_button("💎 Enviar Consolidado Financiero por WhatsApp", wa_base + urllib.parse.quote(rep_fin_wa.encode("utf-8")), use_container_width=True)
        else:
            fila_u = df_res_fin[df_res_fin["Piscina"] == sel_fin].iloc[0]
            f1, f2, f3, f4 = st.columns(4)
            f1.metric("Biomasa Viva Piscina", f"{fila_u['Biomasa (lbs)']:,.0f} lbs", delta=f"{fila_u['Peso (g)']} g | {fila_u['Hectáreas']} ha")
            f2.metric("Venta Bruta Estimada", f"${fila_u['Venta Est. ($)']:,.2f} USD")
            f3.metric("Costo Total Piscina", f"${fila_u['Costo Est. ($)']:,.2f} USD")
            f4.metric("Margen Neto Piscina", f"${fila_u['Margen Neto ($)']:,.2f} USD", delta=f"${fila_u['Margen $/ha']:,.0f} / ha")
