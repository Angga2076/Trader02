import os
import time
import hmac
import hashlib
import requests
import telebot
from telebot import types
import matplotlib.pyplot as plt
from datetime import datetime
import logging

# ====== Setup Logging ======
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ====== Konfigurasi ======
API_KEY = os.environ.get("INDODAX_KEY")
API_SECRET = os.environ.get("INDODAX_SECRET")
BOT_TOKEN = os.environ.get("TELEGRAM_TOKEN")
OWNER_ID = int(os.environ.get("OWNER_ID", "123456789"))  # GANTI dengan ID Telegram kamu

BASE_URL = "https://indodax.com"
PAIR = "sol_idr"

# Validasi environment variables
if not BOT_TOKEN:
    logger.error("TELEGRAM_TOKEN tidak ditemukan dalam environment variables")
    exit(1)

bot = telebot.TeleBot(BOT_TOKEN)

# ====== Sign untuk API Indodax ======
def sign(params):
    try:
        if not API_SECRET:
            return None, None
        # Urutkan parameter dan buat query string
        sorted_params = sorted(params.items())
        qs = "&".join([f"{k}={v}" for k, v in sorted_params])
        
        # Buat signature menggunakan HMAC-SHA512
        sig = hmac.new(
            API_SECRET.encode('utf-8'), 
            qs.encode('utf-8'), 
            hashlib.sha512
        ).hexdigest()
        
        logger.debug(f"Query string: {qs}")
        return sig, qs
    except Exception as e:
        logger.error(f"Error saat membuat signature: {e}")
        return None, None

# ====== API Indodax ======
def get_ticker(coin="SOL"):
    try:
        # Untuk ticker gunakan format uppercase tanpa underscore
        ticker_pair = "SOLIDR" if coin == "SOL" else "BTCIDR"
        r = requests.get(f"{BASE_URL}/api/ticker/{ticker_pair}", timeout=10)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"Error mengambil ticker {coin}: {e}")
        return None
    except Exception as e:
        logger.error(f"Error tidak terduga saat mengambil ticker {coin}: {e}")
        return None

def get_sol_price():
    try:
        ticker_pair = "SOLIDR"
        r = requests.get(f"{BASE_URL}/api/ticker/{ticker_pair}", timeout=10)
        r.raise_for_status()
        data = r.json()
        return float(data["ticker"]["last"])
    except requests.exceptions.RequestException as e:
        logger.error(f"Error mengambil harga SOL: {e}")
        return None
    except Exception as e:
        logger.error(f"Error tidak terduga saat mengambil harga SOL: {e}")
        return None
        
def get_btc_price():
    try:
        ticker_pair = "BTCIDR"
        r = requests.get(f"{BASE_URL}/api/ticker/{ticker_pair}", timeout=10)
        r.raise_for_status()
        data = r.json()
        return float(data["ticker"]["last"])
    except requests.exceptions.RequestException as e:
        logger.error(f"Error mengambil harga BTC: {e}")
        return None
    except Exception as e:
        logger.error(f"Error tidak terduga saat mengambil harga BTC: {e}")
        return None

def get_info():
    if not API_KEY or not API_SECRET:
        logger.error("API Key atau Secret tidak ditemukan")
        return {"error": "API credentials tidak tersedia"}
    
    try:
        url = BASE_URL + "/tapi"
        nonce = str(int(time.time() * 1000))  # Gunakan millisecond untuk nonce
        params = {"method": "getInfo", "nonce": nonce}
        
        sig, query_string = sign(params)
        
        if not sig:
            return {"error": "Gagal membuat signature"}
            
        headers = {
            "Key": API_KEY, 
            "Sign": sig,
            "Content-Type": "application/x-www-form-urlencoded"
        }
        
        r = requests.post(url, data=query_string, headers=headers, timeout=10)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"Error mengambil info akun: {e}")
        return {"error": f"Request error: {e}"}
    except Exception as e:
        logger.error(f"Error tidak terduga saat mengambil info: {e}")
        return {"error": f"Unexpected error: {e}"}

