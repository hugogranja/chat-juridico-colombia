# Asistente Juridico Colombia

Dashboard web para consultar +8,310 documentos juridicos colombianos usando Google Gemini 2.5 Pro.

## Caracteristicas

- **+8,310 documentos** juridicos indexados (Consejo de Estado, SIC)
- **Google Gemini 2.5 Pro** para respuestas de alta calidad
- **10 fuentes** consultadas por pregunta
- **Citaciones automaticas** con referencias a documentos originales

## Despliegue en Streamlit Cloud

1. Fork este repositorio
2. Ve a [share.streamlit.io](https://share.streamlit.io)
3. Conecta tu cuenta de GitHub
4. Selecciona este repositorio
5. En **Settings > Secrets**, agrega:
   ```
   GOOGLE_API_KEY = "tu-api-key-de-google"
   ```

## Ejecucion Local

```bash
export GOOGLE_API_KEY='tu-api-key'
pip install -r requirements.txt
streamlit run app.py
```

## Tecnologias

- Streamlit
- Google Gemini 2.5 Pro
- Google FileSearchStore (RAG)

---
*Asistente experimental. Verifica siempre con fuentes originales.*
