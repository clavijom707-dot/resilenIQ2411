import streamlit as st
import requests, datetime, math, hashlib, urllib.parse, base64, json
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

for k, v in [("iq_logged", False), ("iq_cedula", None), ("iq_finca", "Camaronera Demo"), ("iq_zona", "La Libertad / Santa Elena / Chanduy"), ("iq_plan", "PRO")]:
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
    fallback = f"*REPORTE OPERATIVO resilenIQ2411*\nFinca: {finca} | {piscina} ({datos['hectareas']} ha)\nBiomasa: *{res['biomasa_lbs']:,.0f} lbs* ({datos['poblacion']:,} animales a {datos['peso_g']}g)\nSemaforo: *{res['semaforo']}*\nOxigeno proy. 4AM: *{res['ox_madrugada']} mg/L*\nRacion sugerida: *{res['sacos_sugeridos']} sacos* (Ahorro: {res['sacos_ahorrados']} sacos)\n{res['orden']}"
    if not client_ia:
        return fallback
    prompt = f"Redacta un informe ejecutivo breve (maximo 110 palabras) para el dueño/gerente de la camaronera '{finca}' ({zona}), {piscina} ({datos['hectareas']} ha). Poblacion: {datos['poblacion']:,} animales, Peso: {datos['peso_g']}g, Biomasa: {res['biomasa_lbs']:,.0f} lbs. Alimento tabla: {datos['alim_tabla_kg']} kg, Consumo tolva: {datos['cons_tolva_kg']} kg. Oxigeno 4PM: {datos['oxigeno_tarde']} mg/L -> Proy. 4AM: {res['ox_madrugada']} mg/L. Clima: Nubosidad {clima['nubosidad_tarde']}%, Lluvia nocturna {clima['prob_lluvia']}%, Marea: {lunar_txt}. Semaforo: {res['semaforo']}. REGLA: No menciones porcentajes de mortalidad ni formulas internas. Usa formato limpio de WhatsApp (*texto*) y cierra con la orden operativa."
    try:
        r = client_ia.chat.completions.create(model="deepseek-chat", messages=[{"role": "system", "content": "Director tecnico acuicola en Ecuador. Reportes ejecutivos claros para WhatsApp."}, {"role": "user", "content": prompt}], temperature=0.3, timeout=25)
        return next(iter(r.choices)).message.content.strip()
    except Exception:
        return fallback
with st.sidebar:
    st.markdown("### 🦐 resilenIQ2411")
    st.write(f"🏢 **{st.session_state.iq_finca}**")
    st.caption(f"Plan Activo: **{st.session_state.iq_plan}**")
    zona_default = st.session_state.iq_zona if st.session_state.iq_zona in ZONAS_CAMARONERAS_EC else list(ZONAS_CAMARONERAS_EC.keys())[0]
    zona_sel = st.selectbox("Ubicación / Zona:", list(ZONAS_CAMARONERAS_EC.keys()), index=list(ZONAS_CAMARONERAS_EC.keys()).index(zona_default))
    lat, lon = ZONAS_CAMARONERAS_EC[zona_sel]
    clima = obtener_clima_satelital(lat, lon)
    lunar_txt, es_aguaje = fase_lunar_aguaje()

    st.info(f"🛰️ **Clima Satelital ({zona_sel.split('(')[0].strip()}):**\n* Temp. Aire: **{clima['temp_aire']}°C**\n* Nubosidad Tarde: **{clima['nubosidad_tarde']}%**\n* Lluvia Nocturna: **{clima['prob_lluvia']}%**\n* Marea: **{lunar_txt}**")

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
                        "fecha_vencimiento": (ahora_ec() + datetime.timedelta(days=30)).isoformat()
                    }).execute()
                    st.success("✅ Finca activada por 30 días.")
    else:
        modo_admin = False

    if st.button("Cerrar Sesión"):
        st.session_state.iq_logged = False
        st.rerun()

st.markdown('<p class="big-title">🦐 resilenIQ2411</p><p class="sub-title">Copiloto Predictivo de Oxígeno, Tolvas y Cosecha (100% IA)</p>', unsafe_allow_html=True)
st.markdown(f"<div class='sello-tiempo'>🕒 Hora Ecuador: {ahora_ec().strftime('%d/%m/%Y - %H:%M')} | 📍 {st.session_state.iq_finca}</div>", unsafe_allow_html=True)

tab_cliente, tab_pro, tab_hist = st.tabs(["🚦 Semáforo & Tolva Diaria", "💰 Proyección Cosecha & Utilidad ($)", "📊 Bitácora Guardada"])