def trade(action, amount, price, coin="SOL"):
    if not API_KEY or not API_SECRET:
        return {"error": "API credentials tidak tersedia"}
    
    try:
        url = BASE_URL + "/tapi"
        # Gunakan timestamp dengan presisi yang tepat
        nonce = str(int(time.time() * 1000))  # Gunakan millisecond untuk nonce
        
        # Pilih pair berdasarkan coin
        pair = "sol_idr" if coin == "SOL" else "btc_idr"
        
        params = {
            "method": "trade",
            "nonce": nonce,
            "pair": pair,
            "type": action,       # buy / sell
            "price": str(int(float(price))),       # harga dalam IDR (integer)
            "amount": f"{float(amount):.8f}"  # jumlah coin (8 decimal)
        }
        
        sig, query_string = sign(params)
        
        if not sig:
            return {"error": "Gagal membuat signature"}
            
        headers = {
            "Key": API_KEY, 
            "Sign": sig,
            "Content-Type": "application/x-www-form-urlencoded"
        }
        
        r = requests.post(url, data=query_string, headers=headers, timeout=10)
        logger.info(f"Trade request: {params}")
        logger.info(f"Trade response: {r.text}")
        
        r.raise_for_status()
        return r.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"Error melakukan trade: {e}")
        return {"error": f"Request error: {e}"}
    except Exception as e:
        logger.error(f"Error tidak terduga saat trade: {e}")
        return {"error": f"Unexpected error: {e}"}

# ====== Chart harga sederhana ======
def generate_chart():
    try:
        current_time = int(time.time())
        from_time = current_time - 3600 * 12  # 12 jam yang lalu
        
        url = f"https://indodax.com/tradingview/history?symbol={PAIR}&resolution=15&from={from_time}&to={current_time}"
        r = requests.get(url, timeout=15)
        r.raise_for_status()
        data = r.json()
        
        if "c" not in data or not data["c"]:
            logger.warning("Data chart tidak tersedia")
            return None

        plt.figure(figsize=(10, 6))
        
        # Convert timestamp ke datetime untuk x-axis yang lebih readable
        timestamps = [datetime.fromtimestamp(t) for t in data["t"]]
        
        plt.plot(data["t"], data["c"], label="SOL/IDR", color="purple", linewidth=2)
        plt.title("Harga Solana (12 Jam Terakhir)", fontsize=14, fontweight='bold')
        plt.xlabel("Waktu")
        plt.ylabel("Harga (IDR)")
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.xticks(rotation=45)
        plt.tight_layout()
        
        file_path = "chart.png"
        plt.savefig(file_path, dpi=150, bbox_inches='tight')
        plt.close()
        return file_path
    except requests.exceptions.RequestException as e:
        logger.error(f"Error mengambil data chart: {e}")
        return None
    except Exception as e:
        logger.error(f"Error tidak terduga saat generate chart: {e}")
        return None

# ====== Utility Functions ======
def format_number(num):
    """Format angka dengan koma sebagai pemisah ribuan"""
    try:
        return f"{float(num):,.4f}".rstrip('0').rstrip('.')
    except:
        return str(num)

def create_main_keyboard(coin="SOL"):
    """Buat keyboard utama untuk coin yang dipilih"""
    keyboard = types.InlineKeyboardMarkup()
    coin_emoji = "🟡" if coin == "SOL" else "🟠"
    
    keyboard.add(
        types.InlineKeyboardButton("💰 Cek Saldo", callback_data=f"saldo_{coin.lower()}"),
        types.InlineKeyboardButton("📈 Lihat Chart", callback_data=f"chart_{coin.lower()}")
    )
    keyboard.add(
        types.InlineKeyboardButton("📊 Harga Sekarang", callback_data=f"price_{coin.lower()}"),
        types.InlineKeyboardButton("🔄 Tukar ke IDR", callback_data=f"convert_all_{coin.lower()}")
    )
    keyboard.add(
        types.InlineKeyboardButton("🟢 Beli Rp100k", callback_data=f"buy_100000_{coin.lower()}"),
        types.InlineKeyboardButton("🟢 Beli Rp200k", callback_data=f"buy_200000_{coin.lower()}")
    )
    keyboard.add(
        types.InlineKeyboardButton("🟢 Beli Rp500k", callback_data=f"buy_500000_{coin.lower()}"),
        types.InlineKeyboardButton("🟢 Beli Rp1jt", callback_data=f"buy_1000000_{coin.lower()}")
    )
    keyboard.add(
        types.InlineKeyboardButton("🔴 Jual Rp100k", callback_data=f"sell_100000_{coin.lower()}"),
        types.InlineKeyboardButton("🔴 Jual Rp200k", callback_data=f"sell_200000_{coin.lower()}")
    )
    keyboard.add(
        types.InlineKeyboardButton("🔴 Jual Rp500k", callback_data=f"sell_500000_{coin.lower()}"),
        types.InlineKeyboardButton("🔴 Jual Rp1jt", callback_data=f"sell_1000000_{coin.lower()}")
    )
    
    # Tombol kembali ke pemilihan coin
    keyboard.add(
        types.InlineKeyboardButton("⬅️ Pilih Coin Lain", callback_data="back_to_coin_selection")
    )
    
    return keyboard

