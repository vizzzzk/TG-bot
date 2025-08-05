import asyncio
import os
import json
import logging
import requests
import time as time_module
from datetime import datetime, date, time, timedelta
import pytz
from scipy.stats import norm
import numpy as np
import calendar

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from telegram.error import Conflict

# Import health check server for cloud deployments
try:
    from web_health import start_health_server
    HEALTH_SERVER_AVAILABLE = True
except ImportError:
    HEALTH_SERVER_AVAILABLE = False

# Environment-based configuration
BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', "7774416386:AAFQmnbz1tZkTMDFtkKTY0VHH2K4pS8-L5o")
CHAT_ID = os.getenv('TELEGRAM_CHAT_ID', "7774416386")
UPSTOX_API_KEY = os.getenv('UPSTOX_API_KEY', "226170d8-02ff-47d2-bb74-3611749f4d8d")
UPSTOX_API_SECRET = os.getenv('UPSTOX_API_SECRET', "3yn8j0huzj")
ACCESS_TOKEN = os.getenv('UPSTOX_ACCESS_TOKEN')

# Cloud-friendly logging
is_cloud = os.getenv('RAILWAY_ENVIRONMENT') or os.getenv('HEROKU_APP_NAME') or os.getenv('RENDER')
log_file = '/tmp/bot.log' if is_cloud else os.path.join(os.getcwd(), 'bot.log')

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class UpstoxTokenManager:
    def __init__(self):
        self.api_key = UPSTOX_API_KEY
        self.api_secret = UPSTOX_API_SECRET
        self.access_token = ACCESS_TOKEN
        self.token_file = '/tmp/upstox_token.json' if is_cloud else 'upstox_token.json'
        self.session = requests.Session()
    
    def load_saved_token(self):
        """Load token from file if it exists and is valid"""
        try:
            if os.path.exists(self.token_file):
                with open(self.token_file, 'r') as f:
                    token_data = json.load(f)
                
                token_time = datetime.fromisoformat(token_data.get('timestamp', ''))
                if datetime.now() - token_time < timedelta(hours=23):
                    self.access_token = token_data['access_token']
                    logger.info("Using saved access token")
                    return True
        except Exception as e:
            logger.error(f"Error loading saved token: {e}")
        return False
    
    def save_token(self, access_token):
        """Save token to file"""
        try:
            token_data = {
                'access_token': access_token,
                'timestamp': datetime.now().isoformat()
            }
            with open(self.token_file, 'w') as f:
                json.dump(token_data, f)
            logger.info("Token saved to file")
        except Exception as e:
            logger.error(f"Error saving token: {e}")
    
    def get_headers(self):
        """Get headers with valid token"""
        # Try saved token first
        if not self.access_token:
            self.load_saved_token()
        
        if self.access_token:
            return {
                "Authorization": f"Bearer {self.access_token}",
                "Accept": "application/json",
                "Content-Type": "application/json"
            }
        else:
            logger.error("No valid access token available")
            return None

# Initialize token manager
token_manager = UpstoxTokenManager()

async def validate_token(context: ContextTypes.DEFAULT_TYPE):
    """Validates the Upstox access token."""
    headers = token_manager.get_headers()
    if not headers:
        await context.bot.send_message(
            chat_id=CHAT_ID, 
            text="❌ No valid Upstox token available. Please check configuration."
        )
        return False
    
    url = "https://api.upstox.com/v2/user/profile"
    try:
        time_module.sleep(0.1)
        response = token_manager.session.get(url, headers=headers, params={}, timeout=30)
        response.raise_for_status()
        logger.info("Upstox access token is valid.")
        return True
    except requests.RequestException as e:
        logger.error(f"Token validation failed: {str(e)}")
        try:
            await context.bot.send_message(
                chat_id=CHAT_ID, 
                text=f"❌ Upstox token invalid: {str(e)}"
            )
        except Exception as send_error:
            logger.error(f"Failed to send token error to Telegram: {str(send_error)}")
        return False

