import random
import time
import threading
from apscheduler.schedulers.background import BackgroundScheduler
from bot import InstagramBot
from database import Database


class ScanScheduler:
    def __init__(self, username, password, interval_hours=2):
        self.username = username
        self.password = password
        self.interval_hours = interval_hours
        self.bot = InstagramBot()
        self.db = Database()
        self.db.init()
        self.scheduler = BackgroundScheduler()
        self.is_scanning = False
        self.last_error = None

    def perform_scan(self):
        """Execute a full scan: fetch followers, detect unfollowers and not-following-back."""
        if self.is_scanning:
            print("[SCHEDULER] Scan already in progress, skipping...")
            return {'status': 'skipped', 'message': 'Scan already in progress'}

        self.is_scanning = True
        try:
            # Random delay before scan (anti-detection)
            delay = random.uniform(60, 300)  # 1-5 minutes
            print(f"[SCHEDULER] Waiting {delay:.0f}s before scan (anti-detection)...")
            time.sleep(delay)

            # Login if not already
            if not self.bot.logged_in:
                success = self.bot.login(self.username, self.password)
                if not success:
                    error_msg = "Login failed"
                    self.db.save_scan(0, 0, 0, 0, status='error', error_message=error_msg)
                    self.last_error = error_msg
                    return {'status': 'error', 'message': error_msg}

            # Get previous followers for comparison
            previous_followers = self.db.get_previous_followers()

            # Fetch current data
            current_followers = self.bot.get_followers()
            time.sleep(random.uniform(3, 7))  # Delay between API calls
            current_following = self.bot.get_following()

            # Detect unfollowers (only if we have previous data)
            new_unfollowers = []
            if previous_followers:
                new_unfollowers = InstagramBot.detect_unfollowers(previous_followers, current_followers)
                if new_unfollowers:
                    self.db.save_unfollowers(new_unfollowers)
                    print(f"[SCHEDULER] Detected {len(new_unfollowers)} new unfollowers")

            # Detect not following back
            not_following_back = InstagramBot.detect_not_following_back(current_followers, current_following)
            self.db.save_not_following_back(not_following_back)

            # Save current snapshots
            self.db.save_followers_snapshot(current_followers)
            self.db.save_following_snapshot(current_following)

            # Save scan history
            self.db.save_scan(
                followers_count=len(current_followers),
                following_count=len(current_following),
                new_unfollowers=len(new_unfollowers),
                not_following_back_count=len(not_following_back),
                status='success'
            )

            self.last_error = None
            result = {
                'status': 'success',
                'followers': len(current_followers),
                'following': len(current_following),
                'new_unfollowers': len(new_unfollowers),
                'not_following_back': len(not_following_back)
            }
            print(f"[SCHEDULER] Scan complete: {result}")
            return result

        except Exception as e:
            error_msg = str(e)
            print(f"[SCHEDULER] Scan error: {error_msg}")
            self.db.save_scan(0, 0, 0, 0, status='error', error_message=error_msg)
            self.last_error = error_msg
            return {'status': 'error', 'message': error_msg}
        finally:
            self.is_scanning = False

    def manual_scan(self):
        """Trigger a manual scan without the anti-detection delay."""
        if self.is_scanning:
            return {'status': 'skipped', 'message': 'Scan already in progress'}

        self.is_scanning = True
        try:
            if not self.bot.logged_in:
                success = self.bot.login(self.username, self.password)
                if not success:
                    error_msg = "Login failed"
                    self.db.save_scan(0, 0, 0, 0, status='error', error_message=error_msg)
                    self.last_error = error_msg
                    return {'status': 'error', 'message': error_msg}

            previous_followers = self.db.get_previous_followers()

            current_followers = self.bot.get_followers()
            time.sleep(random.uniform(2, 5))
            current_following = self.bot.get_following()

            new_unfollowers = []
            if previous_followers:
                new_unfollowers = InstagramBot.detect_unfollowers(previous_followers, current_followers)
                if new_unfollowers:
                    self.db.save_unfollowers(new_unfollowers)

            not_following_back = InstagramBot.detect_not_following_back(current_followers, current_following)
            self.db.save_not_following_back(not_following_back)

            self.db.save_followers_snapshot(current_followers)
            self.db.save_following_snapshot(current_following)

            self.db.save_scan(
                followers_count=len(current_followers),
                following_count=len(current_following),
                new_unfollowers=len(new_unfollowers),
                not_following_back_count=len(not_following_back),
                status='success'
            )

            self.last_error = None
            return {
                'status': 'success',
                'followers': len(current_followers),
                'following': len(current_following),
                'new_unfollowers': len(new_unfollowers),
                'not_following_back': len(not_following_back)
            }

        except Exception as e:
            error_msg = str(e)
            self.db.save_scan(0, 0, 0, 0, status='error', error_message=error_msg)
            self.last_error = error_msg
            return {'status': 'error', 'message': error_msg}
        finally:
            self.is_scanning = False

    def start(self):
        """Start the background scheduler."""
        self.scheduler.add_job(
            self.perform_scan,
            'interval',
            hours=self.interval_hours,
            id='instagram_scan',
            replace_existing=True
        )
        self.scheduler.start()
        print(f"[SCHEDULER] Started. Scanning every {self.interval_hours} hours.")

    def stop(self):
        """Stop the background scheduler."""
        self.scheduler.shutdown()
        print("[SCHEDULER] Stopped.")
