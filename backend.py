import streamlit as st
import pandas as pd
import fitz  # PyMuPDF
import os
import re
from datetime import datetime
from io import BytesIO
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload, MediaIoBaseDownload

ADMIN_PASSWORD = "admin2026"
DATA_FILE = "datos_minedu.parquet"
SCOPES = ["https://googleapis.com"]

def aplicar_estilos():
    st.markdown("""
    <style>
        .stApp { background-color: #F4F6F9; }
        [data-testid="stSidebar"] { background-color: #0F172A; color: white; }
        [data-testid="stSidebar"] label, [data-testid="stSidebar"] p, 
        [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, 
        [data-testid="stSidebar"] h3 { color: #F8FAFC !important; }
        
        .kpi-card {
            background: rgba(255, 255, 255, 0.95);
            border-radius: 16px;
            padding: 20px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
            border: 1px solid #E2E8F0;
            transition: transform 0.25s ease, box-shadow 0.25s ease;
            display: flex;
            align-items: center;
            gap: 16px;
        }
        .kpi-card:hover {
            transform: translateY(-4px);
            box-shadow: 0 10px 25px rgba(15, 23, 42, 0.12);
        }
        .kpi-icon {
            width: 54px; height: 54px; border-radius: 12px;
            display: flex; align-items: center; justify-content: center;
            font-size: 26px;
        }
        .kpi-title { font-size: 13px; color: #64748B; font-weight: 600; margin-bottom: 2px; text-transform: uppercase; }
        .kpi-value { font-size: 26px; font-weight: 800; color: #0F172A; line-height: 1.1; }
        .kpi-sub { font-size: 12px; color: #10B981; font-weight: 600; margin-top: 4px; }
        
        .hero-banner {
            background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
            padding: 24px 30px;
            border-radius: 16px;
            color: white;
            margin-bottom: 24px;
            border-left: 6px solid #D91023;
            box-shadow: 0 6px 20px rgba(15, 23, 42, 0.15);
        }
    </style>
    """, unsafe_allow_html=True)

def _conectar_drive():
    """Conecta a Google Drive si los secretos están configurados en Streamlit Cloud."""
    if "gcp_service_account" not in st.secrets or "drive_folder_id" not in st.secrets:
        return None, None
    creds = service_account.Credentials.from_service_account_info(
        st.secrets["gcp_service_account"], scopes=SCOPES
    )
    service = build("drive", "v3", credentials=creds)
    return service, st.secrets["drive_folder_id"]