with tab_cliente:
    st.markdown("#### 📸 Subir Foto de Bitácora / Excel (Opcional) o Ingresar Datos")
    foto_hoja = st.file_uploader("Sube la foto de la hoja de producción para archivarla y analizarla:", type=["png", "jpg", "jpeg"])
    if foto_hoja:
        st.image(foto_hoja, caption="Hoja de producción cargada", width=360)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        piscina_id = st.text_input("Piscina:", value="Piscina 01")
        hectareas = st.number_input("Hectáreas (ha):", min_value=0.1, value=1.8, step=0.1)
    with c2:
        poblacion = st.number_input("Población Actual (animales):", min_value=1000, value=230000, step=5000)
        peso_g = st.number_input("Peso Promedio (gramos):", min_value=0.1, value=6.77, step=0.1)
    with c3:
        alim_tabla_kg = st.number_input("Alimento Tabla (kg/día):", min_value=0.0, value=182.0, step=5.0)
        cons_tolva_kg = st.number_input("Consumo Tolva + Voleo (kg):", min_value=0.0, value=0.0, step=5.0)
    with c4:
        oxigeno_tarde = st.number_input("Oxígeno 4:00 p.m. (mg/L):", min_value=1.0, max_value=12.0, value=5.2, step=0.1)
        temp_agua = st.number_input("Temperatura Agua (°C):", min_value=20.0, max_value=36.0, value=28.0, step=0.2)

    aireadores_ha = st.slider("Aireadores por hectárea:", min_value=0.0, max_value=10.0, value=2.0, step=0.5)

    if st.button("⚡ Ejecutar Diagnóstico, Guardar & Generar Informe IA", use_container_width=True):
        datos_in = {"hectareas": hectareas, "poblacion": poblacion, "peso_g": peso_g, "oxigeno_tarde": oxigeno_tarde, "temp_agua": temp_agua, "alim_tabla_kg": alim_tabla_kg, "cons_tolva_kg": cons_tolva_kg, "aireadores_ha": aireadores_ha}
        res = motor_caja_negra_camaron(datos_in, clima, es_aguaje)
        ahorro_usd = round(res["sacos_ahorrados"] * 34.5, 2)

        if supabase:
            try:
                supabase.table("iq2411_bitacora").insert({
                    "owner_cedula": st.session_state.iq_cedula, "nombre_finca": st.session_state.iq_finca,
                    "piscina": piscina_id.strip(), "fecha_ec": ahora_ec().date().isoformat(),
                    "peso_g": peso_g, "oxigeno_tarde": oxigeno_tarde, "oxigeno_madrugada_est": res["ox_madrugada"],
                    "temp_agua": temp_agua, "bandejas_pct": res["pct_consumo"], "sacos_sugeridos": res["sacos_sugeridos"],
                    "sacos_ahorrados": res["sacos_ahorrados"], "ahorro_usd": ahorro_usd,
                    "semaforo": res["semaforo"], "orden_operativa": res["orden"], "riesgo_mortalidad_privado": res["riesgo_mort_privado"]
                }).execute()
            except Exception:
                pass

        color_hex = "#00ff87" if res["semaforo"] == "VERDE" else ("#ffd166" if res["semaforo"] == "AMARILLO" else "#ff4757")
        icono_sem = "🟢" if res["semaforo"] == "VERDE" else ("🟡" if res["semaforo"] == "AMARILLO" else "🔴")
        st.markdown(f"<div style='background-color:#162232; border:2px solid {color_hex}; border-radius:12px; padding:20px; margin-top:15px;'><h2 style='color:{color_hex}; margin-top:0;'>{icono_sem} SEMÁFORO {res['semaforo']} — {piscina_id}</h2><p style='font-size:1.15rem; font-weight:bold;'>{res['orden']}</p></div>", unsafe_allow_html=True)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Oxígeno Proyectado 4:00 a.m.", f"{res['ox_madrugada']} mg/L", delta=f"{round(res['ox_madrugada'] - oxigeno_tarde, 2)} mg/L")
        m2.metric("Ración Sugerida Hoy", f"{res['sacos_sugeridos']} sacos", delta=f"-{res['sacos_ahorrados']} sacos ahorro" if res["sacos_ahorrados"] > 0 else "Ración completa")
        m3.metric("Biomasa Viva Estimada", f"{res['biomasa_lbs']:,.0f} lbs")
        m4.metric("Ahorro Balanceado Hoy", f"${ahorro_usd} USD")

        if modo_admin:
            st.warning(f"🔐 **MOTOR PRIVADO ADMIN (Oculto al cliente):** Índice de Riesgo de Mortalidad a 48h = **{res['riesgo_mort_privado']}%** | Biomasa = {res['biomasa_kg']} kg.")

        with st.spinner("🧠 Redactando informe ejecutivo técnico para gerencia..."):
            informe_wa = generar_informe_gerencial_ia(st.session_state.iq_finca, zona_sel, piscina_id, datos_in, clima, lunar_txt, res)
            st.markdown("#### 📲 Informe Ejecutivo Listo para Gerencia (WhatsApp)")
            st.text_area("Vista previa del reporte:", value=informe_wa, height=170)
            url_wa = "https://wa." + "me/?text=" + urllib.parse.quote(informe_wa)
            st.link_button("📤 Enviar Informe Ejecutivo por WhatsApp al Dueño / Gerente", url_wa, use_container_width=True)

