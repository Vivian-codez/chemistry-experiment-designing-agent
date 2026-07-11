# ⚗️ ChemBot – AI Chemistry Agent

A full-stack web application that integrates **IBM WatsonX AI (Granite 13B Chat)**
with a modern Flask backend and Bootstrap 5 frontend, purpose-built for chemistry
experiments, lab safety, and AI-assisted doubt support.

---

## 📁 Project Structure

```
chem_agent/
├── app.py                  ← Flask backend + WatsonX integration
├── requirements.txt        ← Python dependencies
├── .env                    ← Secrets (never commit)
├── .env.example            ← Template for sharing
├── templates/
│   ├── base.html           ← Layout: sidebar, topbar, theme toggle
│   ├── dashboard.html      ← Home / overview page
│   ├── chat.html           ← AI chatbot interface
│   ├── experiments.html    ← Pre-designed experiment cards
│   ├── safety.html         ← Safety hazards & PPE checklist
│   └── evaluation.html     ← Agent evaluation matrix
└── static/
    ├── css/style.css       ← All custom styles + dark mode + animations
    └── js/
        ├── main.js         ← Sidebar, theme toggle, status polling
        ├── chat.js         ← Chat UI: send/receive, markdown render
        └── evaluation.js   ← Star ratings, history persistence
```

---

## 🚀 Quick Start

### 1. Clone / navigate to project
```bash
cd chem_agent
```

### 2. Create a virtual environment
```powershell
python -m venv venv
```

Activate it:
```powershell
# Windows (PowerShell)
.\venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure secrets
Copy `.env.example` → `.env` and fill in your credentials:
```bash
cp .env.example .env
```

Edit `.env`:
```
WATSONX_API_KEY=<your IBM Cloud API key>
WATSONX_PROJECT_ID=<your WatsonX project ID>
WATSONX_URL=https://us-south.ml.cloud.ibm.com   # change region if needed
FLASK_SECRET_KEY=<random string>
FLASK_ENV=development
```

> **How to get credentials:**
> 1. Log in to [IBM Cloud](https://cloud.ibm.com)
> 2. Create or open an **IBM WatsonX AI Studio** project
> 3. Copy the **Project ID** from Project → Manage → General
> 4. Create an **API key** at Manage → Access → API keys

### 5. Run the server
```bash
python app.py
```

Open **http://localhost:5000** in your browser.

---

## 🤖 Customising the AI Agent

Open [`app.py`](app.py) and find the `AGENT_INSTRUCTIONS` block near the top:

```python
AGENT_INSTRUCTIONS = """
You are ChemBot, an expert AI chemistry assistant…
…
"""
```

Edit the text to:
- Change the agent's name or persona
- Add domain restrictions (e.g., "only answer organic chemistry questions")
- Adjust the tone (more formal, more casual, etc.)
- Add output format rules (e.g., "always include a safety note")

---

## 🌐 Pages

| URL | Description |
|-----|-------------|
| `/` | Dashboard – stats, quick actions, WatsonX status |
| `/chat` | AI Chatbot powered by Granite 13B |
| `/experiments` | 5 pre-designed lab experiments with filterable cards |
| `/safety` | GHS pictograms, safety rules, PPE checklist, chemical compatibility |
| `/evaluation` | Star-rating evaluation matrix with history |

---

## 🛡️ API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/chat` | Send a message → get AI reply |
| POST | `/api/chat/clear` | Clear session conversation history |
| GET  | `/api/experiments` | Return experiments as JSON |
| GET  | `/api/status` | WatsonX connection status |

### `/api/chat` request body
```json
{ "message": "Explain the SN2 mechanism" }
```

### `/api/chat` response
```json
{
  "reply": "The SN2 mechanism…",
  "timestamp": "14:32"
}
```

---

## 🔒 Security Notes

- **Never commit `.env`** – it is listed in `.gitignore` by default.
- Use a strong random `FLASK_SECRET_KEY` in production.
- In production, set `FLASK_ENV=production` to disable debug mode.
- Consider adding rate limiting (`flask-limiter`) before public deployment.

---

## 🚢 Production Deployment (Gunicorn)

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

### Docker (optional)
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:5000", "app:app"]
```

```bash
docker build -t chembot .
docker run -p 5000:5000 --env-file .env chembot
```

### IBM Code Engine / Cloud Foundry
1. Push code with `ibmcloud cf push chembot`
2. Set env vars via: `ibmcloud cf set-env chembot WATSONX_API_KEY <value>`

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11, Flask 3.0, flask-cors |
| AI | IBM WatsonX AI – Granite 13B Chat v2 |
| Frontend | Bootstrap 5.3, Bootstrap Icons |
| Fonts | Inter (UI), JetBrains Mono (code) |
| Persistence | Browser `localStorage` (history, theme, PPE checklist) |
| Deployment | Gunicorn / Docker / IBM Code Engine |

---

## 📝 Licence

MIT – free to use and modify for academic and research purposes.
