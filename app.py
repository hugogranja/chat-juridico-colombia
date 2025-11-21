#!/usr/bin/env python3
"""
Dashboard Web - Asistente Jurídico RAG
Sistema de consultas con Google Gemini FileSearchStore
"""

import streamlit as st
from google import genai
from google.genai import types
import os
import time

# ============================================================================
# CONFIGURACIÓN DE LA PÁGINA
# ============================================================================

st.set_page_config(
    page_title="Asistente Jurídico Colombia",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# CONFIGURACIÓN API Y STORES
# ============================================================================

# Obtener API Key (primero de variable de entorno, luego de secretos de Streamlit)
api_key = os.environ.get("GOOGLE_API_KEY")

# Si no hay variable de entorno, intentar con secretos de Streamlit (para Streamlit Cloud)
if not api_key:
    try:
        api_key = st.secrets.get("GOOGLE_API_KEY")
    except FileNotFoundError:
        api_key = None

if not api_key:
    st.error("⚠️ **Error:** No se detectó la API Key de Google.")
    st.info("**Para ejecutar localmente:**\n```bash\nexport GOOGLE_API_KEY='tu-api-key'\nstreamlit run app.py\n```")
    st.info("**Para Streamlit Cloud:** Configura el secreto `GOOGLE_API_KEY` en Settings → Secrets")
    st.stop()

# Inicializar cliente de Google Gemini
@st.cache_resource
def get_client():
    return genai.Client(api_key=api_key)

client = get_client()

# IDs de los FileSearchStores
# IMPORTANTE: Cada proyecto tiene su propia API key
# Este dashboard usa la API key del Proyecto 1 por defecto
STORES = {
    "Proyecto 1 - CCE y SIC": "fileSearchStores/agente-jurdico-colombia-18g-01m5a05frrty"
    # Proyecto 2 requiere API key diferente: AIzaSyDUqhp2g_R2hhVCOPZ3-NkfxwA95qvAbNk
    # "Proyecto 2 - Consejo de Estado": "fileSearchStores/consejo-de-estado-colombia--bsuq56ftqt89"
}

# Configuración del modelo
MODEL = "gemini-2.5-pro"  # API pagada con máxima calidad
TOP_K = 10  # Número de fuentes a consultar
MAX_REINTENTOS = 3

# ============================================================================
# FUNCIONES PRINCIPALES
# ============================================================================

def consultar_con_file_search(query: str, store_names: list, max_reintentos: int = MAX_REINTENTOS):
    """
    Realiza búsqueda en FileSearchStore con manejo de rate limiting
    """
    # Configurar File Search
    file_search_config = types.FileSearch(
        file_search_store_names=store_names,
        top_k=TOP_K  # 10 fuentes por consulta
    )

    # Reintentos con backoff exponencial
    tiempo_espera = 10

    for intento in range(max_reintentos):
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=query,
                config=types.GenerateContentConfig(
                    tools=[
                        types.Tool(
                            file_search=file_search_config
                        )
                    ]
                )
            )
            return response, None

        except Exception as e:
            error_str = str(e)

            # Si es error 429 (rate limit), reintentar
            if '429' in error_str or 'RESOURCE_EXHAUSTED' in error_str:
                if intento < max_reintentos - 1:
                    with st.spinner(f"⏳ Límite de consultas alcanzado. Esperando {tiempo_espera} segundos..."):
                        time.sleep(tiempo_espera)
                    tiempo_espera *= 2  # Backoff exponencial
                    continue
                else:
                    return None, f"Límite de consultas alcanzado después de {max_reintentos} intentos. Por favor espera unos minutos."
            else:
                # Otro tipo de error
                return None, f"Error: {error_str}"

    return None, "Error desconocido"

def extraer_citaciones(response):
    """
    Extrae las citaciones de la respuesta
    """
    citaciones = []

    try:
        if hasattr(response, 'candidates') and response.candidates:
            candidate = response.candidates[0]

            if hasattr(candidate, 'grounding_metadata'):
                grounding = candidate.grounding_metadata

                if hasattr(grounding, 'grounding_chunks'):
                    for chunk in grounding.grounding_chunks:
                        if hasattr(chunk, 'retrieved_context'):
                            ctx = chunk.retrieved_context

                            # Extraer información del documento
                            doc_info = {
                                'titulo': getattr(ctx, 'title', 'Sin título'),
                                'uri': getattr(ctx, 'uri', ''),
                            }

                            citaciones.append(doc_info)
    except Exception as e:
        st.warning(f"No se pudieron extraer las citaciones: {str(e)}")

    return citaciones

# ============================================================================
# INTERFAZ DE USUARIO
# ============================================================================