with tab_pro:
    if st.session_state.iq_plan != "PRO" and st.session_state.iq_cedula != CEDULA_ADMIN:
        st.info("💎 Este módulo financiero está disponible en el **Plan Gerencial Pro**.")
    else:
        st.markdown("#### 💰 Proyección Financiera de Cosecha & FCA Real")
        p1, p2, p3 = st.columns(3)
        with p1:
            talla_obj = st.selectbox("Talla Objetivo de Cosecha:", list(PRECIOS_EMPACADORA_EC.keys()), index=0)
            precio_lb = st.number_input("Precio Empacadora ($/lb):", min_value=0.50, value=PRECIOS_EMPACADORA_EC[talla_obj], step=0.05)
        with p2:
            kg_acumulados = st.number_input("Alimento Consumido Acumulado (kg):", min_value=1.0, value=1426.0, step=10.0)
            costo_saco = st.number_input("Costo Promedio por Saco ($ USD):", min_value=15.0, value=34.50, step=0.5)
        with p3:
            otros_costos_ha = st.number_input("Larva, Bombeo y Nómina ($/ha):", min_value=500.0, value=2500.0, step=100.0)

        biomasa_actual_lbs = ((poblacion * peso_g) / 1000.0) * 2.20462
        fca_real = round(kg_acumulados / max(biomasa_actual_lbs / 2.20462, 1.0), 2)
        ingreso_bruto = biomasa_actual_lbs * precio_lb
        costo_operativo_tot = (otros_costos_ha * hectareas) + ((kg_acumulados / 25.0) * costo_saco)
        utilidad_neta = ingreso_bruto - costo_operativo_tot

        f1, f2, f3, f4 = st.columns(4)
        f1.metric("FCA Real Actual", f"{fca_real}", delta="Óptimo (< 1.35)" if fca_real <= 1.35 else "Alto", delta_color="inverse")
        f2.metric("Venta Bruta Estimada", f"${ingreso_bruto:,.2f} USD")
        f3.metric("Costo Total Corrida", f"${costo_operativo_tot:,.2f} USD")
        f4.metric("Utilidad Neta Proyectada", f"${utilidad_neta:,.2f} USD", delta=f"${round(utilidad_neta / max(hectareas, 0.5), 0):,.0f} / ha")

with tab_hist:
    st.markdown("#### 📊 Historial de Operaciones & Ahorro Acumulado")
    if supabase:
        q = supabase.table("iq2411_bitacora").select("*").order("created_at", desc=True).limit(50)
        if st.session_state.iq_cedula != CEDULA_ADMIN:
            q = q.eq("owner_cedula", st.session_state.iq_cedula)
        regs = q.execute().data or list()
        if regs:
            df = pd.DataFrame(regs)
            ahorro_tot = round(df["ahorro_usd"].sum(), 2)
            st.success(f"💵 **Ahorro Total Acumulado en Balanceado:** **${ahorro_tot:,.2f} USD** en {len(df)} registros.")
            cols_ver = ["fecha_ec", "nombre_finca", "piscina", "peso_g", "oxigeno_tarde", "oxigeno_madrugada_est", "sacos_sugeridos", "ahorro_usd", "semaforo"]
            if modo_admin:
                cols_ver.append("riesgo_mortalidad_privado")
            st.dataframe(df[cols_ver], use_container_width=True, hide_index=True)
                                    st.info("Aún no hay registros guardados. Ejecuta tu primer diagnóstico en la pestaña 1.")


