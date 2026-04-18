import os
import time
import django
import random
from asgiref.sync import sync_to_async

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'your_project_name.settings')
django.setup()

from bot_engine.models import *# Adjust to your actual model name

shift_cooldowns = {}

class EconomyManager:
    @staticmethod
    @sync_to_async
    def update_munkiebucks(user_id, amount):
        """Adds or removes Munkiebucks from a user profile."""
        profile, created = DiscordUser.objects.get_or_create(discord_id=user_id)
        profile.munkiebucks += amount
        profile.save()
        return profile.munkiebucks

    @staticmethod
    def calculate_payout(roles):
        """Determines payout based on user roles (Tiered System)."""
        if "Clover Charm" in roles:
            return 2500
        elif "Petty Thief" in roles:
            return 1000
        return 500

    @staticmethod
    def get_random_roast(acronym, triggers):
        """The Alpine-style randomizer logic."""
        if acronym in triggers:
            return random.choice(triggers[acronym])
        return None

# Simple in-memory cooldown dict (use Redis later for VPS scale)
shift_cooldowns = {}