# ====== Handler Bot ======
def handle_coin_selection(call, coin):
    """Handler untuk memilih coin (SOL/BTC)"""
    keyboard = create_main_keyboard(coin)
    coin_name = "Solana" if coin == "SOL" else "Bitcoin"
    coin_emoji = "🟡" if coin == "SOL" else "🟠"
    
    message = f"{coin_emoji} *{coin_name} ({coin}) Trading*\n\nBot siap untuk trading {coin}!\nPilih menu di bawah:"
    bot.edit_message_text(message, call.message.chat.id, call.message.message_id, 
                         reply_markup=keyboard, parse_mode='Markdown')

def create_coin_selection_keyboard():
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(
        types.InlineKeyboardButton("🟡 Solana (SOL)", callback_data="coin_sol"),
        types.InlineKeyboardButton("🟠 Bitcoin (BTC)", callback_data="coin_btc")
    )
    return keyboard

@bot.message_handler(commands=["start"])
def start(msg):
    if msg.chat.id != OWNER_ID:
        bot.send_message(msg.chat.id, "❌ Bot pribadi, akses ditolak.")
        logger.warning(f"Akses ditolak untuk user ID: {msg.chat.id}")
        return

    keyboard = create_coin_selection_keyboard()
    welcome_msg = """🚀 *Bot Trading Crypto Indodax*

Selamat datang! Bot ini membantu Anda melakukan trading cryptocurrency di Indodax.

⚠️ *PERINGATAN:*
• Trading crypto memiliki risiko tinggi
• Pastikan API key sudah dikonfigurasi
• Gunakan dengan bijak

Pilih cryptocurrency yang ingin Anda trading:"""

    bot.send_message(msg.chat.id, welcome_msg, reply_markup=keyboard, parse_mode='Markdown')
    logger.info(f"User {msg.chat.id} memulai bot")

@bot.callback_query_handler(func=lambda call: True)
def callback(call):
    if call.message.chat.id != OWNER_ID:
        bot.answer_callback_query(call.id, "❌ Tidak ada akses")
        return

    bot.answer_callback_query(call.id)
    
    try:
        # Handler untuk pemilihan coin
        if call.data == "coin_sol":
            handle_coin_selection(call, "SOL")
        elif call.data == "coin_btc":
            handle_coin_selection(call, "BTC")
        elif call.data == "back_to_coin_selection":
            keyboard = create_coin_selection_keyboard()
            bot.edit_message_text("Pilih cryptocurrency yang ingin Anda trading:", 
                                 call.message.chat.id, call.message.message_id, reply_markup=keyboard)
        
        # Handler untuk SOL (backward compatibility)
        elif call.data == "saldo":
            handle_balance(call, "SOL")
        elif call.data == "chart":
            handle_chart(call, "SOL")
        elif call.data == "price":
            handle_price(call, "SOL")
        elif call.data == "convert_all":
            handle_convert_all(call, "SOL")
        
        # Handler untuk coin-specific actions
        elif call.data.startswith("saldo_"):
            coin = call.data.split("_")[1].upper()
            handle_balance(call, coin)
        elif call.data.startswith("chart_"):
            coin = call.data.split("_")[1].upper()
            handle_chart(call, coin)
        elif call.data.startswith("price_"):
            coin = call.data.split("_")[1].upper()
            handle_price(call, coin)
        elif call.data.startswith("convert_all_"):
            coin = call.data.split("_")[2].upper()
            handle_convert_all(call, coin)
        elif call.data.startswith("confirm_convert_"):
            parts = call.data.split("_")
            amount = float(parts[2])
            coin = parts[3].upper()
            handle_confirm_convert(call, amount, coin)
        elif call.data.startswith("buy_") and "_" in call.data:
            parts = call.data.split("_")
            rupiah = int(parts[1])
            coin = parts[2].upper() if len(parts) > 2 else "SOL"
            handle_buy(call, rupiah, coin)
        elif call.data.startswith("sell_") and "_" in call.data:
            parts = call.data.split("_")
            rupiah = int(parts[1])
            coin = parts[2].upper() if len(parts) > 2 else "SOL"
            handle_sell(call, rupiah, coin)
        
        # Backward compatibility untuk commands tanpa coin suffix
        elif call.data.startswith("buy_"):
            rupiah = int(call.data.split("_")[1])
            handle_buy(call, rupiah, "SOL")
        elif call.data.startswith("sell_"):
            rupiah = int(call.data.split("_")[1])
            handle_sell(call, rupiah, "SOL")
        
        else:
            bot.send_message(call.message.chat.id, "❌ Perintah tidak dikenali")
            
    except Exception as e:
        logger.error(f"Error dalam callback handler: {e}")
        bot.send_message(call.message.chat.id, f"❌ Terjadi error: {str(e)}")