def calculate_black_scholes(spot, strike, time_to_expiry, volatility, risk_free_rate=0.0878, option_type='CE'):
    """Calculates the Delta using the Black-Scholes model."""
    try:
        T = time_to_expiry / 365.0
        if T <= 0 or volatility <= 0:
            return 0.00
        if volatility > 1:
            volatility = volatility / 100.0
        d1 = (np.log(spot / strike) + (risk_free_rate + 0.5 * volatility ** 2) * T) / (volatility * np.sqrt(T))
        if option_type == 'CE':
            delta = norm.cdf(d1)
        else:
            delta = norm.cdf(d1) - 1
        return round(delta, 4)
    except Exception as e:
        logger.error(f"Error in calculate_black_scholes: {e}")
        return 0.00

def calculate_pop_for_option_writing(spot, strike, ltp, iv, dte, option_type='CE'):
    """Calculates the Probability of Profit (PoP) for option writing."""
    try:
        if ltp <= 0 or dte <= 0:
            return 100.00 if ltp <= 0 else 0.00
        if iv > 1:
            iv = iv / 100.0
        if iv <= 0:
            iv = 0.15

        T = dte / 365.0
        r = 0.0878
        discount = 0.875

        if option_type == 'CE':
            breakeven = strike + ltp
            variance = iv * iv * T
            mean_return = (r - 0.5 * iv * iv) * T
            if spot <= 0 or variance <= 0:
                return 50.00
            z = (np.log(breakeven / spot) - mean_return) / np.sqrt(variance)
            pop = norm.cdf(z) * 100
            discount = 0.9 if strike <= spot else 0.875
        else:
            breakeven = strike - ltp
            variance = iv * iv * T
            mean_return = (r - 0.5 * iv * iv) * T
            if spot <= 0 or variance <= 0:
                return 50.00
            z = (np.log(breakeven / spot) - mean_return) / np.sqrt(variance)
            pop = (1 - norm.cdf(z)) * 100
            discount = 0.9 if strike >= spot else 0.875

        pop = pop * discount * 0.99
        pop = max(5, min(95, pop))
        return round(pop, 2) if pop != 0 else 0.00
    except Exception as e:
        logger.error(f"Error in calculate_pop_for_option_writing: {e}")
        return 50.00

def calculate_dte(expiry_date):
    """Calculates Days to Expiry (DTE) considering Indian market hours."""
    ist = pytz.timezone('Asia/Kolkata')
    current_time = datetime.now(ist).time()
    current_date = datetime.now(ist).date()
    try:
        expiry = datetime.strptime(expiry_date, '%Y-%m-%d').date()
    except ValueError:
        logger.error(f"Invalid expiry date format: {expiry_date}")
        return 0

    raw_dte = (expiry - current_date).days
    if current_time > time(15, 30):
        dte = raw_dte - 1
    else:
        dte = raw_dte
    return max(0, dte)

def is_last_thursday_of_month(expiry_date):
    """Checks if the given date is the last Thursday of the month."""
    try:
        expiry = datetime.strptime(expiry_date, '%Y-%m-%d').date()
    except ValueError:
        logger.error(f"Invalid expiry date format for last Thursday check: {expiry_date}")
        return False
    year, month = expiry.year, expiry.month
    _, last_day = calendar.monthrange(year, month)
    thursdays = []
    for day in range(1, last_day + 1):
        d = date(year, month, day)
        if d.weekday() == 3:
            thursdays.append(d)
    return expiry == thursdays[-1] if thursdays else False

