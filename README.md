# Telegram Trading Bot

A sophisticated Telegram bot for trading analysis and market data with Upstox integration.

## Features

- Real-time market data analysis
- Option chain analysis with Black-Scholes calculations
- Automated trading signals
- Interactive Telegram interface
- Upstox API integration

## Prerequisites

- Python 3.11+
- Telegram Bot Token (from @BotFather)
- Upstox API credentials
- A hosting platform account (Railway, Heroku, Render, etc.)

## Environment Variables

Set these environment variables in your hosting platform:

```
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
UPSTOX_API_KEY=your_upstox_api_key
UPSTOX_API_SECRET=your_upstox_api_secret
UPSTOX_ACCESS_TOKEN=your_upstox_access_token
```

## Deployment Options

### Option 1: Railway (Recommended - Free Tier Available)

1. **Install Railway CLI:**
   ```bash
   npm install -g @railway/cli
   ```

2. **Login to Railway:**
   ```bash
   railway login
   ```

3. **Deploy:**
   ```bash
   railway init
   railway up
   ```

4. **Set Environment Variables:**
   - Go to your Railway dashboard
   - Navigate to your project
   - Go to Variables tab
   - Add all required environment variables

### Option 2: Heroku

1. **Install Heroku CLI:**
   ```bash
   # For Ubuntu/Debian
   curl https://cli-assets.heroku.com/install.sh | sh
   ```

2. **Login to Heroku:**
   ```bash
   heroku login
   ```

3. **Create Heroku App:**
   ```bash
   heroku create your-bot-name
   ```

4. **Set Environment Variables:**
   ```bash
   heroku config:set TELEGRAM_BOT_TOKEN=your_bot_token
   heroku config:set TELEGRAM_CHAT_ID=your_chat_id
   heroku config:set UPSTOX_API_KEY=your_api_key
   heroku config:set UPSTOX_API_SECRET=your_api_secret
   heroku config:set UPSTOX_ACCESS_TOKEN=your_access_token
   ```

5. **Deploy:**
   ```bash
   git add .
   git commit -m "Initial deployment"
   git push heroku main
   ```

6. **Scale to Worker Dyno:**
   ```bash
   heroku ps:scale worker=1
   ```

### Option 3: Render

1. **Connect your GitHub repository to Render**
2. **Create a new Web Service**
3. **Configure:**
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `python bot.py`
4. **Add Environment Variables in Render dashboard**
5. **Deploy**

### Option 4: Docker (Any Platform)

1. **Build Docker Image:**
   ```bash
   docker build -t telegram-bot .
   ```

2. **Run Container:**
   ```bash
   docker run -d \
     -e TELEGRAM_BOT_TOKEN=your_bot_token \
     -e TELEGRAM_CHAT_ID=your_chat_id \
     -e UPSTOX_API_KEY=your_api_key \
     -e UPSTOX_API_SECRET=your_api_secret \
     -e UPSTOX_ACCESS_TOKEN=your_access_token \
     --name telegram-bot \
     telegram-bot
   ```

## Local Development

1. **Clone the repository:**
   ```bash
   git clone <your-repo-url>
   cd <your-repo-name>
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set environment variables:**
   ```bash
   export TELEGRAM_BOT_TOKEN=your_bot_token
   export TELEGRAM_CHAT_ID=your_chat_id
   export UPSTOX_API_KEY=your_api_key
   export UPSTOX_API_SECRET=your_api_secret
   export UPSTOX_ACCESS_TOKEN=your_access_token
   ```

4. **Run the bot:**
   ```bash
   python bot.py
   ```

## Bot Commands

- `/start` - Initialize the bot
- `/help` - Show help information
- `/status` - Check bot status and token validity

## Monitoring

The bot includes comprehensive logging that will be available in your hosting platform's logs:

- Railway: View logs in the Railway dashboard
- Heroku: `heroku logs --tail`
- Render: View logs in the Render dashboard

## Troubleshooting

### Common Issues:

1. **Bot not responding:**
   - Check if environment variables are set correctly
   - Verify bot token is valid
   - Check hosting platform logs

2. **Upstox API errors:**
   - Ensure API credentials are correct
   - Check if access token is valid
   - Verify API permissions

3. **Deployment failures:**
   - Check if all dependencies are in requirements.txt
   - Verify Python version compatibility
   - Check platform-specific requirements

## Security Notes

- Never commit sensitive tokens to version control
- Use environment variables for all sensitive data
- Regularly rotate API keys and tokens
- Monitor bot usage and logs

## Support

For issues with:
- **Bot functionality:** Check the logs and environment variables
- **Deployment:** Refer to platform-specific documentation
- **Upstox API:** Consult Upstox API documentation

## License

This project is for educational and personal use only. Please comply with all applicable trading regulations and terms of service.