def handle_balance(call, coin="SOL"):
    """Handle pengecekan saldo"""
    bot.edit_message_text("⏳ Mengambil data saldo...", call.message.chat.id, call.message.message_id)
    
    info = get_info()
    
    if "error" in info:
        bot.edit_message_text(f"❌ Error: {info['error']}", call.message.chat.id, call.message.message_id)
        return
    
    if "return" in info and isinstance(info["return"], dict) and "balance" in info["return"]:
        balance = info["return"]["balance"]
        if isinstance(balance, dict):
            sol = format_number(balance.get("sol", "0"))
            btc = format_number(balance.get("btc", "0"))
            idr = format_number(balance.get("idr", "0"))
        else:
            sol = btc = idr = "0"
        
        coin_emoji = "🟡" if coin == "SOL" else "🟠"
        coin_amount = sol if coin == "SOL" else btc
        
        balance_msg = f"""💰 *Saldo Anda:*

{coin_emoji} {coin}: `{coin_amount}`
🟢 SOL: `{sol}`
🟠 BTC: `{btc}`
💴 IDR: `{idr}`

_Update: {datetime.now().strftime('%H:%M:%S')}_"""
        
        keyboard = types.InlineKeyboardMarkup()
        keyboard.add(types.InlineKeyboardButton("🔄 Refresh", callback_data=f"saldo_{coin.lower()}"))
        keyboard.add(types.InlineKeyboardButton("⬅️ Menu Coin", callback_data="back_to_coin_selection"))
        
        bot.edit_message_text(balance_msg, call.message.chat.id, call.message.message_id, 
                             reply_markup=keyboard, parse_mode='Markdown')
    else:
        bot.edit_message_text("❌ Gagal mengambil data saldo", call.message.chat.id, call.message.message_id)

def handle_chart(call, coin="SOL"):
    """Handle pembuatan chart"""
    coin_name = "Solana" if coin == "SOL" else "Bitcoin"
    bot.edit_message_text(f"📈 Generating {coin_name} chart...", call.message.chat.id, call.message.message_id)
    
    chart_file = generate_chart(coin)
    
    if chart_file and os.path.exists(chart_file):
        try:
            with open(chart_file, "rb") as photo:
                bot.send_photo(call.message.chat.id, photo, 
                             caption=f"📈 Chart harga {coin}/IDR (12 jam terakhir)")
            os.remove(chart_file)  # Hapus file setelah dikirim
        except Exception as e:
            logger.error(f"Error mengirim chart: {e}")
            bot.edit_message_text("❌ Gagal mengirim chart", call.message.chat.id, call.message.message_id)
    else:
        bot.edit_message_text("⚠️ Gagal generate chart", call.message.chat.id, call.message.message_id)

