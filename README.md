# NIFTY 50 Options Telegram Bot

A sophisticated Telegram bot that provides real-time NIFTY 50 options analysis including Delta, Implied Volatility, Last Traded Price, and Probability of Profit calculations.

## Features

- 📊 Real-time NIFTY 50 option chain data
- 🎯 Delta filtering (|0.15–0.25|) for optimal strikes
- 📈 Call and Put options analysis
- 🔄 Automated updates every 5 minutes
- 💹 Probability of Profit (PoP) calculations for option writing
- ⚡ Interactive expiry selection
- 🌐 Cloud-ready deployment

## Quick Setup

### 1. Get Your Bot Token
1. Message [@BotFather](https://t.me/botfather) on Telegram
2. Send `/newbot` and follow instructions
3. Save your bot token

### 2. Get Your Chat ID
1. Message your bot or add it to a group
2. Visit: `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`
3. Look for `"chat":{"id":YOUR_CHAT_ID}`

### 3. Get Upstox API Credentials
1. Register at [Upstox Developer Console](https://upstox.com/developer/)
2. Create a new app to get API Key and Secret
3. Generate access token for live trading data

## Hosting Options

### Option 1: Railway (Recommended - Free Tier Available)

1. **Fork this repository** to your GitHub account

2. **Deploy to Railway:**
   - Visit [Railway](https://railway.app)
   - Click "Start a New Project"
   - Select "Deploy from GitHub repo"
   - Choose your forked repository

3. **Set Environment Variables:**
   ```
   TELEGRAM_BOT_TOKEN=your_bot_token_here
   TELEGRAM_CHAT_ID=your_chat_id_here
   UPSTOX_API_KEY=your_upstox_api_key
   UPSTOX_API_SECRET=your_upstox_api_secret
   UPSTOX_ACCESS_TOKEN=your_upstox_access_token
   ```

4. **Deploy:** Railway will automatically build and deploy your bot!

### Option 2: Render (Free Tier Available)

1. **Fork this repository**

2. **Deploy to Render:**
   - Visit [Render](https://render.com)
   - Click "New +" → "Web Service"
   - Connect your GitHub and select the repository
   - Choose "Worker" service type

3. **Configure:**
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `python bot.py`

4. **Set Environment Variables** (same as above)

### Option 3: Heroku

1. **Install Heroku CLI** and login

2. **Create Heroku App:**
   ```bash
   heroku create your-bot-name
   ```

3. **Set Environment Variables:**
   ```bash
   heroku config:set TELEGRAM_BOT_TOKEN=your_token
   heroku config:set TELEGRAM_CHAT_ID=your_chat_id
   heroku config:set UPSTOX_API_KEY=your_key
   heroku config:set UPSTOX_API_SECRET=your_secret
   heroku config:set UPSTOX_ACCESS_TOKEN=your_token
   ```

4. **Deploy:**
   ```bash
   git push heroku main
   ```

### Option 4: Docker (Self-Hosted)

1. **Build and Run:**
   ```bash
   # Build the image
   docker build -t telegram-bot .
   
   # Run with environment variables
   docker run -d \
     -e TELEGRAM_BOT_TOKEN=your_token \
     -e TELEGRAM_CHAT_ID=your_chat_id \
     -e UPSTOX_API_KEY=your_key \
     -e UPSTOX_API_SECRET=your_secret \
     -e UPSTOX_ACCESS_TOKEN=your_token \
     --name nifty-bot \
     telegram-bot
   ```

### Option 5: VPS/Cloud Server

1. **Setup Python Environment:**
   ```bash
   sudo apt update
   sudo apt install python3 python3-pip git
   git clone https://github.com/yourusername/your-repo.git
   cd your-repo
   pip3 install -r requirements.txt
   ```

2. **Create Environment File:**
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   nano .env
   ```

3. **Run with systemd (recommended):**
   ```bash
   # Create service file
   sudo nano /etc/systemd/system/telegram-bot.service
   ```
   
   Add this content:
   ```ini
   [Unit]
   Description=NIFTY 50 Telegram Bot
   After=network.target
   
   [Service]
   Type=simple
   User=ubuntu
   WorkingDirectory=/path/to/your/bot
   Environment=PATH=/usr/bin:/usr/local/bin
   EnvironmentFile=/path/to/your/bot/.env
   ExecStart=/usr/bin/python3 bot.py
   Restart=always
   
   [Install]
   WantedBy=multi-user.target
   ```
   
   Then:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable telegram-bot
   sudo systemctl start telegram-bot
   ```

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `TELEGRAM_BOT_TOKEN` | Your Telegram bot token from @BotFather | ✅ |
| `TELEGRAM_CHAT_ID` | Chat ID where bot sends updates | ✅ |
| `UPSTOX_API_KEY` | Your Upstox API key | ✅ |
| `UPSTOX_API_SECRET` | Your Upstox API secret | ✅ |
| `UPSTOX_ACCESS_TOKEN` | Your Upstox access token | ✅ |

## Bot Commands

- `/start` - Select expiry and view option chain
- `/help` - Show help message
- `/status` - Check bot and API status

## Features Explained

### Delta Filtering
The bot filters options with Delta between |0.15–0.25|, which are optimal for:
- Option writing strategies
- Balanced risk-reward ratio
- Higher probability of profit

### Probability of Profit (PoP)
Calculated using Black-Scholes model with adjustments for:
- Time decay
- Volatility
- Strike distance from spot price
- Market conditions

### Automated Updates
- Market data updates every 5 minutes
- Option chain analysis every 5 minutes
- Automatic token refresh handling

## Troubleshooting

### Common Issues

1. **Bot not responding:**
   - Check if bot token is correct
   - Verify bot is not blocked
   - Check logs for errors

2. **No option data:**
   - Verify Upstox credentials
   - Check if access token is valid
   - Ensure market hours (9:15 AM - 3:30 PM IST)

3. **Deployment fails:**
   - Check all environment variables are set
   - Verify requirements.txt is present
   - Check platform-specific logs

### Logs

The bot logs to:
- Cloud: `/tmp/bot.log`
- Local: `./bot.log`

## Support

For issues and questions:
1. Check the logs first
2. Verify all environment variables
3. Test API connections manually
4. Check Telegram bot status

## License

This project is open source. Feel free to modify and distribute.

---

**Disclaimer:** This bot is for educational purposes. Always verify data independently before making trading decisions.