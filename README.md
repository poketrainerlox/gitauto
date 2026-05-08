# 🚀 GitAuto — AI-Powered Open Source Contributor

> **Find, analyze, fix, and submit Pull Requests to open-source projects — all powered by AI.**

GitAuto scans GitHub for beginner-friendly issues (`good-first-issue`), uses AI to understand the codebase, generates targeted fixes, and automatically creates Pull Requests — helping you build a real open-source contribution history.

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🔍 **Issue Discovery** | Search `good-first-issue` by language + organization (Google, Meta, Microsoft, etc.) |
| 🤖 **AI Analysis** | AI breaks down issues into step-by-step plans |
| 🛠️ **Auto Fix Generation** | AI reads the repo's code, understands patterns, and generates targeted fixes |
| 🚀 **One-Click PR** | Forks → Clones → Branches → Commits → Opens Pull Request automatically |
| 📚 **Learning Lab** | Interactive AI-powered explanations of programming concepts |
| 📊 **Contribution Reports** | Before/after code diffs, reasoning, and concepts used |

---

## 🏗️ Architecture

```
GitAuto
├── server.py            # FastAPI backend (main entry point)
├── github_manager.py    # GitHub API interactions (search, fork, PR)
├── issue_analyzer.py    # AI-powered issue analysis (OpenRouter/Ollama)
├── workspace_manager.py # Git operations (clone, branch, commit, push)
├── learning_logger.py   # Contribution history tracker
├── templates/
│   └── index.html       # Main web interface
├── static/
│   ├── css/style.css    # Premium dark glassmorphism UI
│   ├── js/app.js        # Frontend logic
│   └── banner.png       # Header banner
├── Dockerfile           # Container config for Google Cloud Run
├── .env.template        # Environment variable template
└── requirements.txt     # Python dependencies
```

---

## ⚡ Quick Start (Local)