def handle_price(call, coin="SOL"):
    """Handle pengecekan harga"""
    coin_name = "Solana" if coin == "SOL" else "Bitcoin"
    coin_emoji = "🟡" if coin == "SOL" else "🟠"
    
    bot.edit_message_text(f"📊 Mengambil harga {coin_name}...", call.message.chat.id, call.message.message_id)
    
    ticker = get_ticker(coin)
    
    if not ticker:
        bot.edit_message_text("❌ Gagal mengambil data harga", call.message.chat.id, call.message.message_id)
        return
    
    try:
        price_idr = float(ticker["ticker"]["last"])
        
        price_msg = f"""📊 *Harga {coin_name} Saat Ini:*

{coin_emoji} {coin}/IDR: `Rp {format_number(price_idr)}`
📈 High 24h: `Rp {format_number(float(ticker["ticker"]["high"]))}`
📉 Low 24h: `Rp {format_number(float(ticker["ticker"]["low"]))}`

_Update: {datetime.now().strftime('%H:%M:%S')}_"""

        keyboard = types.InlineKeyboardMarkup()
        keyboard.add(types.InlineKeyboardButton("🔄 Refresh", callback_data=f"price_{coin.lower()}"))
        keyboard.add(types.InlineKeyboardButton("⬅️ Menu Coin", callback_data="back_to_coin_selection"))
        
        bot.edit_message_text(price_msg, call.message.chat.id, call.message.message_id,
                             reply_markup=keyboard, parse_mode='Markdown')
        
    except Exception as e:
        logger.error(f"Error memproses data harga: {e}")
        bot.edit_message_text("❌ Error memproses data harga", call.message.chat.id, call.message.message_id)

def handle_buy(call, rupiah, coin="SOL"):
    """Handle order beli"""
    coin_name = "Solana" if coin == "SOL" else "Bitcoin"
    coin_emoji = "🟡" if coin == "SOL" else "🟠"
    bot.edit_message_text(f"🟢 Memproses order beli {coin_name} Rp {rupiah:,}...", call.message.chat.id, call.message.message_id)
    
    ticker = get_ticker(coin)
    
    if not ticker:
        bot.edit_message_text("❌ Gagal mengambil data harga untuk order beli", call.message.chat.id, call.message.message_id)
        return
    
    try:
        harga_coin = float(ticker["ticker"]["last"])
        coin_amount = rupiah / harga_coin
        
        # Pastikan jumlah minimum untuk trading berdasarkan API error
        min_idr_amount = 10000  # Minimum 10,000 IDR
        if rupiah < min_idr_amount:
            bot.edit_message_text(f"❌ Minimum order Rp {min_idr_amount:,}", 
                                 call.message.chat.id, call.message.message_id)
            return
        
        res = trade("buy", coin_amount, harga_coin, coin)
        
        if "error" in res:
            error_msg = f"❌ *Error Order Beli:*\n\n`{res['error']}`"
        elif "success" in res and res["success"] == 1:
            success_msg = f"""✅ *Order Beli Berhasil!*

💰 Nominal: `Rp {rupiah:,}`
📈 Harga {coin}: `Rp {format_number(harga_coin)}`
{coin_emoji} Estimasi {coin}: `{format_number(coin_amount)}`

_Order ID: {res.get('return', {}).get('order_id', 'N/A')}_"""
            bot.edit_message_text(success_msg, call.message.chat.id, call.message.message_id, parse_mode='Markdown')
            return
        else:
            error_msg = f"❌ *Order Gagal:*\n\n`{res}`"
        
        bot.edit_message_text(error_msg, call.message.chat.id, call.message.message_id, parse_mode='Markdown')
        
    except Exception as e:
        logger.error(f"Error dalam handle_buy: {e}")
        bot.edit_message_text(f"❌ Error: {str(e)}", call.message.chat.id, call.message.message_id)

