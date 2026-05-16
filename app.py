import streamlit as st
import pandas as pd
import datetime

# ==========================================
# CONFIGURACIÓN DE LA PÁGINA & UX
# ==========================================
st.set_page_config(page_title="Sustento de Auditoría TI", page_icon="🛡️", layout="wide")

st.markdown("""
    <style>
    .main-title { font-size:32px; font-weight:bold; color: #1E3A8A; margin-bottom:20px; }
    .section-card { background-color: #F3F4F6; padding: 20px; border-radius: 10px; margin-bottom: 15px; }
    .badge-normal { background-color: #3B82F6; color: white; padding: 4px 8px; border-radius: 5px; font-size: 12px; }
    .badge-estandar { background-color: #10B981; color: white; padding: 4px 8px; border-radius: 5px; font-size: 12px; }
    .badge-emergencia { background-color: #EF4444; color: white; padding: 4px 8px; border-radius: 5px; font-size: 12px; }
    </style>
""", unsafe_allow_html=True)

# ==========================================
# CONSTANTES Y CONFIGURACIONES
# ==========================================
DRIVE_ROOT_FOLDER_ID = "1jWjesEgc1N2AGrpv6Te5qwyWOklxWdzT"
URL_CARPETA_RAIZ = f"https://drive.google.com/drive/folders/{DRIVE_ROOT_FOLDER_ID}"

# Universo de los 11 documentos
UNIVERSO_DOCUMENTOS = {
    f"DOC-{str(i).zfill(2)}": {"nombre": f"Documento de Sustento {i}", "validacion": "imagen_fecha" if i in [4,5] else "texto_conforme" if i in [1,6,8] else "manual"}
    for i in range(1, 12)
}

# ==========================================
# ESTADO DE LA SESIÓN (MOCK DB)
# ==========================================
if 'roles_db' not in st.session_state:
    st.session_state.roles_db = {"analista@empresa.com": "Analista de TI", "jefe@empresa.com": "Jefe de TI"}

if 'tickets_db' not in st.session_state:
    st.session_state.tickets_db = pd.DataFrame([
        {"id": "SYS-101", "titulo": "Actualización Servidor", "tipo_ticket": "Incidente", "tipo_cambio": "Normal", "estado_auditoria": "Pendiente Carga"},
        {"id": "SYS-102", "titulo": "Pase a Producción ERP", "tipo_ticket": "Solicitud", "tipo_cambio": "Estandar", "estado_auditoria": "Pendiente Carga"},
        {"id": "SYS-103", "titulo": "Caída de Base de Datos", "tipo_ticket": "Incidente", "tipo_cambio": "Emergencia", "estado_auditoria": "Pendiente Carga"},
    ])

if 'sustentos_enviados' not in st.session_state:
    st.session_state.sustentos_enviados = {}

# ==========================================
# LÓGICA DE NEGOCIO
# ==========================================
def obtener_documentos_requeridos(tipo_cambio):
    """Retorna la lista de documentos según la nueva regla (Normal=11, Estandar=6, Emergencia=10)"""
    tc = tipo_cambio.lower()
    if tc == "normal":
        return [f"DOC-{str(i).zfill(2)}" for i in range(1, 12)]
    elif tc == "estandar":
        return [f"DOC-{str(i).zfill(2)}" for i in range(1, 7)]
    elif tc == "emergencia":
        return [f"DOC-{str(i).zfill(2)}" for i in range(1, 11)]
    return []

def simular_envio_correo(destinatario, asunto, cuerpo):
    """Simulador de notificaciones SMTP / Gmail API"""
    st.toast(f"📧 Correo enviado a {destinatario}: {asunto}", icon="✉️")

def procesar_archivo_complejo(file, tipo_validacion):
    """
    Placeholder para el futuro motor de extracción y OCR.
    Aquí entrará la lógica de python-docx / pdf2image + Google Cloud Vision.
    """
    if not file: return None, None
    nombre = file.name.lower()
    
    if tipo_validacion == "imagen_fecha":
        # Simulamos que falló si el usuario "recortó" mal la imagen y la llamó "recorte"
        if "recorte" in nombre:
            return "Warning", "⚠️ Posible recorte: No se detecta fecha/hora del sistema en las imágenes del documento."
        return "Éxito", "Fecha y hora del sistema detectada correctamente en las capturas del documento."
    
    elif tipo_validacion == "texto_conforme":
        return "Éxito", "Palabra de conformidad validada."
        
    return "Manual", "Revisión manual."

# ==========================================
# INTERFAZ (UI)
# ==========================================
st.sidebar.title("Auditoría TI Portal")
correo_usuario = st.sidebar.text_input("Ingreso con Google (Simulado)", value="analista@empresa.com")
rol_usuario = st.session_state.roles_db.get(correo_usuario, "Invitado")
st.sidebar.success(f"Rol: **{rol_usuario}**")

