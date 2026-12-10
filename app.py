import streamlit as st
from backend import aplicar_estilos
from admin_view import mostrar_panel_admin
from user_view import mostrar_dashboard_usuario

st.set_page_config(
    page_title="Resultados Ascenso Magisterial - MINEDU",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

aplicar_estilos()

if "admin_logged" not in st.session_state:
    st.session_state.admin_logged = False

with st.sidebar:
    st.markdown("## 🇵🇪 MINEDU")
    st.caption("Concurso de Ascenso de Escala Magisterial")
    st.divider()

# Detectar si se ingresó con la ruta secreta /?admin=1
es_ruta_admin = st.query_params.get("admin") == "1"

if es_ruta_admin:
    with st.sidebar:
        st.warning("🔐 Modo Administrador")
        if st.button("⬅️ Volver a Consulta Pública", use_container_width=True):
            st.query_params.clear()
            st.rerun()
    mostrar_panel_admin()
else:
    mostrar_dashboard_usuario()