def handle_sell(call, rupiah):
    """Handle order jual"""
    bot.edit_message_text(f"🔴 Memproses order jual setara Rp {rupiah:,}...", call.message.chat.id, call.message.message_id)
    
    ticker = get_ticker()
    
    if not ticker:
        bot.edit_message_text("❌ Gagal mengambil data harga untuk order jual", call.message.chat.id, call.message.message_id)
        return
    
    try:
        harga_sol = float(ticker["ticker"]["last"])
        sol_amount = rupiah / harga_sol
        
        # Pastikan jumlah minimum untuk trading SOL
        if sol_amount < 0.01:  # Minimum trade amount untuk SOL
            bot.edit_message_text("❌ Jumlah order terlalu kecil (minimum 0.01 SOL)", 
                                 call.message.chat.id, call.message.message_id)
            return
        
        res = trade("sell", sol_amount, harga_sol)
        
        if "error" in res:
            error_msg = f"❌ *Error Order Jual:*\n\n`{res['error']}`"
        elif "success" in res and res["success"] == 1:
            success_msg = f"""✅ *Order Jual Berhasil!*

💰 Target: `Rp {rupiah:,}`
📉 Harga SOL: `Rp {format_number(harga_sol)}`
🪙 SOL Dijual: `{format_number(sol_amount)}`

_Order ID: {res.get('return', {}).get('order_id', 'N/A')}_"""
            bot.edit_message_text(success_msg, call.message.chat.id, call.message.message_id, parse_mode='Markdown')
            return
        else:
            error_msg = f"❌ *Order Gagal:*\n\n`{res}`"
        
        bot.edit_message_text(error_msg, call.message.chat.id, call.message.message_id, parse_mode='Markdown')
        
    except Exception as e:
        logger.error(f"Error dalam handle_sell: {e}")
        bot.edit_message_text(f"❌ Error: {str(e)}", call.message.chat.id, call.message.message_id)

def handle_convert_all(call):
    """Handle tukar semua SOL ke IDR"""
    bot.edit_message_text("🔄 Mengecek saldo SOL untuk konversi...", call.message.chat.id, call.message.message_id)
    
    # Ambil info saldo
    info = get_info()
    ticker = get_ticker()
    
    if "error" in info or not ticker:
        bot.edit_message_text("❌ Gagal mengambil data saldo atau harga", call.message.chat.id, call.message.message_id)
        return
    
    try:
        if "return" in info and isinstance(info["return"], dict) and "balance" in info["return"]:
            balance = info["return"]["balance"]
            if isinstance(balance, dict):
                sol_balance = float(balance.get("sol", "0"))
            else:
                sol_balance = 0.0
        else:
            sol_balance = 0.0
            
        if sol_balance <= 0:
            bot.edit_message_text("❌ Tidak ada SOL untuk dikonversi", call.message.chat.id, call.message.message_id)
            return
        
        harga_sol = float(ticker["ticker"]["last"])
        estimasi_idr = sol_balance * harga_sol
        
        # Cek minimum amount berdasarkan error API - pastikan saldo cukup
        min_sol_amount = 0.00291036  # Minimum dari API Indodax
        if sol_balance < min_sol_amount:
            bot.edit_message_text(f"❌ Saldo SOL terlalu kecil untuk dijual\n\nMinimum: {min_sol_amount:.8f} SOL\nAnda punya: {sol_balance:.8f} SOL", 
                                 call.message.chat.id, call.message.message_id)
            return
            
        # Pastikan amount yang dikirim ke API tidak kurang dari minimum
        # Gunakan max antara saldo actual dan minimum yang dibutuhkan
        actual_sell_amount = max(sol_balance, min_sol_amount)
        
        # Buat confirmation keyboard
        keyboard = types.InlineKeyboardMarkup()
        keyboard.add(
            types.InlineKeyboardButton("✅ Ya, Tukar Semua", callback_data=f"confirm_convert_{sol_balance}")
        )
        keyboard.add(
            types.InlineKeyboardButton("❌ Batal", callback_data="main_menu")
        )
        
        confirm_msg = f"""🔄 *Konfirmasi Tukar ke IDR*

🪙 SOL yang akan dijual: `{format_number(sol_balance)}`
📈 Harga saat ini: `Rp {format_number(harga_sol)}`
💰 Estimasi IDR diterima: `Rp {format_number(estimasi_idr)}`

⚠️ *Yakin ingin menjual semua SOL?*"""

        bot.edit_message_text(confirm_msg, call.message.chat.id, call.message.message_id,
                             reply_markup=keyboard, parse_mode='Markdown')
        
    except Exception as e:
        logger.error(f"Error dalam handle_convert_all: {e}")
        bot.edit_message_text(f"❌ Error: {str(e)}", call.message.chat.id, call.message.message_id)