@st.cache_data(ttl=300, show_spinner=False)
def cargar_base_datos():
    """Lee la base de datos desde Google Drive (con caché de 5 min) o desde local."""
    service, folder_id = _conectar_drive()
    if service and folder_id:
        query = f"name='{DATA_FILE}' and '{folder_id}' in parents and trashed=false"
        res = service.files().list(q=query, fields="files(id)").execute()
        files = res.get("files", [])
        if files:
            request = service.files().get_media(fileId=files[0]["id"])
            buffer = BytesIO()
            downloader = MediaIoBaseDownload(buffer, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()
            buffer.seek(0)
            return pd.read_parquet(buffer)
            
    if os.path.exists(DATA_FILE):
        return pd.read_parquet(DATA_FILE)
    return pd.DataFrame()

def guardar_base_datos(df):
    """Guarda el archivo consolidado en Google Drive y limpia la caché."""
    service, folder_id = _conectar_drive()
    if service and folder_id:
        buffer = BytesIO()
        df.to_parquet(buffer, index=False)
        buffer.seek(0)
        media = MediaIoBaseUpload(buffer, mimetype="application/octet-stream", resumable=True)
        
        query = f"name='{DATA_FILE}' and '{folder_id}' in parents and trashed=false"
        res = service.files().list(q=query, fields="files(id)").execute()
        files = res.get("files", [])
        
        if files:
            service.files().update(fileId=files[0]["id"], media_body=media).execute()
        else:
            metadata = {"name": DATA_FILE, "parents": [folder_id]}
            service.files().create(body=metadata, media_body=media).execute()
    else:
        df.to_parquet(DATA_FILE, index=False)
        
    st.cache_data.clear()

def extraer_datos_pdf(uploaded_file):
    registros = []
    doc = fitz.open(stream=uploaded_file.read(), filetype="pdf")
    
    for page in doc:
        words = page.get_text("words")
        if not words:
            continue
            
        words.sort(key=lambda w: (w[1], w[0]))
        filas = []
        fila_actual = []
        y_ref = None
        
        for w in words:
            if y_ref is None or abs(w[1] - y_ref) <= 5.0:
                fila_actual.append(w)
                if y_ref is None:
                    y_ref = w[1]
            else:
                filas.append(fila_actual)
                fila_actual = [w]
                y_ref = w[1]
        if fila_actual:
            filas.append(fila_actual)
            
        for fila in filas:
            fila.sort(key=lambda w: w[0])
            idx_dni = -1
            for i, w in enumerate(fila):
                if len(w[4]) in (8, 9) and w[4].isdigit():
                    idx_dni = i
                    break
                    
            if idx_dni == -1 or len(fila) < idx_dni + 5:
                continue
                
            dni = fila[idx_dni][4]
            x_dni = fila[idx_dni][0]
            
            palabras_antes = fila[:idx_dni]
            region = " ".join([w[4] for w in palabras_antes if w[0] < (x_dni * 0.52)])
            ugel = " ".join([w[4] for w in palabras_antes if w[0] >= (x_dni * 0.52)])
            if not region and palabras_antes:
                region = palabras_antes[0][4]
                ugel = " ".join([w[4] for w in palabras_antes[1:]])
                
            despues = [w[4] for w in fila[idx_dni + 1:]]
            
            idx_grupo = -1
            for j, txt in enumerate(despues):
                if txt in ("EBR", "EBA", "EBE"):
                    idx_grupo = j
                    break
                    
            if idx_grupo == -1:
                continue
                
            nombre_completo = " ".join(despues[:idx_grupo])
            resto = despues[idx_grupo:]
            
            idx_escala = -1
            for k, txt in enumerate(resto):
                if txt in ("2", "3", "4", "5", "6", "7", "8"):
                    idx_escala = k
                    break
                    
            if idx_escala == -1 or len(resto) < idx_escala + 4:
                continue
                
            grupo = " ".join(resto[:idx_escala])
            escala = resto[idx_escala]
            
            try:
                p_min = float(resto[idx_escala + 1])
            except:
                p_min = 0.0
                
            val_obt = resto[idx_escala + 2]
            try:
                p_obt = float(val_obt) if val_obt != "-" else None
            except:
                p_obt = None
                
            cond_raw = " ".join(resto[idx_escala + 3:]).upper()
            
            if "NO SUPER" in cond_raw:
                condicion = "NO SUPERÓ PUNTAJE MÍNIMO"
            elif "SUPER" in cond_raw:
                condicion = "SUPERÓ PUNTAJE MÍNIMO"
            elif "ASISTI" in cond_raw:
                condicion = "NO ASISTIÓ"
            elif "ANULADO" in cond_raw:
                condicion = "ANULADO POR INCUMPLIMIENTO"
            else:
                condicion = cond_raw.strip()
            
            registros.append({
                "REGIÓN": region.strip(),
                "DRE_UGEL": ugel.strip(),
                "DNI": dni,
                "NOMBRE_COMPLETO": nombre_completo.strip(),
                "GRUPO_INSCRIPCION": grupo.strip(),
                "ESCALA": f"Escala {escala}",
                "PUNTAJE_MINIMO": p_min,
                "PUNTAJE_OBTENIDO": p_obt,
                "CONDICION": condicion,
                "ARCHIVO_ORIGEN": uploaded_file.name,
                "FECHA_CARGA": datetime.now().strftime("%d/%m/%Y %H:%M")
            })
            
    return pd.DataFrame(registros)

def exportar_excel(df):
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Resultados')
    return output.getvalue()