def get_available_expiries():
    """Fetches available expiry dates for Nifty 50 options."""
    headers = token_manager.get_headers()
    if not headers:
        return []
    
    url = "https://api.upstox.com/v2/option/contract"
    params = {"instrument_key": "NSE_INDEX|Nifty 50"}
    try:
        time_module.sleep(0.1)
        response = token_manager.session.get(url, headers=headers, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        expiries = sorted(set(item["expiry"] for item in data.get("data", [])))
        if not expiries:
            raise Exception("No expiry dates found in response")
        labeled_expiries = []
        for expiry in expiries[:7]:
            dte = calculate_dte(expiry)
            label = "(M)" if is_last_thursday_of_month(expiry) else "(W)"
            labeled_expiries.append((expiry, f"{expiry} {label} DTE: {dte}"))
        logger.info(f"Available expiries: {labeled_expiries}")
        return labeled_expiries
    except requests.RequestException as e:
        logger.error(f"Failed to fetch expiries: {str(e)}")
        return []

def fetch_option_chain_data(expiry_date):
    """Fetches the option chain data for a specific expiry."""
    headers = token_manager.get_headers()
    if not headers:
        return None
    
    url = "https://api.upstox.com/v2/option/chain"
    params = {"instrument_key": "NSE_INDEX|Nifty 50", "expiry_date": expiry_date}
    try:
        time_module.sleep(0.1)
        response = token_manager.session.get(url, headers=headers, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        if not data.get("data"):
            logger.warning(f"No option chain data for expiry: {expiry_date}")
            return None
        return data
    except requests.RequestException as e:
        logger.error(f"Failed to fetch option chain for {expiry_date}: {str(e)}")
        return None

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles the /start command."""
    if not await validate_token(context):
        return

    expiries = get_available_expiries()
    if not expiries:
        await update.message.reply_text("❌ No expiry dates available. Try again later.")
        return

    keyboard = [
        [InlineKeyboardButton(label, callback_data=f"expiry:{expiry}")]
        for expiry, label in expiries
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "📊 Please select an expiry date for NIFTY 50 options:",
        reply_markup=reply_markup
    )

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles callback queries from inline buttons."""
    query = update.callback_query
    await query.answer()

    if query.data.startswith("expiry:"):
        expiry = query.data.split(":", 1)[1]

        if not await validate_token(context):
            await query.message.reply_text("❌ Upstox access token is invalid. Cannot fetch data.")
            return

        try:
            data = fetch_option_chain_data(expiry)
            if not data:
                await query.message.reply_text(f"❌ No option chain data available for expiry: {expiry}")
                return

            spot_price = data.get("data", [{}])[0].get("underlying_spot_price")
            if spot_price is None:
                logger.warning("Spot price not found in data, using fallback.")
                spot_price = 25149.85

            dte = calculate_dte(expiry)
            if dte <= 0:
                logger.warning(f"DTE is {dte} for expiry {expiry}. Calculations might be inaccurate.")

            ce_strikes = []
            pe_strikes = []

            for item in data.get("data", []):
                if item["expiry"] != expiry:
                    continue

                strike = item.get("strike_price")
                if strike is None:
                    continue

                call = item.get("call_options", {}).get("market_data", {})
                put = item.get("put_options", {}).get("market_data", {})
                call_greeks = item.get("call_options", {}).get("option_greeks", {})
                put_greeks = item.get("put_options", {}).get("option_greeks", {})

                ce_ltp = call.get("ltp", 0)
                pe_ltp = put.get("ltp", 0)
                ce_iv = call_greeks.get("iv", 0.2)
                pe_iv = put_greeks.get("iv", 0.2)

                ce_iv = ce_iv * 100 if ce_iv < 1 else ce_iv
                pe_iv = pe_iv * 100 if pe_iv < 1 else pe_iv

                ce_delta_raw = call_greeks.get("delta")
                pe_delta_raw = put_greeks.get("delta")

                if ce_delta_raw is not None:
                    ce_delta = ce_delta_raw
                else:
                    ce_delta_iv_for_calc = ce_iv / 100.0 if ce_iv >= 1 else ce_iv
                    ce_delta = calculate_black_scholes(spot_price, strike, dte, ce_delta_iv_for_calc, option_type='CE')

                if pe_delta_raw is not None:
                    pe_delta = pe_delta_raw
                else:
                    pe_delta_iv_for_calc = pe_iv / 100.0 if pe_iv >= 1 else pe_iv
                    pe_delta = calculate_black_scholes(spot_price, strike, dte, pe_delta_iv_for_calc, option_type='PE')

                # Calculate PoP
                ce_pop = calculate_pop_for_option_writing(spot_price, strike, ce_ltp, ce_iv, dte, option_type='CE')
                pe_pop = calculate_pop_for_option_writing(spot_price, strike, pe_ltp, pe_iv, dte, option_type='PE')

                # Filter strikes by Delta
                if 0.15 <= abs(ce_delta) <= 0.25:
                    ce_strikes.append((strike, ce_delta, ce_iv, ce_ltp, ce_pop))
                if 0.15 <= abs(pe_delta) <= 0.25:
                    pe_strikes.append((strike, pe_delta, pe_iv, pe_ltp, pe_pop))

            # Sort strikes
            ce_strikes.sort(key=lambda x: x[1])
            pe_strikes.sort(key=lambda x: x[1], reverse=True)

            # Format message
            message = f"📊 NIFTY 50 Options (Expiry: {expiry}, Spot: {spot_price:.2f})\nStrikes with Delta in |0.15–0.25|:\n\n"

            if not ce_strikes and not pe_strikes:
                message += "No strikes found with delta in |0.15–0.25|."
            else:
                if ce_strikes:
                    message += "📈 Call Options:\n"
                    for strike, delta, iv, ltp, pop in ce_strikes:
                        message += f"CE {strike}: Δ={delta:.3f}, IV={iv:.1f}%, LTP={ltp:.2f}, PoP={pop:.1f}%\n"
                
                if pe_strikes:
                    message += "\n📉 Put Options:\n"
                    for strike, delta, iv, ltp, pop in pe_strikes:
                        message += f"PE {strike}: Δ={delta:.3f}, IV={iv:.1f}%, LTP={ltp:.2f}, PoP={pop:.1f}%\n"

            # Split message if too long
            if len(message) > 4096:
                messages = [message[i:i+4096] for i in range(0, len(message), 4096)]
                for msg in messages:
                    await query.message.reply_text(msg)
            else:
                await query.message.reply_text(message)

        except Exception as e:
            logger.error(f"Error processing option chain for {expiry}: {str(e)}", exc_info=True)
            await query.message.reply_text(f"❌ Error fetching option data: {str(e)}")
    else:
        await query.message.reply_text("❌ Invalid selection.")

async def send_option_chain_update(context: ContextTypes.DEFAULT_TYPE):
    """Sends an automated option chain update."""
    if not await validate_token(context):
        return

    try:
        expiries = get_available_expiries()
        if not expiries:
            await context.bot.send_message(chat_id=CHAT_ID, text="❌ No expiry dates available.")
            return

        expiry = expiries[0][0]
        data = fetch_option_chain_data(expiry)
        if not data:
            await context.bot.send_message(chat_id=CHAT_ID, text=f"❌ No option chain data for expiry: {expiry}")
            return

        spot_price = data.get("data", [{}])[0].get("underlying_spot_price")
        if spot_price is None:
            logger.warning("Spot price not found in data for scheduled update, using fallback.")
            spot_price = 25149.85

        dte = calculate_dte(expiry)
        ce_strikes = []
        pe_strikes = []

        for item in data.get("data", []):
            if item["expiry"] != expiry:
                continue

            strike = item.get("strike_price")
            if strike is None:
                continue

            call = item.get("call_options", {}).get("market_data", {})
            put = item.get("put_options", {}).get("market_data", {})
            call_greeks = item.get("call_options", {}).get("option_greeks", {})
            put_greeks = item.get("put_options", {}).get("option_greeks", {})

            ce_ltp = call.get("ltp", 0)
            pe_ltp = put.get("ltp", 0)
            ce_iv = call_greeks.get("iv", 0.2)
            pe_iv = put_greeks.get("iv", 0.2)

            ce_iv = ce_iv * 100 if ce_iv < 1 else ce_iv
            pe_iv = pe_iv * 100 if pe_iv < 1 else pe_iv

            ce_delta_raw = call_greeks.get("delta")
            pe_delta_raw = put_greeks.get("delta")

            if ce_delta_raw is not None:
                ce_delta = ce_delta_raw
            else:
                ce_delta_iv_for_calc = ce_iv / 100.0 if ce_iv >= 1 else ce_iv
                ce_delta = calculate_black_scholes(spot_price, strike, dte, ce_delta_iv_for_calc, option_type='CE')

            if pe_delta_raw is not None:
                pe_delta = pe_delta_raw
            else:
                pe_delta_iv_for_calc = pe_iv / 100.0 if pe_iv >= 1 else pe_iv
                pe_delta = calculate_black_scholes(spot_price, strike, dte, pe_delta_iv_for_calc, option_type='PE')

            ce_pop = calculate_pop_for_option_writing(spot_price, strike, ce_ltp, ce_iv, dte, option_type='CE')
            pe_pop = calculate_pop_for_option_writing(spot_price, strike, pe_ltp, pe_iv, dte, option_type='PE')

            if 0.15 <= abs(ce_delta) <= 0.25:
                ce_strikes.append((strike, ce_delta, ce_iv, ce_ltp, ce_pop))
            if 0.15 <= abs(pe_delta) <= 0.25:
                pe_strikes.append((strike, pe_delta, pe_iv, pe_ltp, pe_pop))

        ce_strikes.sort(key=lambda x: x[1])
        pe_strikes.sort(key=lambda x: x[1], reverse=True)

        message = f"🔄 Auto Update\nNIFTY 50 Options (Expiry: {expiry}, Spot: {spot_price:.2f})\nStrikes with Delta in |0.15–0.25|:\n\n"

        if not ce_strikes and not pe_strikes:
            message += "No strikes found with delta in |0.15–0.25|."
        else:
            if ce_strikes:
                message += "📈 Call Options:\n"
                for strike, delta, iv, ltp, pop in ce_strikes:
                    message += f"CE {strike}: Δ={delta:.3f}, IV={iv:.1f}%, LTP={ltp:.2f}, PoP={pop:.1f}%\n"
            
            if pe_strikes:
                message += "\n📉 Put Options:\n"
                for strike, delta, iv, ltp, pop in pe_strikes:
                    message += f"PE {strike}: Δ={delta:.3f}, IV={iv:.1f}%, LTP={ltp:.2f}, PoP={pop:.1f}%\n"

        if len(message) > 4096:
            messages = [message[i:i+4096] for i in range(0, len(message), 4096)]
            for msg in messages:
                await context.bot.send_message(chat_id=CHAT_ID, text=msg)
        else:
            await context.bot.send_message(chat_id=CHAT_ID, text=message)
        
        logger.info(f"Sent option chain update.")

    except Exception as e:
        logger.error(f"Error sending option chain update: {str(e)}", exc_info=True)
        try:
            await context.bot.send_message(chat_id=CHAT_ID, text=f"❌ Error sending option chain update: {str(e)}")
        except Exception as send_error:
            logger.error(f"Failed to send option chain error to Telegram: {str(send_error)}")

async def get_market_data(context: ContextTypes.DEFAULT_TYPE):
    """Sends an automated Nifty 50 LTP update."""
    if not await validate_token(context):
        return

    try:
        headers = token_manager.get_headers()
        if not headers:
            return
        
        url = "https://api.upstox.com/v2/market-quote/quotes"
        params = {"instrument_key": "NSE_INDEX|Nifty 50"}
        time_module.sleep(0.1)
        response = token_manager.session.get(url, headers=headers, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        nifty_data = data.get("data", {}).get("NSE_INDEX|Nifty 50", {})
        if nifty_data and "last_price" in nifty_data:
            ltp = nifty_data["last_price"]
            ist = pytz.timezone('Asia/Kolkata')
            message = f"📊 NIFTY 50 LTP: {ltp} (as of {datetime.now(ist).strftime('%Y-%m-%d %H:%M:%S')} IST)"
            await context.bot.send_message(chat_id=CHAT_ID, text=message)
            logger.info(f"Sent market update: {message}")
        else:
            logger.warning("No NIFTY 50 data received")
    except requests.RequestException as e:
        logger.error(f"Upstox API error fetching market data: {e}")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles the /help command."""
    help_text = """
🤖 **NIFTY 50 Options Bot**

Available commands:
• `/start` - Select an expiry to see NIFTY 50 CE/PE deltas, IV, LTP, and PoP
• `/help` - Show this help message
• `/status` - Check bot and API status

Features:
• Interactive expiry selection
• Real-time option chain data
• Delta filtering (|0.15–0.25|)
• Automatic updates every 5 minutes
• Echo messages you send

The bot provides:
• Delta (Δ) values
• Implied Volatility (IV)
• Last Traded Price (LTP)  
• Probability of Profit (PoP) for option writing
"""
    await update.message.reply_text(help_text)

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles the /status command."""
    try:
        # Check Upstox API
        upstox_status = "✅ Connected" if await validate_token(context) else "❌ Failed"
        
        # Check if we have valid token
        token_status = "✅ Valid" if token_manager.access_token else "⚠️ Missing"
        
        # Bot uptime (simple version)
        ist = pytz.timezone('Asia/Kolkata')
        current_time = datetime.now(ist).strftime('%Y-%m-%d %H:%M:%S IST')
        
        status_message = f"""
🤖 **Bot Status Report**

**API Connections:**
• Upstox API: {upstox_status}
• Access Token: {token_status}

**System Info:**
• Current Time: {current_time}
• Environment: {'Cloud' if is_cloud else 'Local'}
• Log File: {log_file}

**Scheduled Jobs:**
• Market Data Updates: Every 5 minutes
• Option Chain Updates: Every 5 minutes
"""
        await update.message.reply_text(status_message)
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error checking status: {str(e)}")

async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Echoes user messages."""
    await update.message.reply_text(f"You said: {update.message.text}")

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles general errors."""
    logger.error(f"Update {update} caused error: {context.error}", exc_info=True)
    if isinstance(context.error, Conflict):
        message = "⚠️ Error: Another instance of this bot is running. Please stop other instances."
    else:
        message = f"❌ An error occurred: {context.error}"

    try:
        if update and update.message:
            await update.message.reply_text(message)
        else:
            await context.bot.send_message(chat_id=CHAT_ID, text=message)
    except Exception as send_error:
        logger.error(f"Failed to send error to Telegram: {str(send_error)}")

def main():
    """Main function to run the bot."""
    try:
        logger.info("🚀 Starting Telegram Bot...")
        logger.info(f"Environment: {'Cloud' if is_cloud else 'Local'}")
        logger.info(f"API Key: {UPSTOX_API_KEY[:10]}...")
        
        # Start health check server for cloud deployments
        if is_cloud and HEALTH_SERVER_AVAILABLE:
            start_health_server()
            logger.info("✅ Health check server started")
        
        application = Application.builder().token(BOT_TOKEN).build()
        
        # Register handlers
        application.add_handler(CommandHandler("start", start))
        application.add_handler(CommandHandler("help", help_command))
        application.add_handler(CommandHandler("status", status_command))
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, echo))
        application.add_handler(CallbackQueryHandler(button_callback))
        application.add_error_handler(error_handler)

        # Schedule jobs
        application.job_queue.run_repeating(get_market_data, interval=300, first=10)
        application.job_queue.run_repeating(send_option_chain_update, interval=300, first=15)

        logger.info("✅ Bot started successfully!")
        application.run_polling(allowed_updates=Update.ALL_TYPES)
        
    except Conflict as e:
        logger.error(f"Bot conflict error: {e}")
        print("❌ Error: Another bot instance is running. Please stop other instances.")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise

if __name__ == '__main__':
    main()