def handle_confirm_convert(call, sol_amount):
    """Handle konfirmasi tukar SOL ke IDR"""
    bot.edit_message_text("🔄 Memproses jual semua SOL...", call.message.chat.id, call.message.message_id)
    
    ticker = get_ticker()
    
    if not ticker:
        bot.edit_message_text("❌ Gagal mengambil harga untuk konversi", call.message.chat.id, call.message.message_id)
        return
    
    try:
        harga_sol = float(ticker["ticker"]["last"])
        
        # Pastikan menggunakan minimum amount yang benar
        min_sol_amount = 0.00291036
        actual_sell_amount = max(sol_amount, min_sol_amount)
        
        res = trade("sell", actual_sell_amount, harga_sol)
        
        if "error" in res:
            error_msg = f"❌ *Error Tukar ke IDR:*\n\n`{res['error']}`"
        elif "success" in res and res["success"] == 1:
            estimasi_idr = sol_amount * harga_sol
            success_msg = f"""✅ *Tukar ke IDR Berhasil!*

🪙 SOL Dijual: `{format_number(sol_amount)}`
📉 Harga SOL: `Rp {format_number(harga_sol)}`
💰 IDR Diterima: `Rp {format_number(estimasi_idr)}`

_Order ID: {res.get('return', {}).get('order_id', 'N/A') if isinstance(res.get('return'), dict) else 'N/A'}_

💡 Cek saldo untuk melihat hasil konversi"""
            
            keyboard = types.InlineKeyboardMarkup()
            keyboard.add(types.InlineKeyboardButton("💰 Cek Saldo", callback_data="saldo"))
            keyboard.add(types.InlineKeyboardButton("🏠 Menu Utama", callback_data="main_menu"))
            
            bot.edit_message_text(success_msg, call.message.chat.id, call.message.message_id,
                                 reply_markup=keyboard, parse_mode='Markdown')
            return
        else:
            error_msg = f"❌ *Konversi Gagal:*\n\n`{res}`"
        
        bot.edit_message_text(error_msg, call.message.chat.id, call.message.message_id, parse_mode='Markdown')
        
    except Exception as e:
        logger.error(f"Error dalam handle_confirm_convert: {e}")
        bot.edit_message_text(f"❌ Error: {str(e)}", call.message.chat.id, call.message.message_id)

# Handle main menu callback
@bot.callback_query_handler(func=lambda call: call.data == "main_menu")
def main_menu_callback(call):
    keyboard = create_main_keyboard()
    bot.edit_message_text("🚀 Bot Trading Solana siap!\nPilih menu:", 
                         call.message.chat.id, call.message.message_id, reply_markup=keyboard)

# ====== Error Handler ======
@bot.message_handler(func=lambda message: True)
def handle_all_messages(message):
    if message.chat.id != OWNER_ID:
        bot.send_message(message.chat.id, "❌ Bot pribadi, akses ditolak.")
        return
    
    bot.send_message(message.chat.id, "👋 Gunakan /start untuk memulai bot trading Solana!")

# ====== Run Bot ======
def main():
    logger.info("🤖 Bot Trading Indodax dimulai...")
    logger.info(f"Bot Token: {'✅ OK' if BOT_TOKEN else '❌ MISSING'}")
    logger.info(f"API Key: {'✅ OK' if API_KEY else '❌ MISSING'}")
    logger.info(f"API Secret: {'✅ OK' if API_SECRET else '❌ MISSING'}")
    logger.info(f"Owner ID: {OWNER_ID}")
    
    retry_count = 0
    max_retries = 3
    
    while retry_count < max_retries:
        try:
            logger.info("📡 Memulai polling Telegram...")
            bot.infinity_polling(timeout=20, long_polling_timeout=10, none_stop=True, interval=1)
            break  # Jika polling berhasil, keluar dari loop
        except Exception as e:
            retry_count += 1
            logger.error(f"❌ Error polling (attempt {retry_count}/{max_retries}): {e}")
            
            if retry_count < max_retries:
                wait_time = retry_count * 10  # Incremental backoff
                logger.info(f"⏳ Menunggu {wait_time} detik sebelum retry...")
                time.sleep(wait_time)
            else:
                logger.error("❌ Maksimum retry tercapai. Bot berhenti.")
                break

if __name__ == "__main__":
    main()