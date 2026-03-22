import os
import sys
import threading
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv

# Load .env from project root
dotenv_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env')
load_dotenv(dotenv_path)

from database import Database
from scheduler import ScanScheduler

app = Flask(__name__, static_folder='../frontend')
CORS(app)

# Initialize database
db = Database()
db.init()

# Initialize scheduler
IG_USERNAME = os.getenv('IG_USERNAME', '')
IG_PASSWORD = os.getenv('IG_PASSWORD', '')
SCAN_INTERVAL = int(os.getenv('SCAN_INTERVAL_HOURS', '2'))

scan_scheduler = ScanScheduler(IG_USERNAME, IG_PASSWORD, interval_hours=SCAN_INTERVAL)


# --- Serve Frontend ---

@app.route('/')
def index():
    return send_from_directory(app.static_folder, 'index.html')


@app.route('/css/<path:filename>')
def serve_css(filename):
    return send_from_directory(os.path.join(app.static_folder, 'css'), filename)


@app.route('/js/<path:filename>')
def serve_js(filename):
    return send_from_directory(os.path.join(app.static_folder, 'js'), filename)


@app.route('/assets/<path:filename>')
def serve_assets(filename):
    return send_from_directory(os.path.join(app.static_folder, 'assets'), filename)


# --- API Endpoints ---

@app.route('/api/stats')
def api_stats():
    """Get dashboard summary stats."""
    stats = db.get_stats()
    stats['is_scanning'] = scan_scheduler.is_scanning
    stats['last_error'] = scan_scheduler.last_error
    stats['scan_interval_hours'] = SCAN_INTERVAL
    stats['needs_2fa'] = scan_scheduler.bot.needs_2fa
    stats['needs_challenge'] = scan_scheduler.bot.needs_challenge
    stats['is_logged_in'] = scan_scheduler.bot.logged_in
    return jsonify(stats)


@app.route('/api/unfollowers')
def api_unfollowers():
    """Get list of accounts that unfollowed."""
    unfollowers = db.get_unfollowers()
    return jsonify(unfollowers)


@app.route('/api/not-following-back')
def api_not_following_back():
    """Get list of accounts not following back."""
    users = db.get_not_following_back()
    return jsonify(users)


@app.route('/api/scan-history')
def api_scan_history():
    """Get scan history."""
    limit = request.args.get('limit', 50, type=int)
    history = db.get_scan_history(limit)
    return jsonify(history)


@app.route('/api/scan', methods=['POST'])
def api_trigger_scan():
    """Trigger a manual scan."""
    if scan_scheduler.is_scanning:
        return jsonify({'status': 'error', 'message': 'Scan already in progress'}), 409

    def run_scan():
        scan_scheduler.manual_scan()

    thread = threading.Thread(target=run_scan)
    thread.daemon = True
    thread.start()

    return jsonify({'status': 'started', 'message': 'Scan started in background'})


@app.route('/api/dismiss-unfollower/<int:unfollower_id>', methods=['POST'])
def api_dismiss_unfollower(unfollower_id):
    """Dismiss an unfollower from the list."""
    db.dismiss_unfollower(unfollower_id)
    return jsonify({'status': 'success'})


@app.route('/api/auth/status')
def api_auth_status():
    """Check authentication status."""
    return jsonify({
        'is_logged_in': scan_scheduler.bot.logged_in,
        'needs_2fa': scan_scheduler.bot.needs_2fa,
        'needs_challenge': scan_scheduler.bot.needs_challenge,
        'username': IG_USERNAME
    })


@app.route('/api/auth/retry', methods=['POST'])
def api_auth_retry():
    """Retry login after user approved the challenge on their phone."""
    success = scan_scheduler.bot.retry_login()
    if success:
        # Start first scan after successful login
        def first_scan():
            scan_scheduler.manual_scan()
        thread = threading.Thread(target=first_scan)
        thread.daemon = True
        thread.start()
        return jsonify({'status': 'success', 'message': 'Login successful! Running first scan...'})
    elif scan_scheduler.bot.needs_challenge:
        return jsonify({'status': 'challenge', 'message': 'Instagram still requires approval. Check your app and try again.'})
    elif scan_scheduler.bot.needs_2fa:
        return jsonify({'status': '2fa_required', 'message': 'Now 2FA code is needed'})
    else:
        return jsonify({'status': 'error', 'message': 'Login failed. Check credentials or try again later.'}), 401

@app.route('/api/auth/2fa', methods=['POST'])
def api_auth_2fa():
    """Submit 2FA verification code."""
    data = request.get_json()
    code = data.get('code', '').strip()

    if not code:
        return jsonify({'status': 'error', 'message': 'Verification code required'}), 400

    success = scan_scheduler.bot.login_2fa(code)
    if success:
        # Start first scan after successful login
        def first_scan():
            scan_scheduler.manual_scan()
        thread = threading.Thread(target=first_scan)
        thread.daemon = True
        thread.start()
        return jsonify({'status': 'success', 'message': 'Login successful! First scan started.'})
    else:
        return jsonify({'status': 'error', 'message': 'Invalid verification code. Try again.'}), 401


@app.route('/api/auth/login', methods=['POST'])
def api_auth_login():
    """Trigger initial login attempt."""
    success = scan_scheduler.bot.login(IG_USERNAME, IG_PASSWORD)
    if success:
        return jsonify({'status': 'success', 'message': 'Logged in!'})
    elif scan_scheduler.bot.needs_challenge:
        return jsonify({'status': 'challenge', 'message': 'Approve login from your Instagram app'})
    elif scan_scheduler.bot.needs_2fa:
        return jsonify({'status': '2fa_required', 'message': 'Enter your 2FA verification code'})
    else:
        return jsonify({'status': 'error', 'message': 'Login failed'}), 401


if __name__ == '__main__':
    port = int(os.getenv('FLASK_PORT', '5000'))

    # Start scheduler
    print(f"[APP] Starting Instagram Follower Monitor on port {port}")
    print(f"[APP] Username: {IG_USERNAME}")
    print(f"[APP] Scan interval: every {SCAN_INTERVAL} hours")
    scan_scheduler.start()

    # Attempt initial login (may trigger 2FA)
    def attempt_login():
        import time
        time.sleep(2)
        print("[APP] Attempting initial login...")
        success = scan_scheduler.bot.login(IG_USERNAME, IG_PASSWORD)
        if success:
            print("[APP] Login successful! Running initial scan...")
            scan_scheduler.manual_scan()
        elif scan_scheduler.bot.needs_2fa:
            print("[APP] 2FA required. Please enter verification code in the dashboard.")
        else:
            print("[APP] Login failed. Check credentials in .env")

    login_thread = threading.Thread(target=attempt_login)
    login_thread.daemon = True
    login_thread.start()

    try:
        app.run(host='0.0.0.0', port=port, debug=False)
    except KeyboardInterrupt:
        scan_scheduler.stop()
