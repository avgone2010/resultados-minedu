import streamlit as st
import pandas as pd
from backend import (
    ADMIN_PASSWORD,
    extraer_datos_pdf,
    cargar_base_datos,
    guardar_base_datos
)

def mostrar_panel_admin():
    st.markdown("""
    <div class="hero-banner">
        <h2 style="margin:0; color:white;">🔐 Panel de Administración de Resultados</h2>
        <p style="margin:5px 0 0 0; color:#CBD5E1;">Gestión exclusiva para carga de actas PDF y actualización de base de datos.</p>
    </div>
    """, unsafe_allow_html=True)

    if not st.session_state.admin_logged:
        col1, col2, col3 = st.columns([1, 1.5, 1])
        with col2:
            with st.form("login_form"):
                st.subheader("Iniciar Sesión")
                pwd = st.text_input("Contraseña de Administrador", type="password")
                submit = st.form_submit_button("Ingresar al Panel", use_container_width=True, type="primary")
                if submit:
                    if pwd == ADMIN_PASSWORD:
                        st.session_state.admin_logged = True
                        st.rerun()
                    else:
                        st.error("❌ Contraseña incorrecta.")
        return

    col_top1, col_top2 = st.columns([4, 1])
    with col_top1:
        st.success("✅ Sesión de Administrador activa")
    with col_top2:
        if st.button("Cerrar Sesión", use_container_width=True):
            st.session_state.admin_logged = False
            st.rerun()

    st.subheader("📤 Cargar Nuevos Archivos PDF")
    archivos_subidos = st.file_uploader(
        "Arrastra aquí uno o varios archivos PDF de resultados MINEDU",
        type=["pdf"],
        accept_multiple_files=True
    )

    if archivos_subidos:
        if st.button("🚀 Procesar y Publicar Archivos", type="primary"):
            df_actual = cargar_base_datos()
            nuevos_dfs = []
            barra = st.progress(0, text="Iniciando procesamiento...")
            
            for idx, archivo in enumerate(archivos_subidos):
                barra.progress((idx + 1) / len(archivos_subidos), text=f"Extrayendo datos de {archivo.name}...")
                df_temp = extraer_datos_pdf(archivo)
                if not df_temp.empty:
                    nuevos_dfs.append(df_temp)
            
            if nuevos_dfs:
                df_nuevo_total = pd.concat([df_actual] + nuevos_dfs, ignore_index=True)
                df_nuevo_total.drop_duplicates(subset=["DNI", "GRUPO_INSCRIPCION"], keep="last", inplace=True)
                guardar_base_datos(df_nuevo_total)
                st.success(f"🎉 ¡Éxito! Se procesaron {len(nuevos_dfs)} archivo(s). Total: {len(df_nuevo_total):,} registros.")
            else:
                st.warning("⚠️ No se encontraron registros válidos en los PDFs seleccionados.")

    st.divider()
    st.subheader("🗂️ Historial de Lotes Publicados")
    df_db = cargar_base_datos()
    if not df_db.empty:
        resumen_archivos = df_db.groupby(["ARCHIVO_ORIGEN", "REGIÓN", "FECHA_CARGA"]).size().reset_index(name="REGISTROS")
        st.dataframe(resumen_archivos, use_container_width=True, hide_index=True)
        
        col_del1, col_del2 = st.columns([3, 1])
        with col_del1:
            archivo_eliminar = st.selectbox("Seleccionar archivo para eliminar:", resumen_archivos["ARCHIVO_ORIGEN"].unique())
        with col_del2:
            st.write("")
            st.write("")
            if st.button("🗑️ Eliminar Lote", type="secondary", use_container_width=True):
                df_db = df_db[df_db["ARCHIVO_ORIGEN"] != archivo_eliminar]
                guardar_base_datos(df_db)
                st.rerun()
    else:
        st.info("No hay archivos cargados actualmente en el sistema.")
