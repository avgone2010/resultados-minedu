import streamlit as st
import pandas as pd
import plotly.express as px
from backend import cargar_base_datos, exportar_excel

def mostrar_dashboard_usuario():
    df = cargar_base_datos()

    st.markdown("""
    <div class="hero-banner">
        <h2 style="margin:0; color:white;">🎓 RESULTADOS FINALES PRUEBA NACIONAL - ASCENSO MAGISTERIAL</h2>
        <p style="margin:5px 0 0 0; color:#CBD5E1;">Consulta interactiva por Región, UGEL, Escala Magisterial y Especialidad.</p>
    </div>
    """, unsafe_allow_html=True)

    if df.empty:
        st.info("👋 Bienvenido. Aún no se han publicado resultados. Solicita al administrador que cargue los archivos.")
        return

    # --- FILTROS EN BARRA LATERAL ---
    with st.sidebar:
        st.subheader("🎛️ Filtros de Búsqueda")
        
        regiones = ["Todas"] + sorted(df["REGIÓN"].unique().tolist())
        sel_region = st.selectbox("📍 Región", regiones)
        
        df_filtrado = df.copy()
        if sel_region != "Todas":
            df_filtrado = df_filtrado[df_filtrado["REGIÓN"] == sel_region]
            
        ugeles = sorted(df_filtrado["DRE_UGEL"].unique().tolist())
        sel_ugel = st.multiselect("🏢 DRE / UGEL", ugeles, placeholder="Todas las UGEL")
        if sel_ugel:
            df_filtrado = df_filtrado[df_filtrado["DRE_UGEL"].isin(sel_ugel)]
            
        grupos = ["Todos"] + sorted(df_filtrado["GRUPO_INSCRIPCION"].unique().tolist())
        sel_grupo = st.selectbox("📚 Grupo de Inscripción", grupos)
        if sel_grupo != "Todos":
            df_filtrado = df_filtrado[df_filtrado["GRUPO_INSCRIPCION"] == sel_grupo]
            
        escalas = sorted(df_filtrado["ESCALA"].unique().tolist())
        sel_escala = st.multiselect("🪜 Escala Magisterial", escalas, placeholder="Todas las escalas")
        if sel_escala:
            df_filtrado = df_filtrado[df_filtrado["ESCALA"].isin(sel_escala)]
            
        condiciones = ["Todas"] + sorted(df_filtrado["CONDICION"].unique().tolist())
        sel_condicion = st.selectbox("📌 Condición", condiciones)
        if sel_condicion != "Todas":
            df_filtrado = df_filtrado[df_filtrado["CONDICION"] == sel_condicion]

        if st.button("🔄 Limpiar Filtros", use_container_width=True):
            st.rerun()

    # --- BUSCADOR RÁPIDO Y EXPORTACIÓN ---
    col_search, col_export = st.columns([3.5, 1])
    with col_search:
        busqueda = st.text_input("🔍 Buscar docente por DNI o Apellidos y Nombres:", placeholder="Ej. 43298104 o MENDOZA RUIZ...")
        if busqueda:
            df_filtrado = df_filtrado[
                df_filtrado["DNI"].str.contains(busqueda, case=False, na=False) |
                df_filtrado["NOMBRE_COMPLETO"].str.contains(busqueda, case=False, na=False)
            ]
    with col_export:
        st.write("")
        st.write("")
        excel_data = exportar_excel(df_filtrado)
        st.download_button(
            label="📥 Descargar Excel",
            data=excel_data,
            file_name="Resultados_Filtrados_MINEDU.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )

    # --- TARJETAS KPI ---
    total_postulantes = len(df_filtrado)
    aprobados = len(df_filtrado[df_filtrado["CONDICION"] == "SUPERÓ PUNTAJE MÍNIMO"])
    tasa_aprobacion = (aprobados / total_postulantes * 100) if total_postulantes > 0 else 0
    promedio_pts = df_filtrado["PUNTAJE_OBTENIDO"].mean()
    promedio_pts = 0.0 if pd.isna(promedio_pts) else promedio_pts
    no_asistio = len(df_filtrado[df_filtrado["CONDICION"] == "NO ASISTIÓ"])
    tasa_ausentismo = (no_asistio / total_postulantes * 100) if total_postulantes > 0 else 0

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-icon" style="background:#EFF6FF; color:#2563EB;">👥</div>
            <div>
                <div class="kpi-title">Total Postulantes</div>
                <div class="kpi-value">{total_postulantes:,}</div>
                <div class="kpi-sub" style="color:#64748B;">Docentes filtrados</div>
            </div>
        </div>""", unsafe_allow_html=True)
    with k2:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-icon" style="background:#ECFDF5; color:#10B981;">🏆</div>
            <div>
                <div class="kpi-title">Tasa de Aprobación</div>
                <div class="kpi-value">{tasa_aprobacion:.1f}%</div>
                <div class="kpi-sub">{aprobados:,} superaron mínimo</div>
            </div>
        </div>""", unsafe_allow_html=True)
    with k3:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-icon" style="background:#FEF3C7; color:#D97706;">📊</div>
            <div>
                <div class="kpi-title">Promedio Nacional</div>
                <div class="kpi-value">{promedio_pts:.1f} pts</div>
                <div class="kpi-sub" style="color:#64748B;">Puntaje evaluados</div>
            </div>
        </div>""", unsafe_allow_html=True)
    with k4:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-icon" style="background:#FEF2F2; color:#DC2626;">🚫</div>
            <div>
                <div class="kpi-title">Ausentismo</div>
                <div class="kpi-value">{tasa_ausentismo:.1f}%</div>
                <div class="kpi-sub" style="color:#DC2626;">{no_asistio:,} no asistieron</div>
            </div>
        </div>""", unsafe_allow_html=True)

    st.write("")

    # --- GRÁFICOS INTERACTIVOS ---
    g1, g2 = st.columns([1.4, 1])
    with g1:
        st.markdown("#### 📊 Resultados por DRE / UGEL")
        df_ugel = df_filtrado.groupby(["DRE_UGEL", "CONDICION"]).size().reset_index(name="CANTIDAD")
        fig_bar = px.bar(
            df_ugel, y="DRE_UGEL", x="CANTIDAD", color="CONDICION",
            orientation="h", barmode="stack",
            color_discrete_map={
                "SUPERÓ PUNTAJE MÍNIMO": "#10B981",
                "NO SUPERÓ PUNTAJE MÍNIMO": "#F59E0B",
                "NO ASISTIÓ": "#94A3B8",
                "ANULADO POR INCUMPLIMIENTO": "#EF4444"
            },
            height=380
        )
        fig_bar.update_layout(
            plot_bgcolor="white", paper_bgcolor="white",
            margin=dict(l=10, r=10, t=10, b=10),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, title="")
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with g2:
        st.markdown("#### 🎯 Distribución por Escala")
        df_esc = df_filtrado.groupby("ESCALA").size().reset_index(name="CANTIDAD")
        fig_pie = px.pie(
            df_esc, names="ESCALA", values="CANTIDAD", hole=0.55,
            color_discrete_sequence=px.colors.qualitative.Prism, height=380
        )
        fig_pie.update_layout(
            paper_bgcolor="white", margin=dict(l=10, r=10, t=10, b=10),
            legend=dict(orientation="v", yanchor="middle", y=0.5)
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    # --- TABLA DE RESULTADOS ---
    st.markdown("#### 📋 Detalle de Postulantes Evaluados")
    columnas_mostrar = ["DNI", "NOMBRE_COMPLETO", "DRE_UGEL", "GRUPO_INSCRIPCION", "ESCALA", "PUNTAJE_MINIMO", "PUNTAJE_OBTENIDO", "CONDICION"]

    st.dataframe(
        df_filtrado[columnas_mostrar],
        use_container_width=True,
        hide_index=True,
        column_config={
            "DNI": st.column_config.TextColumn("DNI", width="small"),
            "NOMBRE_COMPLETO": st.column_config.TextColumn("Apellidos y Nombres", width="large"),
            "DRE_UGEL": st.column_config.TextColumn("UGEL", width="medium"),
            "GRUPO_INSCRIPCION": st.column_config.TextColumn("Grupo de Inscripción", width="medium"),
            "ESCALA": st.column_config.TextColumn("Escala", width="small"),
            "PUNTAJE_MINIMO": st.column_config.NumberColumn("Mínimo Req.", format="%.1f"),
            "PUNTAJE_OBTENIDO": st.column_config.ProgressColumn("Puntaje Prueba Nacional", format="%.1f pts", min_value=0, max_value=90),
            "CONDICION": st.column_config.TextColumn("Condición", width="medium")
        }
    )