### Prerequisites
- **Python 3.10+** — [Download](https://www.python.org/downloads/)
- **Git** — [Download](https://git-scm.com/downloads)
- **GitHub Account** — [Sign Up](https://github.com/join)

### Step 1: Clone the Repository
```bash
git clone https://github.com/YOUR_USERNAME/gitauto.git
cd gitauto
```

### Step 2: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Configure Environment
```bash
# Copy the template
cp .env.template .env    # Linux/Mac
copy .env.template .env  # Windows
```

Edit `.env` and add your keys:

```env
GITHUB_TOKEN=ghp_your_token_here
OPENROUTER_API_KEY=sk-or-your_key_here
```

### Step 4: Get Your API Keys

#### 🔑 GitHub Token (Required)
1. Go to [GitHub Settings → Developer Settings → Personal Access Tokens → Tokens (classic)](https://github.com/settings/tokens)
2. Click **"Generate new token (classic)"**
3. Select scopes: `repo`, `workflow`
4. Copy the token and paste into `.env`

#### 🔑 OpenRouter API Key (Required — Free Tier Available)
1. Go to [OpenRouter.ai](https://openrouter.ai/)
2. Sign up / Log in
3. Navigate to [API Keys](https://openrouter.ai/keys)
4. Create a new key
5. Copy and paste into `.env`

> **Note:** OpenRouter provides free models like Gemini 2.0 Flash and Llama 3.2. No payment required for basic usage.

### Step 5: Run the Server
```bash
python server.py
```

Open your browser at **http://localhost:8080** 🎉

---

## ☁️ Deploy to Google Cloud Run (Free Tier)

Google Cloud Run lets you host GitAuto for **free** (up to 2 million requests/month on the free tier).

### Prerequisites
- **Google Cloud Account** — [Sign Up](https://cloud.google.com/) (free $300 credit for new users)
- **Google Cloud CLI (gcloud)** — [Install](https://cloud.google.com/sdk/docs/install)

### Step 1: Set Up Google Cloud

```bash
# Login to Google Cloud
gcloud auth login

# Create a new project (or use existing)
gcloud projects create gitauto-app --name="GitAuto"
gcloud config set project gitauto-app

# Enable required APIs
gcloud services enable cloudbuild.googleapis.com
gcloud services enable run.googleapis.com
gcloud services enable artifactregistry.googleapis.com
```

### Step 2: Build & Deploy

```bash
# Deploy directly from source (Cloud Build will use the Dockerfile)
gcloud run deploy gitauto \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars "GITHUB_TOKEN=ghp_your_token_here,OPENROUTER_API_KEY=sk-or-your_key_here,AI_MODEL=openrouter/free" \
  --memory 512Mi \
  --cpu 1 \
  --timeout 300 \
  --max-instances 3
```

### Step 3: Access Your Deployed App

After deployment, Cloud Run will output a URL like:
```
https://gitauto-XXXXX-uc.a.run.app
```

That's your live GitAuto instance! 🎉

### Updating Environment Variables Later

```bash
gcloud run services update gitauto \
  --region us-central1 \
  --set-env-vars "GITHUB_TOKEN=new_token,OPENROUTER_API_KEY=new_key"
```

---

## 🗄️ Optional: Cloud Database for User Logins (MongoDB Atlas)

If you want to add persistent user accounts with email login, set up a free MongoDB Atlas database:

### Step 1: Create Free MongoDB Cluster
1. Go to [MongoDB Atlas](https://cloud.mongodb.com/)
2. Sign up and create a **Free Shared Cluster** (M0 — forever free)
3. Choose a cloud provider (Google Cloud recommended for lowest latency)
4. Set a database username and password

### Step 2: Configure Network Access
1. In Atlas, go to **Network Access** → **Add IP Address**
2. For Cloud Run: Add `0.0.0.0/0` (allow from anywhere)
3. Click **Confirm**

### Step 3: Get Connection String
1. Go to **Database** → **Connect** → **Connect your application**
2. Copy the connection string (looks like `mongodb+srv://user:pass@cluster.mongodb.net/...`)
3. Add to your `.env`:
```env
MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/gitauto?retryWrites=true&w=majority
```

### Step 4: Add to Cloud Run
```bash
gcloud run services update gitauto \
  --region us-central1 \
  --set-env-vars "MONGODB_URI=mongodb+srv://user:pass@cluster.mongodb.net/gitauto"
```

> **Note:** The email login feature requires additional code integration. The MongoDB URI setup is preparation for that feature.

---

## 🔧 Configuration Reference

| Variable | Required | Description | Default |
|----------|----------|-------------|---------|
| `GITHUB_TOKEN` | ✅ | GitHub Personal Access Token with `repo` scope | — |
| `OPENROUTER_API_KEY` | ✅ | OpenRouter API key for AI models | — |
| `AI_MODEL` | ❌ | AI model to use | `openrouter/free` |
| `HOST` | ❌ | Server bind address | `0.0.0.0` |
| `PORT` | ❌ | Server port | `8080` |
| `MONGODB_URI` | ❌ | MongoDB connection string for user auth | — |

---

## 🧑‍💻 Usage

1. **SETUP** — Enter your GitHub token and OpenRouter API key
2. **DISCOVERY** — Choose a language, optionally filter by company, and scan for issues
3. **Select an Issue** — Click any issue to view repository details
4. **WORKSPACE** — Learn about relevant concepts in the Learning Lab
5. **ANALYSIS** — AI generates a step-by-step fix plan
6. **DEPLOY** — One click to fork, fix, commit, and open a PR

---

## 🛡️ Security Notes

- **Never commit your `.env` file** — it contains secrets
- API keys are stored locally in `.env` and can be updated from the SETUP tab
- On Cloud Run, use environment variables (never bake secrets into the Docker image)
- The `.gitignore` and `.dockerignore` already exclude `.env`

---

## 📝 License

MIT License — feel free to use, modify, and deploy.

---

## 🤝 Contributing

1. Fork this repo
2. Create a feature branch (`git checkout -b feature/cool-stuff`)
3. Commit your changes
4. Push and open a PR

---

<p align="center">
  <strong>GitAuto</strong> — Build your open-source portfolio with AI assistance 🚀
</p>
