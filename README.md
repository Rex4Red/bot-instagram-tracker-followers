<div align="center">

# 📊 IG Monitor — Instagram Follower Tracker

**Monitor your Instagram followers in real-time. Detect unfollowers, find who doesn't follow you back, and track everything through a beautiful web dashboard.**

![Dashboard Preview](screenshots/dashboard.png)

</div>

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 📈 **Live Stats** | Real-time follower & following count |
| 👻 **Unfollower Detection** | Know who unfollowed you and when |
| 🔄 **Not Following Back** | See who you follow but doesn't follow you back |
| 📋 **Scan History** | Full log of all scans with timestamps |
| ⏰ **Auto Scan** | Automated scanning every 2 hours (configurable) |
| 🎨 **Beautiful UI** | Clean, modern dashboard with coffee caramel theme |
| 🐳 **Docker Ready** | One-command deploy to any VPS |

## 🛠️ Tech Stack

- **Backend:** Python, Flask, [instagrapi](https://github.com/subzeroid/instagrapi)
- **Frontend:** HTML, CSS, JavaScript (no frameworks)
- **Database:** SQLite
- **Scheduler:** APScheduler
- **Deploy:** Docker & Docker Compose

## 🚀 Quick Start

### Option 1: Run Locally

```bash
# Clone the repository
git clone https://github.com/Rex4Red/bot-instagram-tracker-followers.git
cd bot-instagram-tracker-followers

# Install dependencies
cd backend
pip install -r requirements.txt
cd ..

# Configure credentials
cp .env.example .env
# Edit .env with your Instagram username & password

# Start the app
cd backend
python app.py
```

Open **http://localhost:5000** in your browser.

### Option 2: Deploy with Docker 🐳

```bash
# Clone
git clone https://github.com/Rex4Red/bot-instagram-tracker-followers.git
cd bot-instagram-tracker-followers

# Configure
cp .env.example .env
nano .env   # Set your IG credentials

# Build & Run
docker compose up -d --build

# View logs
docker compose logs -f
```

Dashboard: `http://your-server-ip:5000`

## ⚙️ Configuration

Create a `.env` file in the project root:

```env
IG_USERNAME=your_instagram_username
IG_PASSWORD=your_instagram_password
SCAN_INTERVAL_HOURS=2
FLASK_PORT=5000
```

| Variable | Description | Default |
|----------|-------------|---------|
| `IG_USERNAME` | Your Instagram username | *required* |
| `IG_PASSWORD` | Your Instagram password | *required* |
| `SCAN_INTERVAL_HOURS` | Hours between auto-scans | `2` |
| `FLASK_PORT` | Web server port | `5000` |

## 📁 Project Structure

```
bot-instagram-tracker-followers/
├── backend/
│   ├── app.py              # Flask API server
│   ├── bot.py              # Instagram bot (instagrapi)
│   ├── database.py         # SQLite database layer
│   ├── scheduler.py        # Auto-scan scheduler
│   └── requirements.txt    # Python dependencies
├── frontend/
│   ├── index.html          # Dashboard page
│   ├── css/style.css       # Coffee caramel theme
│   └── js/app.js           # Dashboard logic
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

## 🔧 Docker Commands

```bash
docker compose up -d --build    # Build & start
docker compose down              # Stop
docker compose restart           # Restart
docker compose logs -f           # View live logs
docker compose ps                # Check status
```

## ⚠️ Important Notes

- **2FA:** If your account has Two-Factor Authentication enabled, disable it before using the bot, or use the built-in 2FA modal in the dashboard.
- **Rate Limiting:** The bot includes random delays between API calls to avoid Instagram rate limits. Keep scan interval at 2+ hours.
- **Session Caching:** Login sessions are cached locally to minimize login requests.
- **Security:** Never commit your `.env` file. It's included in `.gitignore` by default.

## 📄 License

MIT License — free to use, modify, and distribute.