opciones = ["🏠 Dashboard"]
if rol_usuario == "Analista de TI": opciones.append("📤 Cargar Sustentos")
elif rol_usuario == "Jefe de TI": opciones.append("🔍 Revisión Jefatura")
menu = st.sidebar.radio("Navegación", opciones)

if menu == "🏠 Dashboard":
    st.markdown('<div class="main-title">Estado General</div>', unsafe_allow_html=True)
    df_mostrar = st.session_state.tickets_db.copy()
    for tid, datos in st.session_state.sustentos_enviados.items():
        df_mostrar.loc[df_mostrar['id'] == tid, 'estado_auditoria'] = datos['estado']
    st.dataframe(df_mostrar, use_container_width=True)

elif menu == "📤 Cargar Sustentos":
    st.markdown('<div class="main-title">Carga de Evidencias (Analista)</div>', unsafe_allow_html=True)
    ticket_id = st.selectbox("Seleccione el ticket:", st.session_state.tickets_db['id'].tolist())
    info = st.session_state.tickets_db[st.session_state.tickets_db['id'] == ticket_id].iloc[0]
    
    clase_badge = info['tipo_cambio'].lower()
    st.markdown(f"""
    <div class="section-card">
        <h4>{info['id']}: {info['titulo']}</h4>
        <p><b>Ticket:</b> {info['tipo_ticket']} | <b>Cambio:</b> <span class="badge-{clase_badge}">{info['tipo_cambio']}</span></p>
    </div>
    """, unsafe_allow_html=True)
    
    docs_req = obtener_documentos_requeridos(info['tipo_cambio'])
    st.info(f"📁 **Directorio Raíz Asociado:** [Ver en Google Drive]({URL_CARPETA_RAIZ})")
    st.write(f"Se requieren **{len(docs_req)} documentos** para un cambio {info['tipo_cambio']}.")
    
    archivos_cargados = {}
    warnings_detectados = {}
    
    with st.form("carga_docs"):
        for cod_doc in docs_req:
            col1, col2 = st.columns([1.5, 2.5])
            with col1:
                archivo = st.file_uploader(f"{cod_doc}", key=cod_doc)
                if archivo: archivos_cargados[cod_doc] = f"{ticket_id}_{cod_doc}_{archivo.name}"
            with col2:
                if archivo:
                    status, msg = procesar_archivo_complejo(archivo, UNIVERSO_DOCUMENTOS[cod_doc]['validacion'])
                    warnings_detectados[cod_doc] = {"status": status, "msg": msg}
                    if status == "Éxito": st.success(msg)
                    elif status == "Warning": st.warning(msg)
                    else: st.info(msg)
            st.markdown("---")
            
        if st.form_submit_button("Enviar a Jefatura"):
            if len(archivos_cargados) < len(docs_req):
                st.error("Faltan documentos por adjuntar.")
            else:
                st.session_state.sustentos_enviados[ticket_id] = {
                    "archivos": archivos_cargados, "warnings": warnings_detectados, "estado": "En Revisión", "analista": correo_usuario
                }
                # Simular API de Drive y Correo
                simular_envio_correo("jefe@empresa.com", f"Nuevo sustento a revisar: {ticket_id}", "Favor revisar la plataforma.")
                st.success("Archivos preparados. Carpeta generada en Drive y notificación enviada al Jefe.")

elif menu == "🔍 Revisión Jefatura":
    st.markdown('<div class="main-title">Aprobación (Jefe de TI)</div>', unsafe_allow_html=True)
    pendientes = [t for t, d in st.session_state.sustentos_enviados.items() if d['estado'] == "En Revisión"]
    
    if not pendientes:
        st.info("No hay tickets pendientes.")
    else:
        tid = st.selectbox("Ticket a revisar:", pendientes)
        datos = st.session_state.sustentos_enviados[tid]
        
        st.write(f"**Analista:** {datos['analista']}")
        for cod, warn in datos['warnings'].items():
            if warn['status'] == "Warning":
                st.error(f"🚨 Alerta en {cod}: {warn['msg']}")
            elif warn['status'] == "Éxito":
                st.success(f"✅ {cod}: Validación automática OK.")
                
        col1, col2 = st.columns(2)
        if col1.button("✅ Aprobar Ticket", use_container_width=True):
            st.session_state.sustentos_enviados[tid]['estado'] = "Aprobado"
            simular_envio_correo(datos['analista'], f"Sustento APROBADO: {tid}", "El jefe ha dado conformidad.")
            st.experimental_rerun()
        if col2.button("❌ Rechazar Ticket", use_container_width=True):
            st.session_state.sustentos_enviados[tid]['estado'] = "Rechazado"
            simular_envio_correo(datos['analista'], f"Sustento RECHAZADO: {tid}", "Requiere correcciones.")
            st.experimental_rerun()