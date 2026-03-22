import os
import time
import random
import json
from instagrapi import Client
from instagrapi.exceptions import (
    LoginRequired,
    ChallengeRequired,
    TwoFactorRequired,
    BadPassword,
    PleaseWaitFewMinutes
)


class InstagramBot:
    def __init__(self):
        self.client = Client()
        self.client.delay_range = [2, 5]  # Random delay between requests
        self.session_file = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'data', 'session.json'
        )
        self.logged_in = False
        self.needs_2fa = False
        self.needs_challenge = False  # Login Approval from app
        self._stored_username = None
        self._stored_password = None

    def login(self, username, password):
        """Login to Instagram with session caching."""
        os.makedirs(os.path.dirname(self.session_file), exist_ok=True)
        self._stored_username = username
        self._stored_password = password

        # Try loading existing session first
        if os.path.exists(self.session_file):
            try:
                self.client.load_settings(self.session_file)
                self.client.login(username, password)
                self.client.get_timeline_feed()  # Test if session is valid
                self.logged_in = True
                self.needs_2fa = False
                self.needs_challenge = False
                print("[BOT] Logged in using cached session")
                return True
            except LoginRequired:
                print("[BOT] Cached session expired, logging in fresh...")
                old_session = self.client.get_settings()
                self.client.set_settings({})
                self.client.set_uuids(old_session["uuids"])
            except Exception as e:
                print(f"[BOT] Session load failed: {e}")
                # Reset client for fresh attempt
                self.client = Client()
                self.client.delay_range = [2, 5]

        # Fresh login
        try:
            self.client.login(username, password)
            self.client.dump_settings(self.session_file)
            self.logged_in = True
            self.needs_2fa = False
            self.needs_challenge = False
            print("[BOT] Fresh login successful")
            return True
        except BadPassword:
            print("[BOT] Error: Bad password")
            return False
        except ChallengeRequired:
            print("[BOT] Challenge required — approve login from your Instagram app, then click 'Retry Login' in dashboard")
            self.needs_challenge = True
            self.needs_2fa = False
            return False
        except TwoFactorRequired:
            print("[BOT] Two-factor authentication required. Waiting for verification code...")
            self.needs_2fa = True
            self.needs_challenge = False
            return False
        except PleaseWaitFewMinutes:
            print("[BOT] Error: Rate limited. Please wait a few minutes.")
            return False
        except Exception as e:
            print(f"[BOT] Login error: {e}")
            return False

    def retry_login(self):
        """Retry login after user approved the challenge on their phone."""
        if not self._stored_username or not self._stored_password:
            print("[BOT] No stored credentials to retry")
            return False

        print("[BOT] Retrying login after challenge approval...")
        # Reset client entirely for a clean retry
        self.client = Client()
        self.client.delay_range = [2, 5]
        self.needs_challenge = False
        self.needs_2fa = False

        # Delete old session for clean login
        if os.path.exists(self.session_file):
            os.remove(self.session_file)

        return self.login(self._stored_username, self._stored_password)

    def login_2fa(self, verification_code):
        """Complete login with 2FA verification code."""
        if not self.needs_2fa:
            print("[BOT] 2FA not required")
            return False

        try:
            result = self.client.two_factor_login(verification_code)
            self.client.dump_settings(self.session_file)
            self.logged_in = True
            self.needs_2fa = False
            print("[BOT] 2FA login successful")
            return True
        except Exception as e:
            print(f"[BOT] 2FA login error: {e}")
            return False

    def get_followers(self):
        """Get list of followers for the logged-in account."""
        if not self.logged_in:
            raise Exception("Not logged in")

        try:
            user_id = self.client.user_id
            followers = self.client.user_followers(user_id)

            # Add small random delay for safety
            time.sleep(random.uniform(1, 3))

            result = []
            for uid, user_info in followers.items():
                result.append({
                    'user_id': str(uid),
                    'username': user_info.username,
                    'full_name': user_info.full_name or '',
                    'profile_pic_url': str(user_info.profile_pic_url) if user_info.profile_pic_url else ''
                })

            print(f"[BOT] Fetched {len(result)} followers")
            return result
        except PleaseWaitFewMinutes:
            print("[BOT] Rate limited while fetching followers")
            raise
        except Exception as e:
            print(f"[BOT] Error fetching followers: {e}")
            raise

    def get_following(self):
        """Get list of accounts the logged-in user follows."""
        if not self.logged_in:
            raise Exception("Not logged in")

        try:
            user_id = self.client.user_id
            following = self.client.user_following(user_id)

            time.sleep(random.uniform(1, 3))

            result = []
            for uid, user_info in following.items():
                result.append({
                    'user_id': str(uid),
                    'username': user_info.username,
                    'full_name': user_info.full_name or '',
                    'profile_pic_url': str(user_info.profile_pic_url) if user_info.profile_pic_url else ''
                })

            print(f"[BOT] Fetched {len(result)} following")
            return result
        except PleaseWaitFewMinutes:
            print("[BOT] Rate limited while fetching following")
            raise
        except Exception as e:
            print(f"[BOT] Error fetching following: {e}")
            raise

    @staticmethod
    def detect_unfollowers(previous_followers, current_followers):
        """Compare previous and current followers to find who unfollowed."""
        previous_ids = {f['user_id'] for f in previous_followers}
        current_ids = {f['user_id'] for f in current_followers}

        unfollowed_ids = previous_ids - current_ids

        previous_map = {f['user_id']: f for f in previous_followers}
        unfollowers = [previous_map[uid] for uid in unfollowed_ids if uid in previous_map]

        return unfollowers

    @staticmethod
    def detect_not_following_back(followers, following):
        """Find accounts you follow but who don't follow you back."""
        follower_ids = {f['user_id'] for f in followers}

        not_following_back = [
            f for f in following
            if f['user_id'] not in follower_ids
        ]

        return not_following_back