# Sidebar con configuración
with st.sidebar:
    st.title("⚙️ Configuración")

    # Selector de stores
    st.subheader("📚 Bases de Datos")

    stores_seleccionados = []
    for nombre, store_id in STORES.items():
        if st.checkbox(nombre, value=True, key=store_id):
            stores_seleccionados.append(store_id)

    if not stores_seleccionados:
        st.warning("⚠️ Selecciona al menos una base de datos")

    st.divider()

    # Información del sistema
    st.subheader("ℹ️ Información")
    st.markdown(f"""
    **Modelo:** {MODEL}
    **Fuentes por consulta:** {TOP_K}
    **Reintentos automáticos:** {MAX_REINTENTOS}
    """)

    st.divider()

    # Estadísticas
    st.subheader("📊 Base de Datos Activa")
    st.markdown("""
    **Proyecto 1: CCE y SIC** ✅
    - **8,310 documentos** indexados
    - **3.1 GB** de información jurídica
    - Conceptos del Consejo de Estado
    - Documentos de la SIC
    - Estado: Operativo

    **Proyecto 2: Consejo de Estado** 🔄
    - En construcción (~3%)
    - +78,000 documentos adicionales
    """)

    st.divider()

    # Botón para limpiar historial
    if st.button("🗑️ Limpiar Historial", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# Header principal
st.title("⚖️ Asistente Jurídico Colombia")
st.markdown("""
Este asistente consulta una biblioteca de **+8,300 documentos jurídicos colombianos** (3.1 GB) usando inteligencia artificial avanzada (Google Gemini 2.5 Pro).

**Base de datos actual (Proyecto 1):**
- ✅ Conceptos y sentencias del Consejo de Estado (CCE)
- ✅ Documentos de la Superintendencia de Industria y Comercio (SIC)
- ✅ 8,310 documentos indexados y listos

**Características:**
- 🤖 Modelo: Gemini 2.5 Pro (máxima calidad)
- 📚 Consulta 10 fuentes por pregunta
- 📄 Citaciones automáticas con referencias

*Las respuestas incluyen citaciones a los documentos originales consultados.*
""")

st.divider()

# ============================================================================
# CHAT INTERFACE
# ============================================================================

# Inicializar historial de mensajes
if "messages" not in st.session_state:
    st.session_state.messages = []

# Mostrar historial de chat
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

        # Mostrar citaciones si existen
        if "citaciones" in message and message["citaciones"]:
            with st.expander("📚 Ver Fuentes Consultadas"):
                for i, cita in enumerate(message["citaciones"], 1):
                    st.markdown(f"**{i}.** {cita['titulo']}")
                    if cita['uri']:
                        st.caption(f"📄 {cita['uri']}")

# Input del usuario
if prompt := st.chat_input("Escribe tu pregunta jurídica aquí..."):
    # Verificar que haya stores seleccionados
    if not stores_seleccionados:
        st.error("⚠️ Por favor selecciona al menos una base de datos en el panel lateral")
        st.stop()

    # Guardar y mostrar mensaje del usuario
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Generar respuesta
    with st.chat_message("assistant"):
        with st.spinner("🔍 Consultando biblioteca jurídica..."):
            response, error = consultar_con_file_search(
                query=prompt,
                store_names=stores_seleccionados
            )

        if error:
            st.error(f"❌ {error}")
            st.session_state.messages.append({
                "role": "assistant",
                "content": f"❌ {error}"
            })
        elif response:
            # Extraer texto de la respuesta
            respuesta_texto = response.text if hasattr(response, 'text') else str(response)

            # Extraer citaciones
            citaciones = extraer_citaciones(response)

            # Mostrar respuesta
            st.markdown(respuesta_texto)

            # Mostrar citaciones
            if citaciones:
                with st.expander(f"📚 Ver {len(citaciones)} Fuentes Consultadas"):
                    for i, cita in enumerate(citaciones, 1):
                        st.markdown(f"**{i}.** {cita['titulo']}")
                        if cita['uri']:
                            st.caption(f"📄 {cita['uri']}")

            # Guardar en historial
            st.session_state.messages.append({
                "role": "assistant",
                "content": respuesta_texto,
                "citaciones": citaciones
            })
        else:
            st.error("❌ Error desconocido al procesar la consulta")

# ============================================================================
# FOOTER
# ============================================================================

st.divider()

col1, col2, col3 = st.columns(3)

with col1:
    st.caption("🤖 **Modelo:** Gemini 2.5 Pro")

with col2:
    st.caption("📚 **Fuentes:** 10 documentos por consulta")

with col3:
    st.caption("🔄 **Reintentos:** Automáticos")

st.caption("⚠️ *Este es un asistente experimental. Verifica siempre la información con las fuentes originales.*")
