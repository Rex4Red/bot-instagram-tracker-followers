import sqlite3
import os
import json
from datetime import datetime


class Database:
    def __init__(self, db_path=None):
        if db_path is None:
            data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
            os.makedirs(data_dir, exist_ok=True)
            db_path = os.path.join(data_dir, 'instagram.db')
        self.db_path = db_path

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def init(self):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS followers_snapshot (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                username TEXT NOT NULL,
                full_name TEXT DEFAULT '',
                profile_pic_url TEXT DEFAULT '',
                snapshot_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS following_snapshot (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                username TEXT NOT NULL,
                full_name TEXT DEFAULT '',
                profile_pic_url TEXT DEFAULT '',
                snapshot_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS unfollowers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                username TEXT NOT NULL,
                full_name TEXT DEFAULT '',
                profile_pic_url TEXT DEFAULT '',
                detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_dismissed INTEGER DEFAULT 0
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS not_following_back (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                username TEXT NOT NULL,
                full_name TEXT DEFAULT '',
                profile_pic_url TEXT DEFAULT '',
                detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_dismissed INTEGER DEFAULT 0
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS scan_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scan_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                followers_count INTEGER DEFAULT 0,
                following_count INTEGER DEFAULT 0,
                new_unfollowers INTEGER DEFAULT 0,
                not_following_back_count INTEGER DEFAULT 0,
                status TEXT DEFAULT 'success',
                error_message TEXT DEFAULT ''
            )
        ''')

        conn.commit()
        conn.close()

    # --- Snapshot Operations ---

    def save_followers_snapshot(self, followers):
        conn = self.get_connection()
        cursor = conn.cursor()
        now = datetime.now().isoformat()

        cursor.execute('DELETE FROM followers_snapshot')

        for f in followers:
            cursor.execute('''
                INSERT INTO followers_snapshot (user_id, username, full_name, profile_pic_url, snapshot_time)
                VALUES (?, ?, ?, ?, ?)
            ''', (str(f['user_id']), f['username'], f.get('full_name', ''), f.get('profile_pic_url', ''), now))

        conn.commit()
        conn.close()

    def save_following_snapshot(self, following):
        conn = self.get_connection()
        cursor = conn.cursor()
        now = datetime.now().isoformat()

        cursor.execute('DELETE FROM following_snapshot')

        for f in following:
            cursor.execute('''
                INSERT INTO following_snapshot (user_id, username, full_name, profile_pic_url, snapshot_time)
                VALUES (?, ?, ?, ?, ?)
            ''', (str(f['user_id']), f['username'], f.get('full_name', ''), f.get('profile_pic_url', ''), now))

        conn.commit()
        conn.close()

    def get_previous_followers(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT user_id, username, full_name, profile_pic_url FROM followers_snapshot')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    # --- Unfollowers ---

    def save_unfollowers(self, unfollowers):
        conn = self.get_connection()
        cursor = conn.cursor()
        now = datetime.now().isoformat()

        for u in unfollowers:
            cursor.execute('SELECT id FROM unfollowers WHERE user_id = ? AND is_dismissed = 0', (str(u['user_id']),))
            if not cursor.fetchone():
                cursor.execute('''
                    INSERT INTO unfollowers (user_id, username, full_name, profile_pic_url, detected_at)
                    VALUES (?, ?, ?, ?, ?)
                ''', (str(u['user_id']), u['username'], u.get('full_name', ''), u.get('profile_pic_url', ''), now))

        conn.commit()
        conn.close()

    def get_unfollowers(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, user_id, username, full_name, profile_pic_url, detected_at
            FROM unfollowers WHERE is_dismissed = 0
            ORDER BY detected_at DESC
        ''')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def dismiss_unfollower(self, unfollower_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE unfollowers SET is_dismissed = 1 WHERE id = ?', (unfollower_id,))
        conn.commit()
        conn.close()

    # --- Not Following Back ---

    def save_not_following_back(self, users):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('DELETE FROM not_following_back')

        now = datetime.now().isoformat()
        for u in users:
            cursor.execute('''
                INSERT INTO not_following_back (user_id, username, full_name, profile_pic_url, detected_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (str(u['user_id']), u['username'], u.get('full_name', ''), u.get('profile_pic_url', ''), now))

        conn.commit()
        conn.close()

    def get_not_following_back(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, user_id, username, full_name, profile_pic_url, detected_at
            FROM not_following_back
            ORDER BY username ASC
        ''')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    # --- Scan History ---

    def save_scan(self, followers_count, following_count, new_unfollowers, not_following_back_count, status='success', error_message=''):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO scan_history (followers_count, following_count, new_unfollowers, not_following_back_count, status, error_message)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (followers_count, following_count, new_unfollowers, not_following_back_count, status, error_message))
        conn.commit()
        conn.close()

    def get_scan_history(self, limit=50):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, scan_time, followers_count, following_count, new_unfollowers, not_following_back_count, status, error_message
            FROM scan_history
            ORDER BY scan_time DESC
            LIMIT ?
        ''', (limit,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    # --- Stats ---

    def get_stats(self):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT COUNT(*) as count FROM followers_snapshot')
        followers_count = cursor.fetchone()['count']

        cursor.execute('SELECT COUNT(*) as count FROM following_snapshot')
        following_count = cursor.fetchone()['count']

        cursor.execute('SELECT COUNT(*) as count FROM unfollowers WHERE is_dismissed = 0')
        unfollowers_count = cursor.fetchone()['count']

        cursor.execute('SELECT COUNT(*) as count FROM not_following_back')
        not_following_back_count = cursor.fetchone()['count']

        cursor.execute('SELECT scan_time FROM scan_history ORDER BY scan_time DESC LIMIT 1')
        last_scan_row = cursor.fetchone()
        last_scan = last_scan_row['scan_time'] if last_scan_row else None

        conn.close()

        return {
            'followers_count': followers_count,
            'following_count': following_count,
            'unfollowers_count': unfollowers_count,
            'not_following_back_count': not_following_back_count,
            'last_scan': last_scan
        }
