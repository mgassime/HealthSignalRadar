# Health Signal Radar (Gradio)

Local-first Gradio prototype split into modular tab files.

## Run locally

```bash
pip install -r requirements.txt
python app.py
```

Open: http://127.0.0.1:7860

## Data storage

All user-entered data is stored as JSON under `./data/`.

## Optional: configure AI provider

By default the app auto-selects the first available provider in this order:
OpenAI -> Gemini -> Groq -> Ollama -> Placeholder

Set environment variables as needed:

- `OPENAI_API_KEY` (and optionally `HS_OPENAI_MODEL`)
- `GEMINI_API_KEY` or `GOOGLE_API_KEY` (and optionally `HS_GEMINI_MODEL`)
- `GROQ_API_KEY` (and optionally `HS_GROQ_MODEL`)
- `OLLAMA_BASE_URL` (default: http://127.0.0.1:11434) and `HS_OLLAMA_MODEL`

Force a specific provider:
- `HS_MODEL_PROVIDER=openai|gemini|groq|ollama|placeholder`

