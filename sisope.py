import streamlit as st
import pdfplumber
import re
import sqlite3
import pandas as pd
from datetime import datetime

# ==========================================
# 1. CONFIGURACIÓN DE BASE DE DATOS (SQLite)
# ==========================================
def init_db():
    conn = sqlite3.connect('workflow.db')
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS solicitudes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT,
            analista TEXT,
            remitente_conforme TEXT,
            estado TEXT
        )
    ''')
    conn.commit()
    conn.close()

def insertar_solicitud(analista, remitente):
    conn = sqlite3.connect('workflow.db')
    c = conn.cursor()
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute('INSERT INTO solicitudes (fecha, analista, remitente_conforme, estado) VALUES (?, ?, ?, ?)', 
              (fecha, analista, remitente, 'Pendiente'))
    conn.commit()
    conn.close()

def actualizar_estado(id_solicitud, nuevo_estado):
    conn = sqlite3.connect('workflow.db')
    c = conn.cursor()
    c.execute('UPDATE solicitudes SET estado = ? WHERE id = ?', (nuevo_estado, id_solicitud))
    conn.commit()
    conn.close()

def obtener_solicitudes():
    conn = sqlite3.connect('workflow.db')
    df = pd.read_sql_query("SELECT * FROM solicitudes", conn)
    conn.close()
    return df

# ==========================================
# 2. LÓGICA DE EXTRACCIÓN DEL PDF
# ==========================================
def analizar_pdf(archivo_pdf):
    texto_completo = ""
    with pdfplumber.open(archivo_pdf) as pdf:
        for pagina in pdf.pages:
            texto_completo += pagina.extract_text() + "\n"
    
    # Buscar la palabra "conforme" (ignorando mayúsculas/minúsculas)
    tiene_conforme = bool(re.search(r'(?i)\bconforme\b', texto_completo))
    
    # Buscar el remitente (Busca "De:" o "From:")
    # Nota: Esta regex puede ajustarse según el formato exacto del cliente de correo
    remitente_match = re.search(r'(?i)(?:De|From):\s*([^\n]+)', texto_completo)
    remitente = remitente_match.group(1).strip() if remitente_match else "Desconocido"
    
    return tiene_conforme, remitente

# ==========================================
# 3. INTERFAZ CON STREAMLIT
# ==========================================
st.set_page_config(page_title="Workflow de Pases a Producción", layout="wide")
init_db()

st.title("🚀 Gestión de Pases a Producción")

# Simulador de Login / Roles
rol = st.sidebar.selectbox("Selecciona tu rol:", ["Analista", "Jefatura"])

if rol == "Analista":
    st.header("Portal del Analista")
    nombre_analista = st.text_input("Nombre del Analista:")
    
    archivo_subido = st.file_uploader("Sube el sustento en PDF (Correo de conformidad)", type="pdf")
    
    if archivo_subido is not None and nombre_analista:
        st.info("Analizando documento...")
        tiene_conforme, remitente = analizar_pdf(archivo_subido)
        
        if tiene_conforme:
            st.success(f"✅ Se encontró la conformidad. Remitente detectado: **{remitente}**")
            if st.button("Enviar solicitud a Jefatura"):
                insertar_solicitud(nombre_analista, remitente)
                st.balloons()
                st.success("¡Solicitud enviada correctamente!")
        else:
            st.error("❌ No se encontró la palabra 'conforme' en el documento. Por favor, revisa el PDF.")

elif rol == "Jefatura":
    st.header("Portal de Jefatura - Aprobaciones")
    
    df_solicitudes = obtener_solicitudes()
    
    if df_solicitudes.empty:
        st.write("No hay solicitudes registradas.")
    else:
        # Filtrar solo pendientes
        pendientes = df_solicitudes[df_solicitudes['estado'] == 'Pendiente']
        
        if pendientes.empty:
            st.success("🎉 No tienes solicitudes pendientes por aprobar.")
        else:
            st.write("### Solicitudes Pendientes")
            for index, row in pendientes.iterrows():
                with st.expander(f"Solicitud #{row['id']} - {row['analista']} ({row['fecha']})"):
                    st.write(f"**Analista:** {row['analista']}")
                    st.write(f"**Remitente que dio conformidad:** {row['remitente_conforme']}")
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button("✅ Aprobar Pase", key=f"aprobar_{row['id']}"):
                            actualizar_estado(row['id'], 'Aprobado')
                            st.rerun()
                    with col2:
                        if st.button("❌ Rechazar", key=f"rechazar_{row['id']}"):
                            actualizar_estado(row['id'], 'Rechazado')
                            st.rerun()
        
        st.divider()
        st.write("### Historial Completo")
        st.dataframe(df_solicitudes, use_container_width=True)