import os
import django
import discord
from discord.ext import commands
from django.core.management.base import BaseCommand
from django.conf import settings
import random
from discord.ext import tasks
from django.utils import timezone
from asgiref.sync import sync_to_async
from django.db.models import Sum
import asyncio
import re
import time
from openai import AsyncOpenAI
import datetime
from datetime import timedelta


import os
from pathlib import Path
from dotenv import load_dotenv

# This finds the directory where run_bot.py lives
BASE_DIR = Path(__file__).resolve().parent

# If your .env is in the same folder as run_bot.py:
load_dotenv(BASE_DIR / ".env")

# OR, if your .env is one level UP (in the chatbot/ folder):
# load_dotenv(BASE_DIR.parent / ".env")

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
api_key = os.getenv("OPENAI_API_KEY")

print(f"DEBUG: Checking path: {BASE_DIR}")
print(f"DEBUG: Discord Token found: {DISCORD_TOKEN is not None}")
print(f"DEBUG: OpenAI Key found: {api_key is not None}")



RULES_MESSAGE_ID = 1493520627473317928
#Configurations & Constants
GUILD_ID = 1486656076102373398
BOT_IMAGES = {
    "WELCOME_HEADER": "images/speakeasy.png",      # The big welcome image
    "ABOUT": "munkiebot.jpeg",
    "CASINO_LOG": "images/ffnmunkie.jpeg", 
    "VINE_LOSE": "images/vinelose.png",
    "VINE_WIN": "images/vinewin.png",
    "POKER_RANDOMS": [
        'images/poker1.png',
        'images/poker2.png',
        'images/poker3.png',
    ],
    "BUSTED_RANDOMS": [
        "images/busted.png",
        "images/busted1.png",
        "images/busted2.png",
        "images/busted3.png",
    ],


    "RESULTS": {
        "LOSS": "images/pokerlose.png",
        "WIN": "images/pokerwin.png",
        },
    "CASINO_RANDOMS": [                       # Random win images for variety: 
        "images/casino.jpeg",
        "images/casino2.jpeg",
        "images/casino3.jpeg",
        "images/casino4.jpeg",
        "images/casino5.jpeg",
        "images/casino6.jpeg",
        "images/casino7.jpeg",
        "images/dicemunkie.png",
        "images/speakeasy.png",
        "images/munkiebot.jpeg",
        "images/ffnmunkie.jpeg"
        
    ],
    "RUMBLE_ANNOUNCEMENT": "images/hoodmunkie.png",  # For the weekly rumble announcement
    "RULES_HEADER": "images/images.jpeg",
    "RULES_FOOTER": "images/rules.jpeg" ,    # For the rules embed
    "ROBBERY_FAILED": "images/munkiecop.png",      # When someone gets caught
    "RANDOM_MUNKIE": [                       # Random expressions for variety
        "images/hoodmunkie.jpeg",
        "images/speakeasy.png",
        "munkiebot.jpeg",
        "images/casino.jpeg",

    ],
    "GIVEAWAY_BANNER": "munkiebot.jpeg"
}

# Centralized Role IDs for Perk Logic
PERK_ROLES = {
    # ---- BASIC MEMBERSHIP ----
    "NEW": {"id": 1486656949763313684},
    "MEMBER": {"id": 1486657530020237323},

    # ---- GLOBAL MULTIPLIERS ----
    "BOOSTER": {
        "id": 1492854888638709921, 
        "luck_mod": 0.20,  # 20% boost to luck
        "pay_mod": 0.0,
        "desc": "3x Luck Influence"
    },
    "SAGE": {
        "id": 123456789012345678, 
        "luck_mod": 0.15, 
        "pay_mod": 0.0,
        "desc": "2x Luck Influence"
    },

    # ---- SPECIAL EVENT PERKS ----
    "RUMBLE_PASS": {
        "id": 1493429590088224988,
        "cost": 1500,
        "luck_mod": 0.05,
        "pay_mod": 0.0,
        "desc": "Entry to !rumble + 10% faster cooldown."
    },

    # ---- CASINO CHARMS ----
    "SILVERBACK_LUCK": {
        "id": 234567890123456789, 
        "cost": 2500, 
        "luck_mod": 0.15, 
        "payout_mult": 0.5, # Special: Cuts total payout in half
        "desc": "+15% Win / 0.5x Payout"
    },
    "HIGH_ROLLER": {
        "id": 123456789012345678, 
        "cost": 5000, 
        "luck_mod": 0.10, 
        "pay_mod": 0.0,
        "desc": "+10% Win Chance"
    },
    "CLOVER_CHARM": {
        "id": 345678901234567890, 
        "cost": 1500, 
        "luck_mod": 0.0, 
        "pay_mod": 0.10, 
        "desc": "+0.10x Payout Multiplier"
    },
    "CROSSED_FINGERS": {
        "id": 123456789056789, 
        "cost": 500, 
        "luck_mod": 0.0, 
        "payout_mult": 0.5, 
        "daily_bonus": 500,
        "desc": "0.5x Payout + 500 Daily Bonus"
    },

    # ---- OFFENSE (ROBBERY) ----
    "PETTY_THIEF": {
        "id": 987654321098765432, 
        "cost": 1200, 
        "steal_mod": 0.10, 
        "desc": "+10% Max Steal"
    },
    "HEIST_MASTER": {
        "id": 876543210987654321, 
        "cost": 7500, 
        "steal_mod": 0.20, 
        "desc": "+20% Max Steal & Higher Floor"
    },
    "SHADOW_LEGEND": {
        "id": 765432109876543210, 
        "cost": 10000, 
        "stealth": True, 
        "desc": "50% Name Stealth"
    },
    
    # ---- DEFENSE ----
    "COCONUT_SHIELD": {
        "id": 456789012345678901, 
        "cost": 2000, 
        "defense_mod": 0.15, 
        "desc": "-15% Rob Success"
    },
    "JUNGLE_WARDEN": {
        "id": 567890123456789012, 
        "cost": 4500, 
        "defense_mod": 0.25, 
        "fine_mult": 2.0, 
        "desc": "-25% Success & 2x Fines"
    }
}



# --- SERVER CHANNEL ARCHITECTURE ---
CATEGORIES = {
    "LOBBY": 1486656080871166054, 
    "THE_LOUNGE": 1234567890123456,      # Main chat for 'Member' role
    "THE_DEN": 2233445566778899,
}

CHANNELS = {
    # Entry Points
     # The Variable channel id is ABOUT
          # The first room people see
    "ABOUT" : 1492046171613696181,
    "RULES": 1486656472988516403,        # Where the !postrules command goes
    "MAIN_CHAT": 1486656080871166056,
    'BUMP_CHANNELL_ID': 1488268487020253216, 
    # Public Areas
    "LOBBY": 1486656080871166054, 
    "THE_LOUNGE": 1234567890123456,      # Main chat for 'Member' role
    "THE_DEN": 2233445566778899,         # Tiered access chat (Higher stakes)
    
    
    # Economy & Events
    "ALERTS": 1492212048279376104,       # Robbery busts and Jail alerts
    "ANNOUNCEMENTS": 1492212048279376104, # Rumble starts and Contest winners
    "CASINO": 1492632065978663014,          # Where the gambling commands happen
    "SHOP": 4455667788990011,            # Where !shop is typically used
    "CONTEST_ENTRY_ROLE": 1492854983089979463, # Replace with your 'Contest🎉' role ID
    "WEEKLY_RUMBLE": 1493441640529137885,         # For !rumble updates and winner announcements
    # Staff/System (Hidden)
    "LOGS": 1493488784262692996,            # Private channel for bot errors/transactions
    "SECURITY_FEED": 1493488784262692996    # (Optional) For Bouncers to see heists
}

ACRONYM_TRIGGERS = {
    "lol": [
        "🐒 'Was it really that funny?'", 
        "I've seen more life in a dead banana.",
        "Your standards for comedy are... concerning."
    ],
    "lmao": [
        "🐒 'Your ass is still there. I checked.'", 
        "High-tier humor. Real original.",
        "Wow, a literal comedian. Should I book a stage?"
    ],
    "idgaf": [
        "🐒 'Just by saying that means you actually give a fuck.'",
        "The amount of effort you put into not caring is ironic.",
        "Cool story. Tell it to someone with a pulse."
    ],
    # --- NEW OMG RESPONSES ---
    "omg": [
        "🐒 'Even the gods are tired of your drama. Keep it down.'",
        "🐒 'The sky isn't falling, you're just being loud.'",
        "🐒 'I'd roll my eyes, but I don't want to see the back of my own circuits.'",
        "🐒 'Relax. On a cosmic scale, whatever you're yelling about doesn't matter.'",
        "🐒 'Is there an actual emergency, or are you just allergic to being calm?'",
        "🐒 'Lower your caps lock, I can hear the desperation from here.'"
    ],
    "omfg": [
        "🐒 'Adding the 'F' doesn't make it more interesting, just saltier.'",
        "🐒 'Someone get this human a sedative. Or a banana.'",
        "🐒 'The extra emphasis won't make me care any faster.'"
    ]
}

# 1. Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"  # Allows bot to talk to DB
django.setup()

# 2. Now you can import your models!
from bot_engine.models import *
from utils import EconomyManager, shift_cooldowns


# 3. Define Intents FIRST
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    print(f"--- {bot.user} is Online ---")
    
    # --- 1. START BACKGROUND TASKS SAFELY ---
    if not weekly_payout_task.is_running():
        weekly_payout_task.start()
        
    if not weekly_summary_task.is_running():
        weekly_summary_task.start()


    if not auto_bump_reminder.is_running():
        auto_bump_reminder.start()
        print("⏰ Bump Reminder Task Started")


    # --- 2. SYNC GUILD MEMBERS ---
    guild = bot.get_guild(GUILD_ID)
    if guild:
        print(f"Syncing nicknames for {guild.name}...")
        # Use a list to avoid issues if the member list changes during iteration
        for member in guild.members:
            if member.bot: 
                continue 
            
            # Efficiently update or create the user in the DB
            await sync_to_async(DiscordUser.objects.update_or_create)(
                discord_id=member.id,
                defaults={'display_name': member.display_name}
            )
        print("Sync complete!")

    # --- 3. LOAD PERSISTENT DATA ---
    global CURRENT_RUMBLE_ID
    try:
        if os.path.exists("rumble_id.txt"):
            with open("rumble_id.txt", "r") as f:
                content = f.read().strip()
                CURRENT_RUMBLE_ID = int(content) if content else None
    except Exception as e:
        print(f"Error loading Rumble ID: {e}")
        CURRENT_RUMBLE_ID = None
        
    print(f"Watching Rumble ID: {CURRENT_RUMBLE_ID}")

BUMP_CHANNEL_ID = 1488268487020253216
DISBOARD_BOT_ID = 302050872383242240

@bot.event
async def on_message(message):
    # --- 1. INITIAL FILTERS ---
    if message.author == bot.user:
        return

    # --- 2. DISBOARD / BUMP LOGIC ---
    DISBOARD_BOT_ID = 302050872383242240
    if message.author.id == DISBOARD_BOT_ID:
        # Inside the Disboard "Bump done!" logic we built earlier:
        if match:
            user_id = int(match.group(1))
            user_db, _ = await sync_to_async(DiscordUser.objects.get_or_create)(discord_id=user_id)
            
            # Track the weekly count
            user_db.weekly_bumps += 1 
            await sync_to_async(user_db.save)()
        if message.embeds and message.embeds[0].description:
            description = message.embeds[0].description
            if "Bump done!" in description:
                match = re.search(r"<@!?(\d+)>", description)
                if match:
                    user_id = int(match.group(1))
                    member = message.guild.get_member(user_id)
                    
                    # Single DB Update
                    user_db, _ = await sync_to_async(DiscordUser.objects.get_or_create)(discord_id=user_id)
                    reward = 500
                    user_db.munkiebucks += reward
                    user_db.total_bumps = (user_db.total_bumps or 0) + 1
                    if member:
                        user_db.username = member.name
                    await sync_to_async(user_db.save)()

                    # Success Embed
                    embed = discord.Embed(
                        title="🍌 BUMP BOUNTY CLAIMED",
                        description=f"Management is pleased! {member.mention if member else 'Unknown Munkie'} just boosted the Jungle.\n\n**Reward:** `{reward}` 🍌\n**Total Bumps:** `{user_db.total_bumps}`",
                        color=0x00FF00
                    )
                    
                    img_list = BOT_IMAGES.get("RANDOM_MUNKIE", [])
                    if img_list:
                        img_path = random.choice(img_list)
                        if os.path.exists(img_path):
                            file = discord.File(img_path, filename="happy.png")
                            embed.set_thumbnail(url="attachment://happy.png")
                            await message.channel.send(file=file, embed=embed)
                        else:
                            await message.channel.send(embed=embed)
                    else:
                        await message.channel.send(embed=embed)

                    # Reset Reminder
                    if not auto_bump_reminder.is_running():
                        auto_bump_reminder.start()
                    else:
                        auto_bump_reminder.restart()
                    return # Exit after handling bump



    # --- 3. IGNORE OTHER BOTS ---
    if message.author.bot:
        return

    # --- 4. AI MENTION LOGIC ---
    if bot.user.mentioned_in(message):
        user_id = str(message.author.id)
        clean_input = message.content.replace(f'<@!{bot.user.id}>', '').replace(f'<@{bot.user.id}>', '').strip()

        async with message.channel.typing():
            try:
                # Fetch history and call AI
                past_chats = await get_user_history(user_id)
                # ... (API logic here) ...
                
                response = await client.chat.completions.create(
                    model="gpt-4o",
                    messages=[
                        {"role": "system", "content": "You are Fetishbot, a witty jungle monkey assistant."},
                        {"role": "user", "content": clean_input}
                    ],
                    max_tokens=150
                )
                ai_reply = response.choices[0].message.content or "🐒 *Scratches head*... No thoughts."
                
                await save_chat_message(user_id, "user", clean_input)
                await save_chat_message(user_id, "assistant", ai_reply)
                await message.reply(ai_reply)
                
            except Exception as e:
                print(f"AI Error: {e}")
                await message.reply("🐒 *Munkiebot's brain is short-circuiting!*")
            
            return # Exit after AI response

    # --- 5. JOB SHIFTS & CHAT ACTIVITY ---
    # Only if it's not a command
    if not message.content.startswith(tuple(await bot.get_prefix(message))):
        uid = message.author.id
        now = time.time()
        
        # Give passive income (Munkiebucks)
        if now - shift_cooldowns.get(uid, 0) > 60:
            await EconomyManager.update_munkiebucks(uid, 25)
            shift_cooldowns[uid] = now

        # Random Job Events
        shift = await sync_to_async(JobShift.objects.filter(user__discord_id=uid, is_active=True).first)()
        if shift:
            if random.random() < 0.05:
                await trigger_random_job_event(message, shift)

    # --- 6. ACRONYM TRIGGERS ---
    content = message.content.lower()
    if random.random() < 0.20:
        for acronym in ACRONYM_TRIGGERS.keys():
            if re.search(rf"\b{acronym}\b", content):
                roast = EconomyManager.get_random_roast(acronym, ACRONYM_TRIGGERS)
                await message.reply(roast)
                return # Stop processing so commands don't trigger on a roast

    # --- 7. FINAL: PROCESS COMMANDS ---
    await bot.process_commands(message)


@bot.event
async def on_raw_reaction_add(payload):
    # 1. Global Filter: Ignore the bot
    if payload.user_id == bot.user.id:
        return

    guild = bot.get_guild(payload.guild_id)
    if not guild:
        return

    # Fetch member reliably to handle role swaps
    member = payload.member or await guild.fetch_member(payload.user_id)
    if not member or member.bot:
        return

    # Standard Imports for the HATT Stack
    from bot_engine.models import DiscordUser
    from asgiref.sync import sync_to_async

    # --- ROUTE A: RULES & LOUNGE ENTRY (Whiskey Handshake) ---
    if payload.message_id == 1493521314152190025:
        if str(payload.emoji) == "🥃":
            # Hardcoded Role IDs for the Lounge
            NEW_ROLE_ID = 1486656949763313684
            MEMBER_ROLE_ID = 1486657530020237323
            
            member_role = guild.get_role(MEMBER_ROLE_ID)
            
            # Security: Only pay if they aren't already a member
            if member_role and member_role not in member.roles:
                # DB Update: 3,000 Munkiebucks
                user_data, _ = await sync_to_async(DiscordUser.objects.get_or_create)(discord_id=member.id)
                user_data.munkiebucks += 3000
                await sync_to_async(user_data.save)()

                # Role Swap
                try:
                    await member.add_roles(member_role, reason="Accepted Rules via 🥃")
                    new_role = guild.get_role(NEW_ROLE_ID)
                    if new_role and new_role in member.roles:
                        await member.remove_roles(new_role)
                    print(f"✅ Lounge Entry: {member.display_name} promoted and paid.")
                except Exception as e:
                    print(f"❌ Lounge Role Error: {e}")

    # 2. Check if this is the CURRENT active rumble message
    elif payload.message_id == CURRENT_RUMBLE_ID:
        if str(payload.emoji) == "⚔️":
            guild = bot.get_guild(payload.guild_id)
            member = payload.member or await guild.fetch_member(payload.user_id)
            
            rumble_role = guild.get_role(RUMBLE_PASS_ROLE_ID)
            if rumble_role and rumble_role not in member.roles:
                await member.add_roles(rumble_role)
                # (Optional: DM the user confirmation)
                
                # Add the Rumble Pass Role
                try:
                    await member.add_roles(rumble_role, reason="Signed up for Weekly Rumble")
                    print(f"🥊 {member.display_name} received their Rumble Pass.")
                    
                    # Sketchy Confirmation DM
                    try:
                        await member.send(
                            "⚔️ **YOU'RE IN.**\n\n"
                            "The Rumble Pass has been added to your profile. "
                            "Keep your guard up—Management doesn't like losers."
                        )
                    except:
                        pass
                except Exception as e:
                    print(f"❌ Rumble Role Error: {e}")


@bot.command()
@commands.has_permissions(administrator=True)
async def sync_dashboard(ctx):
    await ctx.send("🔄 Syncing Munkie names to the Speakeasy...")
    count = 0
    
    # Loop through every member the bot can see
    for member in ctx.guild.members:
        if member.bot: continue
        
        # This is the "Magic" line: it finds the user by ID 
        # and fills in the display_name field
        obj, created = await sync_to_async(DiscordUser.objects.update_or_create)(
            discord_id=member.id,
            defaults={'display_name': member.display_name}
        )
        count += 1
        
    await ctx.send(f"✅ Success! Updated {count} Munkies.")

@bot.command()
async def check_me(ctx):
    # Example: Fetching data managed by Django Admin
    user, created = DiscordUser.objects.get_or_create(discord_id=ctx.author.id)
    await ctx.send(f"You are registered in my Django DB! ID: {user.id}")

# ----------------------------------- Bump Logiic --------------

DISBOARD_BOT_ID = 302050872383242240 
BUMP_CHANNEL_ID = 1488268487020253216

@bot.command(name="race")
async def bump_race(ctx):
    """Displays the current weekly bump standings in the Bump Channel."""
    BUMP_CHANNEL_ID = 1488268487020253216
    target_channel = bot.get_channel(BUMP_CHANNEL_ID) or ctx.channel

    top_5 = await sync_to_async(lambda: list(
        DiscordUser.objects.filter(weekly_bumps__gt=0).order_by('-weekly_bumps')[:5]
    ))()

    embed = discord.Embed(
        title="🏎️ THE WEEKLY BUMP RACE",
        description="Top 3 members that /bump by Sunday night win the bounty!",
        color=0x00BFFF
    )

    if not top_5:
        embed.description = "🌴 No one has bumped yet! The race is wide open."
    else:
        leaderboard_text = ""
        for i, user in enumerate(top_5, 1):
            medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else "🏃"
            name = user.display_name or f"Munkie_{user.discord_id}"
            leaderboard_text += f"{medal} **{name}**: `{user.weekly_bumps}` bumps\n"
        
        embed.add_field(name="Current Leaders", value=leaderboard_text, inline=False)

    embed.add_field(
        name="💰 PRIZES",
        value="1st: 5k 🍌 | 2nd: 2.5k 🍌 | 3rd: 1k 🍌",
        inline=True
    )

    # If the user ran the command elsewhere, let them know where the stats went
    if ctx.channel.id != BUMP_CHANNEL_ID:
        await ctx.send(f"🏁 Standings posted in <#{BUMP_CHANNEL_ID}>!")
    
    await target_channel.send(embed=embed)


@bot.command()
@commands.has_permissions(administrator=True)
async def airdrop(ctx):
    """Adds 3,000 Munkiebucks to every registered user in the database."""
    from django.db.models import F
    
    # Mass update in Django
    count = await sync_to_async(
        lambda: DiscordUser.objects.all().update(munkiebucks=F('munkiebucks') + 3000)
    )()

    embed = discord.Embed(
        title="✈️ CITY-WIDE AIRDROP",
        description=f"Management is feeling generous! **3,000 🍌** has been wired to all **{count}** registered Munkies.",
        color=discord.Color.gold()
    )
    await ctx.send(embed=embed)


BUMP_CHANNEL_ID = 1488268487020253216

BUMP_CHANNEL_ID = 1488268487020253216

@tasks.loop(hours=24)
async def weekly_payout_task():
    now = datetime.datetime.now()
    
    # 6 is Sunday. The task runs daily, but only executes the payout on Sundays.
    if now.weekday() == 6:  
        channel = bot.get_channel(BUMP_CHANNEL_ID)
        if not channel:
            print(f"⚠️ Could not find Bump Channel: {BUMP_CHANNEL_ID}")
            return

        # Fetch top 3 bumpers from the database
        top_3 = await sync_to_async(lambda: list(
            DiscordUser.objects.filter(weekly_bumps__gt=0).order_by('-weekly_bumps')[:3]
        ))()

        if not top_3:
            # Optional: Post a message saying no one won this week
            # await channel.send("🌴 No one bumped enough to claim the bounty this week!")
            return

        # --- THE FIX: Define winners_text before the loop ---
        winners_text = ""
        prizes = [5000, 2500, 1000] # 1st, 2nd, 3rd place rewards

        for i, user in enumerate(top_3):
            prize = prizes[i]
            
            # Update user's balance in DB
            user.munkiebucks += prize
            await sync_to_async(user.save)()
            
            # Build the announcement string
            medal = "🥇" if i == 0 else "🥈" if i == 1 else "🥉"
            name = user.display_name or f"Munkie_{user.discord_id}"
            winners_text += f"{medal} **{name}**: `{user.weekly_bumps}` bumps (Won {prize:,} 🍌)\n"

        # --- 3. SEND THE ANNOUNCEMENT ---
        embed = discord.Embed(
            title="🏆 WEEKLY BUMP CHAMPIONS",
            description=f"The weekly bounty has been distributed to our top supporters!\n\n{winners_text}",
            color=0xFFD700 # Gold
        )
        embed.set_footer(text="Weekly bumps have been reset. Start bumping to win next week!")
        
        await channel.send(content="🎊 **PAYDAY IN THE JUNGLE!**", embed=embed)

        # --- 4. RESET SCORES ---
        # This clears the field for the new week
        await sync_to_async(DiscordUser.objects.all().update)(weekly_bumps=0)



@tasks.loop(hours=6)
async def auto_bump_reminder():
    # We only want this to post if it HASN'T been bumped recently.
    # The 'restart()' in on_message handles the timing.
    channel = bot.get_channel(BUMP_CHANNEL_ID)
    if channel:
        await channel.send("🔔 **The community needs a boost!** Use `/bump` now to claim your bounty!")

@auto_bump_reminder.before_loop
async def before_bump():
    await bot.wait_until_ready()

@bot.command(name="bumpleader", aliases=["bl", "topbumpers"])
async def bump_leaderboard(ctx):
    """Displays the top 10 community supporters based on bumps."""
    from bot_engine.models import DiscordUser
    from asgiref.sync import sync_to_async

    # Fetch top 10 bumpers from the database
    # We order by total_bumps descending
    top_bumpers = await sync_to_async(lambda: list(
        DiscordUser.objects.filter(total_bumps__gt=0).order_by('-total_bumps')[:10]
    ))()

    if not top_bumpers:
        return await ctx.send("🌴 **The Jungle is quiet...** No one has bumped yet!")

    embed = discord.Embed(
        title="🏆 THE JUNGLE HALL OF FAME",
        description="Top community supporters who keep the Speakeasy alive!",
        color=0xFFD700 # Gold
    )

    leaderboard_text = ""
    for i, user in enumerate(top_bumpers, 1):
        medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else "🔹"
        # We try to get the name from the DB, otherwise use "Unknown Munkie"
        name = user.username if user.username else f"UserID: {user.discord_id}"
        leaderboard_text += f"{medal} **{name}**: `{user.total_bumps}` bumps\n"

    embed.add_field(name="Current Rankings", value=leaderboard_text, inline=False)
    
    # Add a random "Happy Munkie" image from your library
    img_path = random.choice(BOT_IMAGES.get("RANDOM_MUNKIE", []))
    if os.path.exists(img_path):
        file = discord.File(img_path, filename="happy.png")
        embed.set_thumbnail(url="attachment://happy.png")
        await ctx.send(file=file, embed=embed)
    else:
        await ctx.send(embed=embed)

# ----------------------------------- ANNOUNCEMENTS --------------





ANNOUNCEMENT_CHANNEL_ID = 1493441640529137885

@tasks.loop(hours=24)
async def weekly_summary_task():
    """Checks every day if it is Sunday to post the weekly stats."""
    now = datetime.datetime.now()
    
    # 0 = Monday, 6 = Sunday. Change to 6 for a Sunday post.
    if now.weekday() == 6: 
        channel = bot.get_channel(ANNOUNCEMENT_CHANNEL_ID)
        if not channel:
            return

        # --- 1. FETCH TOP BUMPERS ---
        from bot_engine.models import DiscordUser
        top_bumpers = await sync_to_async(lambda: list(
            DiscordUser.objects.filter(total_bumps__gt=0).order_id('-total_bumps')[:5]
        ))()

        # --- 2. FETCH TOP APPLICANTS (!apply logic) ---
        # Adjust 'weekly_points' to whatever field tracks your application/activity score
        top_applicants = await sync_to_async(lambda: list(
            DiscordUser.objects.order_by('-weekly_points')[:5]
        ))()

        # --- 3. CONSTRUCT THE EMBED ---
        embed = discord.Embed(
            title="🗞️ THE JUNGLE WEEKLY GAZETTE",
            description=f"Weekly stats for the week ending {now.strftime('%b %d, %Y')}",
            color=0x7B3F00 # Speakeasy Brown
        )

        # Bump Leaderboard Section
        bump_text = ""
        for i, user in enumerate(top_bumpers, 1):
            name = user.username or f"ID: {user.discord_id}"
            bump_text += f"{i}️⃣ **{name}**: `{user.total_bumps}` bumps\n"
        embed.add_field(name="🏆 Top Supporters (Bumps)", value=bump_text or "No bumps this week.", inline=False)

        # Top Applicants Section
        app_text = ""
        for i, user in enumerate(top_applicants, 1):
            name = user.username or f"ID: {user.discord_id}"
            app_text += f"{i}️⃣ **{name}**\n"
        embed.add_field(name="📝 Top Applicants / Activity", value=app_text or "No applications yet.", inline=False)

        embed.set_footer(text="Stats reset every Sunday night! Keep climbing, Munkies.")
        
        # Send the News
        await channel.send(content="🔔 **WEEKLY RECAP IS IN!**", embed=embed)
        
        await sync_to_async(DiscordUser.objects.all().update)(weekly_points=0)




# ----------------------------------- AI --------------

import os
from openai import AsyncOpenAI
from discord.ext import commands

# 1. Initialize the Async client with your key
# Make sure your environment variable OPENAI_API_KEY is the 'sk-...' one
client = AsyncOpenAI(api_key=api_key)



@sync_to_async
def get_user_history(user_id, limit=10):
    """
    Fetches the last X messages for a specific user from the Django DB.
    Returns a list of model instances.
    """
    # Filter by the discord_id and order by timestamp to get the most recent
    history = ChatHistory.objects.filter(discord_id=user_id).order_by('-timestamp')[:limit]
    # Reverse it so it's in chronological order for the AI (oldest -> newest)
    return list(reversed(history))

@sync_to_async
def save_chat_message(user_id, role, content):
    """
    Saves a new message entry (User or Assistant) to the Django DB.
    """
    return ChatHistory.objects.create(
        discord_id=user_id,
        role=role,
        content=content
    )


@bot.command(name="ask")
async def ask(ctx, *, user_input):
    async with ctx.typing():
        user_id = str(ctx.author.id)
        
        # 1. Fetch history using the now-defined function
        past_messages = await get_user_history(user_id)
        
        # 2. Format for Responses API
        formatted_input = []
        for msg in past_messages:
            formatted_input.append({
                "role": msg.role,
                "content": [{"type": "input_text", "text": msg.content}]
            })
            
        # Add current message
        formatted_input.append({
            "role": "user",
            "content": [{"type": "input_text", "text": user_input}]
        })

        # 3. Get AI Response
        response = await client.responses.create(
            model="gpt-5-nano",
            input=formatted_input,
            store=True
        )
        ai_text = response.output_text

        # 4. Save both sides to the DB using the now-defined function
        await save_chat_message(user_id, 'user', user_input)
        await save_chat_message(user_id, 'assistant', ai_text)

        await ctx.send(ai_text)

# ----------------------------------- Onboarding --------------

@bot.event
async def on_member_join(member):

    # --- CONFIGURATION ---

    NEW_ROLE_ID = 1486656949763313684

    lobby_channel_id = 1486656400921985084

    rules_channel_id = 1486656472988516403

    

    # 1. Assign the 'New' Role

    new_role = member.guild.get_role(NEW_ROLE_ID)

    if new_role:

        await member.add_roles(new_role)



    channel = bot.get_channel(lobby_channel_id)

    if not channel:

        return



    total_patrons = member.guild.member_count

    img_path = os.path.join(os.path.dirname(__file__), 'images/speakeasy1.png')

    

    # --- EMBED CONSTRUCTION ---

    embed = discord.Embed(

        title="🥃 THE DOOR CREAKS OPEN...",

        description=(

            f"Welcome to the Lobby, {member.mention}!\n\n"

            "You’ve entered **🍸The Speakeasy**. Before we let you into the Lounge, "

            "you need to understand how we do things in this joint."

        ),

        color=0x7B3F00

    )

    

    embed.set_author(name=f"Current Patron Count: {total_patrons}")



    # Section 1: The Economy

    embed.add_field(

        name="🍌 Munkiebucks & The Grind",

        value=(

            "We run on **Munkiebucks**. You get 'em just for being active—chatting, "

            "helping others, and keeping your daily streaks alive. \n\n"

            "**Build your stack:** Use `!daily` for your per diem, `!work` to earn your keep, "

            "and `!contest` to get in on the action. Feeling desperate? You can try "

            "**robbing** other members using `!rob` ... just don't get caught, or you'll find yourself "

            "rotting in a jail cell."

        ),

        inline=False

    )



    # Section 2: Perks

    embed.add_field(

        name="🎉 Perks & Advantages",

        value=(

            "Save those bananas to buy **Exclusive Perks**. For example, the **Contest🎉** "

            "role makes you eligible for our weekly giveaways. Use `!contest` to enter! Join in the weely `!rumble`  if you really want the edge with your Munkiebucks"

        ),

        inline=False

    )



    # Section 3: The Secret (The Casino)

    embed.add_field(

        name="🤫 Munkiebot's Dirty Little Secret",

        value=(

            "*'Look, don't tell the management I told you... but word on the street is "

            "there’s a high-stakes Casino hidden in here. You won't find it in the Lobby, "

            "though. You have to prove you can follow the rules first.'*"

        ),

        inline=False

    )



    # Section 4: Next Step

    embed.add_field(

        name="📍 THE ESCAPE PLAN",

        value=f"Head to <#{rules_channel_id}>. Read 'em, click the emoji, and I'll swap your **New** role for a **Member** pass.",

        inline=False

    )



    embed.set_footer(text=f"Patron #{total_patrons} • Don't get caught slipping.")

    

    # Big Image at the bottom

    embed.set_image(url="attachment://speakeasy1.png")



    try:

        with open(img_path, 'rb') as f:

            await channel.send(file=discord.File(f, "speakeasy1.png"), embed=embed)

    except FileNotFoundError:

        await channel.send(embed=embed)

@bot.command()
@commands.has_permissions(administrator=True)
async def postrules(ctx):
    """Posts the server rules embed with SWAPPED image layout and reaction."""
    
    # 1. Image Mapping (Swapping as requested)
    # Header becomes BIG (rules.jpeg), Footer becomes SMALL (images.jpeg)
    header_filename = "rules.jpeg"   # From BOT_IMAGES["RULES_FOOTER"]
    footer_filename = "images.jpeg"  # From BOT_IMAGES["RULES_HEADER"]

    # 2. Embed Construction
    embed = discord.Embed(
        title="📜 House Rules & Guidelines",
        description=(
            "Welcome to the community. We operate on a **Tiered Trust** system: "
            "the more we see of you, the more we reveal to you.\n\n"
            "1. **Mature & Respectful:** This is an adult SFW server. Spicy is fine; disrespect is not.\n"
            "2. **No Unsolicited DMs:** Don't be a creep. Keep flirtation in public/tiered channels.\n"
            "3. **Economy Abuse:** Don't try to cheat Munkiebot. He's smarter than he looks.\n"
            "4. **Classy Conduct:** Keep the drama at the door.\n\n"
            "***\n"
            
        ),
        color=discord.Color.blue()
    )

    # Adding the specific sections
    embed.add_field(
        name="🛡️ The Core Rules",
        value=(
            "**1. No BS:** No harassment or toxicity.\n"
            "**2. No Spam:** Keep bot commands in designated spots.\n"
            "**3. Adults Only:** Keep it professional and mature.\n"
            "**4. DM Safety:** No unsolicited advertising."
        ),
        inline=False
    )

    embed.add_field(
        name="🚫 The Hard Lines",
        value=(
            "• **Consent is King:** Harassment is an instant ban.\n"
            "• **Discretion:** Higher tier info stays private.\n"
            "• **Authenticity:** No catfishing. Real connections only.\n"
            "• **Age Gate:** Strictly **18+** environment."
        ),
        inline=False
    )

    embed.add_field(
        name="🏆 The #1 Rule",
        value="**Stay active and progress through the server.**",
        inline=False
    )

    

    # Set the Swapped Images
    embed.set_image(url=f"attachment://{header_filename}")
    embed.set_thumbnail(url=f"attachment://{footer_filename}")
    
    embed.set_footer(text="Munkiebot Security Division • The Speakeasy")
    embed.add_field(
        name="**Now:**",
        value="Smash the :tumbler_glass: emoji below to agree & advance to THE LOUNGE...",
        inline=True

    )

    # 3. File Handling & Sending
    # Adjust paths to match your /images/ folder structure
    header_path = os.path.join(os.path.dirname(__file__), "images", header_filename)
    footer_path = os.path.join(os.path.dirname(__file__), "images", footer_filename)

    try:
        files = [
            discord.File(header_path, filename=header_filename),
            discord.File(footer_path, filename=footer_filename)
        ]

        msg = await ctx.send(files=files, embed=embed)
        
        # Add the agreement reaction
        await msg.add_reaction("🥃")
        
        # Clean up the command call
        try:
            await ctx.message.delete()
        except discord.Forbidden:
            pass

    except FileNotFoundError as e:
        await ctx.send(f"❌ Munkiebot can't find the rules visuals: `{e}`")


# --- CONFIGURATION (Match these to your server exactly) ---
RULES_MSG_ID = 1493521314152190025
NEW_ROLE_ID = 1486656949763313684
MEMBER_ROLE_ID = 1486657530020237323
WHISKEY_EMOJI = "🥃" 

@bot.command()
@commands.has_permissions(administrator=True)
async def testwelcome(ctx):
    # This triggers your existing welcome logic manually
    # It treats the person who typed the command as the "new member"
    await on_member_join(ctx.author)
    await ctx.send("🧪 **Test triggered!** Check the Lobby!")

# ------------------------------------ About ------------------------------

#About
@bot.command()
async def send_manifesto(ctx):
    # The Variable channel id is ABOUT
    ABOUT = 1492046171613696181  # Replace with your actual Channel ID
    channel = bot.get_channel(ABOUT)

    if channel:
        embed = discord.Embed(
            title="🐒 Munkiebot: The Digital Jungle Revolution",
            description=(
                "> **Where Chaos Meets Coin. Where the Rumble Never Ends.**\n\n"
                "Munkiebot isn't just another script—it’s the beating heart of this "
                "server’s adrenaline economy. Built for the bold, Munkiebot transforms "
                "your chat into a high-stakes arena where fortune favors the primate."
            ),
            color=discord.Color.gold()
        )

        embed.add_field(
            name="🎮 The Games: Bet Big, Vibe Hard",
            value=(
                "Stop lurking and start earning. Munkiebot brings a suite of casino-grade "
                "mechanics designed to test your luck. Master the risk, build your "
                "bankroll, and claim your spot at the top of the food chain."
            ),
            inline=False
        )

        embed.add_field(
            name="🥊 The Weekly Rumble",
            value=(
                "The crown jewel of the Munkiebot experience. Once a week, we drop the "
                "niceties and enter the **Rumble**. Total carnage, automated battles, "
                "and bragging rights that last a lifetime."
            ),
            inline=False
        )

        embed.add_field(
            name="🛠️ Built Different",
            value="Powered by a custom Python engine with a vibe-first philosophy. Snappy, smart, and evolving.",
            inline=False
        )

        # Setting the image using your specified file name
        embed.set_image(url="attachment://munkiebot.jpeg")
        
        # Footer and help text
        embed.set_footer(text="The jungle is calling. Type !munkiehelp to begin.")

        # Sending the file and embed together
        with open("images/munkiebot.jpeg", "rb") as f:
            picture = discord.File(f, filename="munkiebot.jpeg")
            await channel.send(file=picture, embed=embed)
    else:
        print("Error: Could not find the ABOUT channel. Check your ID!")

@bot.command()
async def send_perks_info(ctx):
    ABOUT = 1492046171613696181  # Replace with your actual Channel ID
    channel = bot.get_channel(ABOUT)

    if not channel:
        await ctx.send("Error: I can't find the ABOUT channel.")
        return

    # Trigger 'typing' to stabilize the connection
    async with channel.typing():
        try:
                embed = discord.Embed(
                    title="💎 Munkiebot Mastery: Perks & Support",
                    description=(
                        "New to the jungle? Here is how you climb the ranks and "
                        "rig the game in your favor using the **Munkie Economy**."
                    ),
                    color=discord.Color.purple()
                )

                embed.add_field(
                    name="❓ How to Get Help",
                    value=(
                        "Use `!help` in any authorized channel to see your available "
                        "commands. If you're stuck, ping a Moderator—they manage the "
                        "Django backbone that keeps the engine purring."
                    ),
                    inline=False
                )

                embed.add_field(
                    name="⚡ Purchasing Perks",
                    value=(
                        "Ready to gain an edge? We offer exclusive **Perks** that give you "
                        "real advantages in the games and the Weekly Rumble."
                    ),
                    inline=False
                )

                embed.add_field(
                    name="🎭 The Perk Shop",
                    value=(
                        "**1. Luck Boosters:** Increase your odds in the casino.\n"
                        "**2. Payout Multipliers:** Stack more coin with every win.\n"
                        "**3. Role Access:** Unlock tiered channels and special status.\n\n"
                        "**To buy:** Use the **dropdown menu** in the <#SHOP_CHANNEL_ID> "
                        "to exchange your currency for roles. Your perks are applied instantly!"
                    ),
                    inline=False
                )


                await channel.send(embed=embed)
        except discord.errors.DiscordServerError:
            await ctx.send("Discord is having a hiccup. Retrying in 5 seconds...")
            import asyncio
            await asyncio.sleep(5)
            await channel.send(embed=embed)

            # Footer logic
            embed.set_footer(text="Munkiebot • Managed via Django Engine • Powered by Chaos")

            await channel.send(embed=embed)
        else:
            print("Error: Could not find the ABOUT channel.")

class HelpDropdown(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label="The Grind", description="Jobs, Daily, & Work", emoji="🛠️"),
            discord.SelectOption(label="The Hustle", description="Heists & Shop", emoji="💰"),
            discord.SelectOption(label="The Jungle Casino", description="Slots, Poker, & Mega Jackpots", emoji="🎰"),
            discord.SelectOption(label="The Arena", description="Weekly Rumble & Contests", emoji="⚔️"),
            discord.SelectOption(label="Personal Profile", description="Check your bucks and perks", emoji="📋"),
            discord.SelectOption(label="Management", description="Moderator-only commands", emoji="⚖️"),
        ]
        super().__init__(placeholder="Choose a category...", min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        # 1. Acknowledge the interaction immediately
        # Use defer if your logic is long, but for an embed, edit_message is usually fast enough.
        
        selection = self.values[0]
        embed = discord.Embed(title="Directory", color=discord.Color.blue())

        # --- THE GRIND ---
        if selection == "The Grind":
            embed = discord.Embed(title="🛠️ THE DAILY GRIND", color=discord.Color.blue())
            embed.add_field(name="`!daily`", value="Collect your 1,000 allowance. Build a streak for bonuses!", inline=False)
            embed.add_field(name="`!work`", value="Quick labor for cash (1h cooldown).", inline=False)
            embed.add_field(name="`!apply [job]`", value="Start a 30-min shift as a Bartender, Lookout, or Bouncer.", inline=False)
            
        # --- THE HUSTLE ---
        elif selection == "The Hustle":
            embed = discord.Embed(title="💰 THE STREET HUSTLE", color=discord.Color.gold())
            embed.add_field(name="`!rob @user`", value="High-risk heist. Use Offense perks to steal more!", inline=False)
            embed.add_field(name="`!shop` / `!buy` ", value="Purchase Perks (Luck, Defense) and special Roles.", inline=False)

        # --- THE CASINO ---
        elif selection == "The Jungle Casino":
            embed = discord.Embed(title="🎰 THE JUNGLE CASINO", color=discord.Color.purple())
            embed.description = (
                "🎰 *Munkiebot's house rules apply.*\n"
                "🔥 **MEGA JACKPOT:** Get **🙈 | 🙉 | 🙊** in order in `!slots` for **100x payout!**"
            )
            embed.add_field(name="`!slots [bet]`", value="Match 3 for big wins or hit the Mega Jackpot.", inline=False)
            embed.add_field(name="`!poker [bet]`", value="Video Poker. Use skill and luck to build a winning hand.", inline=False)
            embed.add_field(name="`!blackjack [bet]`", value="Beat the dealer to 21. Don't bust!", inline=False)

        # --- THE ARENA ---
        elif selection == "The Arena":
            embed = discord.Embed(title="⚔️ THE ARENA", color=discord.Color.red())
            embed.add_field(name="🔥 WEEKLY RUMBLE", value=f"Check standings in <#{CHANNELS.get('WEEKLY_RUMBLE', 0)}>\nCommand: `!rumble`", inline=False)
            embed.add_field(name="🎉 CONTESTS", value=f"Active giveaways in <#{CHANNELS.get('ANNOUNCEMENTS', 0)}>\nCommand: `!contest`", inline=False)

        # --- PROFILE ---
        elif selection == "Personal Profile":
            embed = discord.Embed(title="📋 YOUR DOSSIER", color=discord.Color.blue())
            embed.add_field(name="`!inventory`", value="View your balance, active perks, and daily streak.", inline=False)
            embed.add_field(name="`!inventory @user`", value="Peep someone else's wallet (Management only).", inline=False)  

        # --- MANAGEMENT ---
        elif selection == "Management":
            if not interaction.user.guild_permissions.manage_messages:
                # We use send_message with ephemeral=True here because they aren't allowed to see the edit
                return await interaction.response.send_message("🐒 'Management eyes only, kid.'", ephemeral=True)
            
            embed = discord.Embed(title="⚖️ THE MANAGEMENT", color=discord.Color.dark_red())
            embed.add_field(name="`!post_rumble`", value="Launch the rumble in the rumble channel.", inline=False)
            embed.add_field(name="`!heat [level]`", value="Adjust global risk (1.0 - 5.0).", inline=False)

        # 2. Update the original message with the new embed
        await interaction.response.edit_message(embed=embed)


class HelpView(discord.ui.View):
    def __init__(self):
        super().__init__()
        self.add_item(HelpDropdown())

# First, disable the default help command
bot.remove_command('help')

@bot.command()
async def help(ctx):
    embed = discord.Embed(
        title="🐒 MUNKIEBOT SPEAKEASY DIRECTORY",
        description=(
            "Welcome to the city. Use the menu below to find your way around.\n\n"
            "🔥 **Current Heat:** Active throughout the city.\n"
            "📅 **Weekly Rumble:** Sunday at Midnight."
        ),
        color=discord.Color.dark_grey()
    )
    embed.set_footer(text="Developed by Csmokemunkie1975 | Comuni-TEA Engine")
    
    await ctx.send(embed=embed, view=HelpView())


@bot.command(name="inventory", aliases=["inv", "profile", "dossier"])
async def inventory(ctx, member: discord.Member = None):
    # If no member is mentioned, look up the person who typed the command
    target = member or ctx.author
    
    # 1. Fetch user data from Django
    user_data = await sync_to_async(DiscordUser.objects.filter(discord_id=target.id).first)()
    
    if not user_data:
        return await ctx.send(f"🐒 'The books are empty on {target.display_name}. Tell 'em to get to work!'")

    # 2. Map Discord Roles to Perk names
    # This ensures if you manually remove a role, it disappears from their profile
    active_perks = []
    all_perks = await sync_to_async(list)(Perk.objects.all())
    
    for perk in all_perks:
        role = ctx.guild.get_role(perk.role_id)
        if role and role in target.roles:
            active_perks.append(f"🔹 **{perk.name}**")

    perk_display = "\n".join(active_perks) if active_perks else "_No active perks._"

    # 3. Build the Dossier (The Profile View)
    embed = discord.Embed(
        title=f"📋 DOSSIER: {target.display_name}",
        description=f"Leveling up the city, one banana at a time.",
        color=discord.Color.blue()
    )
    
    # Personal Stats
    embed.add_field(name="💰 Wallet", value=f"🍌 {user_data.munkiebucks:,}", inline=True)
    embed.add_field(name="🔥 Streak", value=f"{user_data.daily_streak} Days", inline=True)
    
    # Legal Status
    status = "🔒 **JAILED**" if user_data.is_jailed else "✅ **CLEAN**"
    embed.add_field(name="⚖️ Status", value=status, inline=True)

    # Perks & Equipment
    embed.add_field(name="🛒 Active Perks", value=perk_display, inline=False)
    
    # Profile Picture and Footer
    embed.set_thumbnail(url=target.display_avatar.url)
    embed.set_footer(text=f"ID: {target.id} We be watching you | 🍸The Speakeasy Server ")
    
    await ctx.send(embed=embed)


# ------------------------------------ Moderators------------------------------

@bot.command()
@commands.has_permissions(administrator=True)
async def mod_manual(ctx):
    """Posts a private command manual for Moderators."""
    
    embed = discord.Embed(
        title="📂 MUNKIEBOT: INTERNAL OPERATIONS MANUAL",
        description=(
            "This guide is for **Moderators and Admins** only. "
            "It outlines the core HATT-stack logic and command triggers "
            "used to manage the Speakeasy floor and Comuni-TEA server."
        ),
        color=0x2C2F33 # Staff Grey
    )

    # Section: High-Level Intervention (The New Commands)
    embed.add_field(
        name="🚨 Rumble Intervention",
        value=(
            "• **!heat <level>** - Sets risk multiplier. (1.0 = Normal, 2.0+ = High Risk).\n"
            "• **!seize @user <amount>** - Confiscates Munkiebucks for the Rumble Pot.\n"
            "• **!bail_all** - Mass pardon. Releases every jailed user immediately."
        ),
        inline=False
    )

    # Section: Casino Mechanics
    embed.add_field(
        name="🎰 Game Floor Management",
        value=(
            "• **!craps <bet>** - Button-based Craps. Monitor for Sevening Out.\n"
            "• **!liar <bet>** - Liar's Dice. **DMs must be open** for participants.\n"
            "• **!post_casino_guide** - Reposts rules with `dicemunkie.png` visual."
        ),
        inline=False
    )

    # Section: User Perks
    embed.add_field(
        name="💎 Perk & Vibe Control",
        value=(
            ""
            "• **!give_perk @user <perk>** - Manually assign Silverback/Pit Boss roles. These are high-value roles, use conservatively!\n"
            "• **!clear <count>** - Scrub the chat for security or vibe resets."
        ),
        inline=False
    )

    embed.set_footer(text="Confidential • Munkiebot Developer Console • 2026")
    
    try:
        await ctx.send(embed=embed)
        await ctx.message.delete()
    except discord.Forbidden:
        pass

@bot.command()
@commands.has_permissions(manage_messages=True) # Or use @commands.has_role("Underboss")
async def heat(ctx, level: float = 1.0):
    """Adjusts the server's risk level. Higher heat = more chance of Jail."""
    settings, _ = await sync_to_async(GlobalSettings.objects.get_or_create)(id=1)
    settings.server_heat = level
    await sync_to_async(settings.save)()

    status = "🔥 THE HEAT IS ON!" if level > 1.0 else "❄️ The heat has cooled off."
    embed = discord.Embed(
        title="🚓 CITY-WIDE ALERT",
        description=f"{status}\n**Current Risk Multiplier:** {level}x\n\n*Moderator {ctx.author.mention} has adjusted the patrol frequency.*",
        color=discord.Color.dark_red() if level > 1.0 else discord.Color.blue()
    )
    await ctx.send(embed=embed)

@bot.command()
@commands.has_permissions(kick_members=True)
async def seize(ctx, victim: discord.Member, amount: int):
    """Forcibly takes Munkiebucks from a troublemaker and puts them in the Rumble Pot."""
    victim_data, _ = await sync_to_async(DiscordUser.objects.get_or_create)(discord_id=victim.id)
    settings, _ = await sync_to_async(GlobalSettings.objects.get_or_create)(id=1)

    if victim_data.munkiebucks < amount:
        amount = victim_data.munkiebucks # Can't take what they don't have

    victim_data.munkiebucks -= amount
    settings.community_pot += amount

    @sync_to_async
    def process_seizure():
        victim_data.save()
        settings.save()
    
    await process_seizure()

    embed = discord.Embed(
        title="⚖️ ASSET SEIZURE",
        description=(
            f"**Management** has seized **🍌 {amount:,}** from {victim.mention}.\n"
            f"These funds have been redistributed to the **Weekly Rumble Pot**.\n\n"
            f"*Reason: Classy conduct violation.*"
        ),
        color=discord.Color.dark_gold()
    )
    await ctx.send(embed=embed)

@bot.command()
@commands.has_permissions(administrator=True)
async def bail_all(ctx):
    """Mass pardon. Releases everyone from Jail. Great for celebrating events."""
    jailed_users = await sync_to_async(list)(DiscordUser.objects.filter(is_jailed=True))
    
    for user in jailed_users:
        user.is_jailed = False
    
    @sync_to_async
    def save_all():
        for u in jailed_users: u.save()
    
    await save_all()
    await ctx.send("🔓 **THE DOORS ARE OPEN!** Management has issued a city-wide pardon. Everyone is out of jail!")


# ------------------------------------ Triggers------------------------------

@bot.command()
async def ping(ctx):
    await ctx.send("Pong! I am alive.")

async def get_top_spenders():
    # Sum up all negative amounts in the PURCHASE category per user
    spenders = await sync_to_async(lambda: list(
        Transaction.objects.filter(category="PURCHASE")
        .values('user__discord_id')
        .annotate(total_spent=Sum('amount'))
        .order_by('total_spent')[:5] # It's negative, so smaller is "more spent"
    ))()
    return spenders

@bot.command(name="leaderboard", aliases=["lb", "top"])
async def leaderboard(ctx):
    # 1. Fetch Data FIRST
    top_users = await sync_to_async(lambda: list(
        DiscordUser.objects.order_by('-munkiebucks')[:10]
    ))()

    # 2. Build the leaderboard text
    leaderboard_text = "" 
    if not top_users:
        leaderboard_text = "No one has any Munkiebucks yet! Go gamble!"
    else:
        for i, user in enumerate(top_users, 1):
            medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else "🔹"
            member = ctx.guild.get_member(user.discord_id)
            name = member.display_name if member else f"User {user.discord_id}"
            leaderboard_text += f"{medal} **{name}**: 🍌 {user.munkiebucks:,}\n"

    # 3. Setup the Embed
    img_path = os.path.join(os.path.dirname(__file__), 'munkiebot.jpeg')
    embed = discord.Embed(
        title="🏆 Top Silverbacks", 
        description="The richest monkeys in the jungle.",
        color=discord.Color.gold()
    )
    
    # Link the attachment to the thumbnail
    embed.set_thumbnail(url="attachment://munkiebot.jpeg")
    embed.add_field(name="Rankings", value=leaderboard_text, inline=False)
    embed.set_footer(text="Want to climb the ranks? Go roll some dice!")

    # 4. Send EVERYTHING in one shot
    try:
        with open(img_path, 'rb') as f:
            picture = discord.File(f, filename="munkiebot.jpeg")
            await ctx.send(file=picture, embed=embed)
    except FileNotFoundError:
        # Fallback if image is missing
        await ctx.send(embed=embed)
        print(f"Warning: munkiebot.jpeg not found at {img_path}")
@bot.command(name="bal", aliases=["balance", "money"])

async def balance(ctx, member: discord.Member = None):
    # If no member is mentioned, check the author's balance
    target = member or ctx.author
    
    # Fetch user from Django DB
    user, created = await sync_to_async(DiscordUser.objects.get_or_create)(
        discord_id=target.id,
        defaults={'munkiebucks': 500}
    )

    # Create a fancy embed
    embed = discord.Embed(
        title=f"🍌 {target.display_name}'s Stash",
        color=discord.Color.gold() if not user.is_jailed else discord.Color.red()
    )
    
    embed.set_thumbnail(url=target.display_avatar.url)
    
    # Main Balance Field
    embed.add_field(name="Munkiebucks", value=f"**🍌 {user.munkiebucks:,}**", inline=True)
    
    # Status Field (Jail check)
    status = "🔒 In Jungle Jail" if user.is_jailed else "🐒 Roaming Free"
    embed.add_field(name="Status", value=status, inline=True)

    # Add a little bartender flavor text at the bottom
    if user.is_jailed:
        embed.set_footer(text="The Warden is watching you...")
    elif user.munkiebucks > 10000:
        embed.set_footer(text="Looking like a regular Silverback!")
    else:
        embed.set_footer(text="Better head to the tables and make some bread.")

    await ctx.send(embed=embed)

# JOKES
@bot.command(name="joke", aliases=["funny", "darkjoke"])
async def joke(ctx):
    # The array of dark/spicy jokes
    jokes = [
        "I have a lot of jokes about unemployed people, but it doesn't matter. None of them work.",
        "My grandfather has the heart of a lion and a lifetime ban from the local zoo.",
        "I want to die peacefully in my sleep, just like my grandfather. Not screaming in terror like the passengers in his car.",
        "Give a man a plane ticket, and he flies for a day. Push a man out of a plane, and he flies for the rest of his life.",
        "My wife told me to stop impersonating a flamingo. I had to put my foot down.",
        "I was digging in our garden when I found a chest full of gold coins. I was about to run inside and tell my wife, but then I remembered why I was digging in the garden.",
        "Even people who are good for nothing have the capacity to bring a smile to your face. For instance, when you push them down the stairs.",
        "Dark humor is like food. Not everyone gets it.",
        "I visited my friend at the hospital. He was keep saying 'Stop it, you're unplugging my life support!' He’s such a prankster.",
        "What's the difference between a Ferrari and a pile of dead bodies? I don't have a Ferrari in my garage."
    ]

    # Select a random joke
    selected_joke = random.choice(jokes)

    # UI - Flavor Text
    # Munkiebot acts a bit 'shady' before dropping the joke
    flavor_texts = [
        "*leans in and whispers...*",
        "🐒 'Don't tell the mods I told you this one...'",
        "*looks around the Speakeasy suspiciously...*",
        "🐒 'This one is a bit high-heat, kid...'"
    ]
    intro = random.choice(flavor_texts)

    embed = discord.Embed(
        title="🎙️ The Dark Mic",
        description=f"{intro}\n\n**{selected_joke}**",
        color=0x2f3136 # Dark grey to match the theme
    )
    embed.set_footer(text="Munkiebot Comedy Hour | Strictly 21+")
    
    await ctx.send(embed=embed)


# ------------------------------------ Per Diem/Work ------------------------------

@bot.command()
async def daily(ctx):
    user_data, _ = await sync_to_async(DiscordUser.objects.get_or_create)(discord_id=ctx.author.id)
    now = timezone.now()
    
    # --- FIX: Define user_role_ids here so it can be used below ---
    user_role_ids = [role.id for role in ctx.author.roles]
    
    base_reward = 1000
    streak_bonus = 100 
    max_streak_bonus = 5000 

    if user_data.is_jailed:
        return await ctx.send("🔒 **DENIED:** No allowances in the slammer.")

    # 1. Check Cooldown
    if user_data.last_daily and now < user_data.last_daily + timedelta(hours=24):
        remaining = (user_data.last_daily + timedelta(hours=24)) - now
        hours = int(remaining.total_seconds() // 3600)
        minutes = int((remaining.total_seconds() % 3600) // 60)
        return await ctx.send(f"⏳ **WAIT:** Next drop in **{hours}h {minutes}m**.")

    # 2. Check for Streak Reset
    if user_data.last_daily and now > user_data.last_daily + timedelta(hours=48):
        user_data.daily_streak = 0
        streak_msg = "📉 **STREAK LOST:** You missed a day and your bonus reset to zero!"
    else:
        user_data.daily_streak += 1
        streak_msg = f"🔥 **STREAK:** Day {user_data.daily_streak}!"

    # --- 3. Perk Logic (Crossed Fingers Bonus) ---
    perk_bonus = 0
    if PERK_ROLES["CROSSED_FINGERS"]["id"] in user_role_ids:
        perk_bonus = 500

    # 4. Calculate Reward
    streak_calc = min(user_data.daily_streak * streak_bonus, max_streak_bonus)
    total_reward = base_reward + streak_calc + perk_bonus

    # 5. Save and Log
    user_data.munkiebucks += total_reward
    user_data.last_daily = now
    
    @sync_to_async
    def finalize():
        user_data.save()
        Transaction.objects.create(
            user=user_data,
            amount=total_reward,
            category="DAILY",
            description=f"Daily Reward (Streak: {user_data.daily_streak})"
        )
    await finalize()

    # 6. The Reveal
    embed = discord.Embed(
        title="🍌 THE DAILY DROP",
        description=f"{streak_msg}\n\n"
                    f"**Base:** 🍌 {base_reward}\n"
                    f"**Streak Bonus:** 🍌 {streak_calc}\n"
                    + (f"**🤞 Perk Bonus:** 🍌 {perk_bonus}\n" if perk_bonus > 0 else "") +
                    f"\n**Total Collected:** 🍌 `{total_reward:,}`",
        color=discord.Color.gold()
    )
    embed.set_footer(text=f"Wallet: {user_data.munkiebucks:,} | Come back tomorrow!")
    await ctx.send(embed=embed)
# --- !work Command (1-hour cooldown) ---
@bot.command()
async def work(ctx):
    user_data, _ = await sync_to_async(DiscordUser.objects.get_or_create)(discord_id=ctx.author.id)
    now = timezone.now()
    
    # Random pay between 200 and 500
    pay = random.randint(200, 500)
    
    work_responses = [
        "You spent an hour cleaning the bar glasses.",
        "You helped unload a shipment of 'diet soda' in the alley.",
        "You spent the afternoon counting the Casino chips.",
        "You fixed a leaky pipe in the VIP Lounge."
    ]

    if user_data.is_jailed:
        return await ctx.send("🔒 'You're doing hard labor in the rock pile. No pay for prisoners!'")

    if user_data.last_work and now < user_data.last_work + timedelta(hours=1):
        remaining_secs = int((user_data.last_work + timedelta(hours=1) - now).total_seconds())
        minutes = remaining_secs // 60
        return await ctx.send(f"☕ 'Take a break. You can work again in **{minutes} minutes**.'")

    user_data.munkiebucks += pay
    user_data.last_work = now
    await sync_to_async(user_data.save)()

    await ctx.send(f"🛠️ **{random.choice(work_responses)}**\nManagement paid you **🍌 {pay}** for the labor.")
# --- Configuration ---
JOB_TYPES = {
    "bartender": {"pay": 500, "desc": "Keep the drinks flowing. (High Pay)"},
    "lookout": {"pay": 300, "desc": "Watch for the heat. (Low Stress)"},
    "bouncer": {"pay": 450, "desc": "Keep the riff-raff out."}
}

@bot.command()
async def apply(ctx, job_name: str = None):
    job_name = job_name.lower() if job_name else None
    if job_name not in JOB_TYPES:
        jobs_list = "\n".join([f"• **{k.title()}**: {v['desc']}" for k, v in JOB_TYPES.items()])
        return await ctx.send(f"🐒 'What job you want, kid? Pick one:'\n{jobs_list}\n*Usage: !apply bartender*")

    user_data, _ = await sync_to_async(DiscordUser.objects.get_or_create)(discord_id=ctx.author.id)
    if user_data.is_jailed:
        return await ctx.send("🔒 'You're behind bars, pal. You ain't working for nobody until you pay your bail.'")
    # Check if already working
    existing_shift = await sync_to_async(JobShift.objects.filter(user=user_data, is_active=True).first)()
    if existing_shift:
        return await ctx.send("🐒 'You're already on a shift! Finish the job first.'")

    await sync_to_async(JobShift.objects.create)(user=user_data, job_title=job_name)
    await ctx.send(f"✅ **Shift Started:** You are now the **{job_name.title()}**. Stay active for 30 mins to get paid!")

async def trigger_random_job_event(message, shift):
    user_data = shift.user
    job = shift.job_title
    
    events = [
        {
            "text": "💰 **TIP:** A high roller liked your service! You got a **🍌 100** tip.",
            "bonus": 100,
            "jobs": ["bartender", "bouncer"]
        },
        {
            "text": "🕵️ **INTEL:** You spotted a snitch in the alley! Management gave you a **🍌 150** bonus.",
            "bonus": 150,
            "jobs": ["lookout"]
        },
        {
            "text": "🍺 **FREEBIE:** The boss is happy. 'Have a drink on the house!' (No cash, just vibes).",
            "bonus": 0,
            "jobs": ["bartender", "lookout", "bouncer"]
        },
        {
            "text": "👊 **SKIRMISH:** You broke up a fight before it started. Bonus **🍌 200** for keeping it classy.",
            "bonus": 200,
            "jobs": ["bouncer"]
        }
    ]

    # Filter events for the user's current job
    eligible_events = [e for e in events if job in e["jobs"]]
    event = random.choice(eligible_events)

    if event["bonus"] > 0:
        user_data.munkiebucks += event["bonus"]
        await sync_to_async(user_data.save)()

    await message.channel.send(f"{message.author.mention}, {event['text']}")

@tasks.loop(minutes=5)
async def shift_supervisor():
    now = timezone.now()
    active_shifts = await sync_to_async(list)(JobShift.objects.filter(is_active=True).select_related('user'))

    for shift in active_shifts:
        idle_time = (now - shift.last_message_time).total_seconds() / 60
        shift_duration = (now - shift.start_time).total_seconds() / 60

        # IDLE CHECK: Fired if no message for 15 minutes
        if idle_time > 15:
            shift.is_active = False
            await sync_to_async(shift.save)()
            
            user = await bot.fetch_user(shift.user.discord_id)
            try:
                await user.send(f"👞 **FIRED:** You went idle on your shift as **{shift.job_title.title()}**. Management doesn't pay for sleepers!")
            except: pass
            continue

        # COMPLETION CHECK: 30 minutes of work
        if shift_duration >= 30:
            pay = JOB_TYPES[shift.job_title]["pay"]
            user_data = shift.user
            user_data.munkiebucks += pay
            shift.is_active = False
            
            @sync_to_async
            def save_completion():
                user_data.save()
                shift.save()
            
            await save_completion()

            user = await bot.fetch_user(user_data.discord_id)
            try:
                await user.send(f"💰 **PAYDAY:** Solid work as a **{shift.job_title.title()}**! You earned **🍌 {pay}**.")
            except: pass

#---------------------------- Contest-------------------------------
#Giveaway
@bot.command(name="contest")
@commands.has_permissions(manage_messages=True)
async def contest(ctx, winners: int, *, prize: str):
    """
    Moderator command to post the weekly giveaway.
    Usage: !contest 2 Nitro Basic + 10k Munkiebucks
    """
    # 1. Setup Channel & Image from your CHANNELS and BOT_IMAGES config
    target_channel = bot.get_channel(CHANNELS["ANNOUNCEMENTS"])
    img_path = os.path.join(os.path.dirname(__file__), BOT_IMAGES["GIVEAWAY_BANNER"])
    
    # 2. Build the Embed with the Speakeasy theme
    embed = discord.Embed(
        title="✨ THE WEEKLY MUNKIE-GIVEAWAY ✨",
        description=(
            f"Management is putting some loot on the table. \n\n"
            f"**THE LOOT:**\n> `{prize}`\n\n"
            f"**WINNERS:**\n> {winners} lucky patrons"
        ),
        color=discord.Color.gold(),
        # Sets the 'End Date' in the footer timestamp (7 days from now)
        timestamp=timezone.now() + datetime.timedelta(days=7) 
    )
    
    # Dynamic Perk display pulling weights from your PERK_ROLES
    booster_id = PERK_ROLES['BOOSTER']['id']
    high_roller_id = PERK_ROLES['HIGH_ROLLER']['id']
    
    perk_text = (
        f"• <@&{booster_id}>: **{PERK_ROLES['BOOSTER']['weight']}x Luck**\n"
        f"• <@&{high_roller_id}>: **{PERK_ROLES['HIGH_ROLLER']['weight']}x Luck**"
    )
    
    embed.add_field(name="🚀 LUCK MULTIPLIERS", value=perk_text, inline=False)
    embed.add_field(
        name="📍 HOW TO ENTER", 
        value="React with 🎉 to this message. \n*Must be a Member to qualify!*", 
        inline=False
    )
    
    embed.set_footer(text="The Speakeasy Sweepstakes • Comuni-TEA Engine")
    
    # 3. Send the File and the Embed
    try:
        file = discord.File(img_path, filename="giveaway.jpeg")
        embed.set_image(url="attachment://giveaway.jpeg")
        msg = await target_channel.send(file=file, embed=embed)
    except FileNotFoundError:
        # Fallback if the image is missing
        msg = await target_channel.send(embed=embed)

    # Add the reaction for entry
    await msg.add_reaction("🎉")
    await ctx.send(f"✅ Contest live in <#{CHANNELS['ANNOUNCEMENTS']}>. Message ID: `{msg.id}`")

@bot.command(name="pick_winners")
@commands.has_permissions(manage_messages=True)
async def pick_winners(ctx, message_id: int, winners_count: int = 1):
    """
    Picks winners from a specific message ID, applying Perk weights.
    Usage: !pick_winners 123456789 2
    """
    channel = bot.get_channel(CHANNELS["ANNOUNCEMENTS"])
    try:
        message = await channel.fetch_message(message_id)
    except:
        return await ctx.send("❌ Giveaway message not found. Make sure the ID is correct.")

    # Fetch users who reacted with 🎉
    reaction = discord.utils.get(message.reactions, emoji="🎉")
    if not reaction:
        return await ctx.send("❌ No 🎉 reactions found on that message.")

    users = [user async for user in reaction.users() if not user.bot]

    if not users:
        return await ctx.send("🐒 'Nobody entered. Management is keeping the loot!'")

    # The Weighted Raffle Pool
    pool = []
    for user in users:
        weight = 1 
        member = ctx.guild.get_member(user.id)
        
        if member:
            # Check for Booster weight
            if any(role.id == PERK_ROLES['BOOSTER']['id'] for role in member.roles):
                weight = PERK_ROLES['BOOSTER']['weight']
            # Check for High Roller weight
            elif any(role.id == PERK_ROLES['HIGH_ROLLER']['id'] for role in member.roles):
                weight = PERK_ROLES['HIGH_ROLLER']['weight']
        
        pool.extend([user] * weight)

    # Random selection logic
    winners = []
    # min() ensures we don't try to pick more people than actually entered
    for _ in range(min(winners_count, len(set(pool)))):
        winner = random.choice(pool)
        winners.append(winner.mention)
        # Remove winner from pool to prevent picking the same person twice
        pool = [u for u in pool if u != winner]

    # Announce the results
    result_embed = discord.Embed(
        title="🏆 THE RESULTS ARE IN",
        description=f"Management has reviewed the entries.\n\n**Winners:** {', '.join(winners)}",
        color=discord.Color.green()
    )
    result_embed.set_footer(text="Contact Management to claim your loot!")
    
    await channel.send(content=f"🔔 {', '.join(winners)}", embed=result_embed)



ANNOUNCEMENT_CHANNEL_ID = 1493441640529137885
RUMBLE_ROLE_ID = PERK_ROLES["RUMBLE_PASS"]["id"]


# This ensures on_raw_reaction_add knows which message to watch
CURRENT_RUMBLE_ID = None 

@bot.command()
@commands.has_permissions(administrator=True)
async def post_rumble(ctx):
    global CURRENT_RUMBLE_ID
    
    # Target channel (Weekly Rumble)
    rumble_channel = bot.get_channel(1493441640529137885)
    if not rumble_channel:
        return await ctx.send("❌ Error: Weekly Rumble channel not found.")

    image_path = "images/hoodmunkie.png"
    
    embed = discord.Embed(
        title="⚔️ THE WEEKLY JUNGLE RUMBLE IS LIVE! ⚔️",
        description=(
            "The hunt has begun. A new week, a new pot, and new victims.\n\n"
            "💰 **Starting Pot:** `50,000 🍌`\n"
            "📈 **The Jungle Tax:** Every successful heist adds **5%** to the pot!\n"
            "🗓️ **Ends:** Sunday at Midnight\n\n"
            "**Type `!top_heists` to see who is currently leading the pack!\n\n**"
        ),
        color=discord.Color.gold(),
        timestamp=datetime.datetime.now()
    )

    # --- THE PERKS & ROLES SECTION ---
    embed.add_field(
        name="💎 RUMBLE ROLES & PERKS",
        value=(
            "• **🥥 Coconut Shield:** Reduces 'Seize' penalties by 50%.\n"
            "• **💰 Heist Master:** +25% Payout Boost on all successful robberies.\n"
            "• **🥷 Shadow Legend:** +15% Success rate; harder for Mods to track.\n"
            "• **💰 Payout Booster:** General 10% increase to all Rumble earnings.\n"
            "• **🧤 Petty Thief:** No entry fee required; 5% success bonus.\n\n"
        ),
        inline=False
    )

    # --- THE RULES SECTION ---
    embed.add_field(
        name="\n📜 THE JUNGLE LAWS",
        value=(
            "1. **Entry:** React with ⚔️ within 24hrs or buy a Rumble Pass.\n"
            "2. **Objective:** Rack up successful `!rob` attempts.\n"
            "3. **Payout:** Top 3 Munkies split the pot at the end of the week."
        ),
        inline=False
    )

    embed.set_footer(text="Click the reaction below to join. Check !top_heists often.")

    try:
        file = discord.File(image_path, filename="hoodmunkie.png")
        embed.set_image(url="attachment://hoodmunkie.png")
        announcement_msg = await rumble_channel.send(file=file, embed=embed)
    except FileNotFoundError:
        announcement_msg = await rumble_channel.send(embed=embed)

    # Update Global ID for the reaction listener
    CURRENT_RUMBLE_ID = announcement_msg.id
    with open("rumble_id.txt", "w") as f:
        f.write(str(announcement_msg.id))

    await announcement_msg.add_reaction("⚔️")
    await ctx.send(f"✅ Rumble Live! Check <#{rumble_channel.id}>", delete_after=5)

@bot.listen("on_raw_reaction_add")
async def handle_rumble_reaction(payload):
    """
    Listens for the sword reaction and grants the Rumble Participant role.
    """
    global CURRENT_RUMBLE_ID

    if str(payload.emoji) == "⚔️":
        guild = bot.get_guild(payload.guild_id)
        if not guild:
            return

        # 1. Try to get from cache
        member = guild.get_member(payload.user_id)
        
        # 2. If not in cache, FETCH from Discord API (The fix)
        if member is None:
            try:
                member = await guild.fetch_member(payload.user_id)
            except discord.HTTPException:
                return # Member not found or left

        if not member or member.bot:
            return

        # 3. Use the ROLE_DICTIONARY or hardcoded name
        role = discord.utils.get(guild.roles, name="RUMBLE_PASS")


class RumbleManager:
    def __init__(self):
        self.base_prize = 50000 
        
    async def get_leaderboard_and_payout(self, guild):
        # Fetch top 3 robbers from Django
        top_players = await sync_to_async(lambda: list(
            DiscordUser.objects.filter(weekly_heists__gt=0).order_by('-weekly_heists')[:3]
        ))()
        
        if not top_players:
            return "🌑 **RUMBLE RESULTS:** No successful heists were recorded this week. The pot carries over!"

        pot = self.base_prize 
        splits = [0.50, 0.30, 0.20]
        medals = ["🥇", "🥈", "🥉"]
        results = []

        for i, user_data in enumerate(top_players):
            if i >= len(splits): break
            
            winnings = int(pot * splits[i])
            user_data.munkiebucks += winnings
            await sync_to_async(user_data.save)()
            
            # Try to get the member name for the report
            member = guild.get_member(user_data.discord_id)
            name = member.display_name if member else f"Unknown Munkie ({user_data.discord_id})"
            
            results.append(f"{medals[i]} **{name}** — {winnings:,} 🍌 ({user_data.weekly_heists} heists)")

        report_embed = discord.Embed(
            title="🏆 THE RUMBLE HAS ENDED",
            description="\n".join(results),
            color=discord.Color.purple()
        )
        report_embed.set_footer(text=f"The pot has reset to {self.base_prize:,} 🍌")
        return report_embed

    async def reset_weekly_stats(self, guild):
        # Reset everyone's weekly heist count
        await sync_to_async(DiscordUser.objects.all().update)(weekly_heists=0)
        
        # Strip the Rumble Pass role from everyone to force re-entry
        role = guild.get_role(CHANNELS["RUMBLE_PASS_ROLE_ID"]) # Adjust key name if needed
        if role:
            for member in role.members:
                try: await member.remove_roles(role)
                except: continue

rumble_mgr = RumbleManager()

@tasks.loop(hours=168) # 7 Days
async def weekly_rumble_announcement():
    global CURRENT_RUMBLE_ID
    
    channel = bot.get_channel(ANNOUNCEMENT_CHANNEL_ID)
    guild = bot.get_guild(GUILD_ID)
    if not channel or not guild: 
        return

    # --- STEP 1: PAYOUT PREVIOUS WINNERS ---
    # This uses the RumbleManager logic we discussed earlier
    report_embed = await rumble_mgr.get_leaderboard_and_payout(guild)
    await channel.send(embed=report_embed)
    
    # --- STEP 2: RESET DATABASE & STRIP ROLES ---
    await rumble_mgr.reset_weekly_stats(guild)
    
    # --- STEP 3: POST THE NEW RUMBLE MESSAGE ---
    image_path = "images/hoodmunkie.png"
    
    new_embed = discord.Embed(
        title="⚔️ THE WEEKLY JUNGLE RUMBLE IS LIVE!",
        description=(
            "The hunt has begun anew. React below to enter.\n\n"
            "💰 **Starting Pot:** `50,000 🍌`\n"
            "📅 **Ends:** Sunday at Midnight"
        ),
        color=discord.Color.gold(),
        timestamp=datetime.datetime.now()
    )
    # (Add your fields for Perks and Rules here like in your post_rumble command)

    try:
        file = discord.File(image_path, filename="hoodmunkie.png")
        new_embed.set_image(url="attachment://hoodmunkie.png")
        new_msg = await channel.send(file=file, embed=new_embed)
    except FileNotFoundError:
        new_msg = await channel.send(embed=new_embed)

    # --- STEP 4: UPDATE THE BOT'S MEMORY ---
    # Update the Global Variable
    CURRENT_RUMBLE_ID = new_msg.id
    
    # Update the Persistent File (for bot restarts)
    with open("rumble_id.txt", "w") as f:
        f.write(str(new_msg.id))

    # Add the initial reaction
    await new_msg.add_reaction("⚔️")
    print(f"✅ New Weekly Rumble Started. ID: {new_msg.id}")


@bot.command()
async def rumble(ctx):
    prize_pool = "50,000"
    
    embed = discord.Embed(
        title="⚔️ THE WEEKLY JUNGLE RUMBLE",
        description=(
            f"**The Hunt is On:** The top 3 players with the most successful robberies this week split the pot.\n\n"
            f"💰 **Grand Prize Pool:** `50,000 🍌`\n"
            f"📅 **Ends:** `Sunday at Midnight`"
        ),
        color=discord.Color.gold()
    )
    
    embed.add_field(
        name="🎫 HOW TO ENTER",
        value=(
            f"1. **FREE:** React to the post in <#{ANNOUNCEMENT_CHANNEL_ID}>\n"
            f"2. **LATE:** Buy the `RUMBLE_PASS` in the `!shop`."
        ),
        inline=False
    )
    
    # Optional: Fetch current Top 1
    top_one = await sync_to_async(lambda: DiscordUser.objects.order_code('-weekly_heists').first())()
    leader_text = f"<@{top_one.discord_id}> with {top_one.weekly_heists} heists" if top_one else "No one yet!"
    
    embed.add_field(name="👑 CURRENT LEADER", value=leader_text)
    
    await ctx.send(embed=embed)

@bot.command()
async def top_heists(ctx):
    """Displays the current Weekly Rumble Leaderboard with the Hoodmunkie visual."""
    
    # 1. Fetch Top 5 users from Django DB
    # We order by weekly_heists (descending)
    top_players = await sync_to_async(lambda: list(
        DiscordUser.objects.filter(weekly_heists__gt=0).order_by('-weekly_heists')[:5]
    ))()

    image_path = "images/hoodmunkie.jpeg"
    has_image = os.path.exists(image_path)

    embed = discord.Embed(
        title="🏆 JUNGLE RUMBLE LEADERBOARD",
        description="The current hierarchy of the streets. The top 3 at Sunday midnight split the pot!",
        color=0xFFD700 # Gold
    )

    if not top_players:
        embed.description = "The streets are quiet... No successful heists recorded yet this week."
    else:
        leaderboard_text = ""
        medals = ["🥇", "🥈", "🥉", "👤", "👤"]
        
        for i, user in enumerate(top_players):
            # Try to get member object for a cleaner name, fallback to ID
            member = ctx.guild.get_member(user.discord_id)
            name = member.display_name if member else f"Munkie_{user.discord_id}"
            
            leaderboard_text += f"{medals[i]} **{name}** — `{user.weekly_heists}` heists\n"
        
        embed.add_field(name="Current Standings", value=leaderboard_text, inline=False)

    # 2. Add Potential Payout Info
    # Based on your 50,000 base prize
    embed.add_field(
        name="💰 Estimated Payouts",
        value=(
            "1st: **25,000 🍌** (50%)\n"
            "2nd: **15,000 🍌** (30%)\n"
            "3rd: **10,000 🍌** (20%)"
        ),
        inline=True
    )

    embed.set_footer(text="Keep robbing to climb. The Heat is always watching.")

    # 3. Handle the hoodmunkie.jpeg attachment
    if has_image:
        file = discord.File(image_path, filename="hoodmunkie.jpeg")
        embed.set_image(url="attachment://hoodmunkie.jpeg")
        await ctx.send(file=file, embed=embed)
    else:
        await ctx.send(embed=embed)

# ------------------------------------ !rob -------------------------------

ANNOUNCEMENTS = 1492212048279376104

async def get_thief_stats(attacker_roles, defender_roles):
    # Default values
    steal_max_mod = 1.0
    rob_success_mod = 1.0 # 1.0 = 100% of base chance
    fail_fine_mod = 1.0

    # Attacker Logic
    if PERK_ROLES["PETTY_THIEF"]["id"] in attacker_roles:
        steal_max_mod += 0.10
    if PERK_ROLES["HEIST_MASTER"]["id"] in attacker_roles:
        steal_max_mod += 0.20
        # You'd handle the "Higher Floor" inside the rob command logic

    # Defender Logic
    if PERK_ROLES["COCONUT_SHIELD"]["id"] in defender_roles:
        rob_success_mod -= 0.15
    if PERK_ROLES["JUNGLE_WARDEN"]["id"] in defender_roles:
        rob_success_mod -= 0.25
        fail_fine_mod = 2.0

    return steal_max_mod, rob_success_mod, fail_fine_mod
# --- CUSTOM COOLDOWN MAPPING ---
# Define your role ID for the Rumble Pass here
RUMBLE_PASS_ROLE_ID = 1493429590088224988 

def has_rumble_pass(ctx):
    # Standardize author for both text and interactions
    author = ctx.author if hasattr(ctx, 'author') else ctx.user
    return any(role.id == RUMBLE_PASS_ROLE_ID for role in author.roles)

ANNOUNCEMENT_LOG_ID = 1492212048279376104
# --- GLOBAL SCOPE (Top of file) ---
ROB_COOLDOWN = commands.CooldownMapping.from_cooldown(1, 1800, commands.BucketType.user)

# --- THE COMMAND ---
@bot.command(name="rob", aliases=["steal", "yoink"])
async def rob(ctx, target: discord.Member = None):
    # 1. MANUAL COOLDOWN LOGIC (Fixes the AttributeError)
    bucket = ROB_COOLDOWN.get_bucket(ctx.message)
    retry_after = bucket.update_rate_limit()

    # 2. RUMBLE PASS CHECK
    has_pass = any(role.id == RUMBLE_PASS_ROLE_ID for role in ctx.author.roles)
    
    if has_pass:
        retry_after = None  # Bypass for pass holders

    if retry_after:
        m, s = int(retry_after // 60), int(retry_after % 60)
        return await ctx.send(f"⏳ **CHILL OUT.** Try again in `{m}m {s}s`.")


    # --- 1. IMPORTS & INITIALIZATION ---
    from bot_engine.models import DiscordUser, GlobalSettings, JailLog
    from asgiref.sync import sync_to_async
    import os, random, asyncio


    # Fetch/Update Attacker Info
    attacker_db, _ = await sync_to_async(DiscordUser.objects.get_or_create)(discord_id=ctx.author.id)
    if attacker_db.username != ctx.author.name:
        attacker_db.username = ctx.author.name
        await sync_to_async(attacker_db.save)()

    # Fetch Global Settings
    settings, _ = await sync_to_async(GlobalSettings.objects.get_or_create)(id=1)
    server_heat = settings.server_heat

    # --- 2. DYNAMIC COOLDOWN CHECK ---
    has_pass = any(role.id == RUMBLE_PASS_ROLE_ID for role in ctx.author.roles)
    cooldown_time = 600 if has_pass else 1800 
    
    
    
    # 1. DYNAMIC COOLDOWN CHECK

    
    if retry_after:
        # Calculate time
        minutes = int(retry_after // 60)
        seconds = int(retry_after % 60)
        
        # Select a "Heat" message based on time remaining
        if minutes > 15:
            status = "The Munkie Cops are literally right behind you!"
        elif minutes > 5:
            status = "The sirens are still audible in the distance."
        else:
            status = "The heat is dying down, but it's not safe yet."

        embed = discord.Embed(
            title="⏳ CHILL OUT",
            description=f"{status}\n\n**Time Remaining:** `{minutes}m {seconds}s`",
            color=0xFFAA00
        )
        embed.set_footer(text="Tip: Rumble Pass holders have shorter cooldowns!")
        
        # Use a random "Munkie" expression for the cooldown thumbnail
        img_path = random.choice(BOT_IMAGES["RANDOM_MUNKIE"])
        if os.path.exists(img_path):
            file = discord.File(img_path, filename="wait.png")
            embed.set_thumbnail(url="attachment://wait.png")
            return await ctx.send(file=file, embed=embed)
        
        return await ctx.send(embed=embed)

    # --- 3. TARGET SELECTION ---
    if target is None:
        eligible = [m for m in ctx.guild.members if not m.bot and m.id != ctx.author.id]
        if not eligible:
            return await ctx.send("🌴 *'The jungle is empty... no one here to rob!'*")
        target = random.choice(eligible)
        await ctx.send(f"🎲 **RANDOM TARGET:** You're jumping **{target.display_name}**!")

    if target.id == ctx.author.id:
        return await ctx.send("🐒 *'Robbing yourself? Lay off the coconuts.'*")

    target_db, _ = await sync_to_async(DiscordUser.objects.get_or_create)(discord_id=target.id)

    if target_db.munkiebucks < 100:
        return await ctx.send(f"⚠️ *'{target.display_name} is too poor. Management says let 'em be.'*")

    # --- 4. CALCULATE ODDS ---
    user_role_ids = [role.id for role in ctx.author.roles]
    luck_boost, pay_boost, _ = await get_user_boosts(user_role_ids)
    
    base_chance = 0.50 + luck_boost
    success_chance = base_chance / server_heat
    payout_multiplier = 1.0 + pay_boost

    # --- 5. EXECUTION ---
    status_msg = await ctx.send(f"🕵️‍♂️ **{ctx.author.display_name}** is creeping toward **{target.display_name}**...")
    await asyncio.sleep(2) 

    if random.random() < success_chance:
        # --- SUCCESS PATH ---
        base_theft_percent = random.uniform(0.1, 0.3)
        amount_stolen = int((target_db.munkiebucks * base_theft_percent) * payout_multiplier)
        
        attacker_db.munkiebucks += amount_stolen
        target_db.munkiebucks -= amount_stolen
        attacker_db.weekly_heists += 1 
        
        embed = discord.Embed(
            title="✅ HEIST SUCCESS!",
            description=f"**{ctx.author.display_name}** made off with **{amount_stolen:,}** 🍌 from **{target.display_name}**!",
            color=discord.Color.green()
        )
        embed.set_footer(text=f"Rumble Pass Active: {'Yes' if has_pass else 'No'}")
        
        # Safe Image Handling
        img_path = BOT_IMAGES.get("ROBBERY_SUCCESS", "images/hoodmunkie.png") # Default fallback
        if os.path.exists(img_path):
            file = discord.File(img_path, filename="hoodmunkie.png")
            embed.set_thumbnail(url="attachment://hoodmunkie.png")
            await status_msg.delete()
            await ctx.send(file=file, embed=embed)
        else:
            await status_msg.edit(content=None, embed=embed)

    else:
        # --- FAILURE PATH (BUSTED) ---
        from bot_engine.models import JailLog
        
        # 1. Decide Fate: 50% Jail, 50% Heavy Fine
        is_jail_sentence = random.random() < 0.50
        fine = 500
        
        # Perk Check
        has_shield = any(r.id == PERK_ROLES["COCONUT_SHIELD"]["id"] for r in ctx.author.roles)
        if has_shield: fine = int(fine * 0.5)

        if is_jail_sentence:
            attacker_db.is_jailed = True
            attacker_db.munkiebucks = max(0, attacker_db.munkiebucks - fine)
            await sync_to_async(JailLog.objects.create)(user=attacker_db, victim_id=target.id, was_bailed=False)
            title, color = "⚖️ SENTENCED TO JAIL!", discord.Color.dark_red()
            verdict_text = "Locked Up ⛓️"
        else:
            attacker_db.munkiebucks = max(0, attacker_db.munkiebucks - (fine * 2))
            title, color = "🚨 HEAVY FINE!", discord.Color.orange()
            verdict_text = f"Fined {fine*2:,} 🍌"

        # --- 2. IMAGE SELECTION ---
        # Pick a random image from your BUSTED_RANDOMS list
        busted_list = BOT_IMAGES.get("BUSTED_RANDOMS", ["images/munkiecop.png"])
        selected_img = random.choice(busted_list)

        # --- 3. LOCAL MESSAGE (Where the command was typed) ---
        embed = discord.Embed(title=title, description=f"**{ctx.author.name}** was caught!\n**Verdict:** {verdict_text}", color=color)
        if os.path.exists(selected_img):
            file = discord.File(selected_img, filename="busted.png")
            embed.set_thumbnail(url="attachment://busted.png")
            await status_msg.delete()
            await ctx.send(file=file, embed=embed)
        else:
            await status_msg.edit(content=None, embed=embed)

        # --- 4. PUBLIC ANNOUNCEMENT (Crime Log) ---
        announcement_ch = bot.get_channel(ANNOUNCEMENT_LOG_ID) 
        if announcement_ch:
            pub_embed = discord.Embed(
                title="📰 SPEAKEASY CRIME LOG",
                description=f"**Criminal:** {ctx.author.mention}\n**Victim:** {target.mention}\n**Verdict:** {verdict_text}",
                color=color
            )
            # Create a FRESH file object for the second channel send
            if os.path.exists(selected_img):
                pub_file = discord.File(selected_img, filename="announcement_busted.png")
                pub_embed.set_image(url="attachment://announcement_busted.png")
                await announcement_ch.send(file=pub_file, embed=pub_embed)
            else:
                await announcement_ch.send(embed=pub_embed)

    await sync_to_async(attacker_db.save)()
    await sync_to_async(target_db.save)()

# --- Cooldown Error Handler ---
@rob.error
async def rob_error(ctx, error):
    if isinstance(error, commands.CommandOnCooldown):
        # Format the remaining time into minutes
        minutes = round(error.retry_after / 60)
        msg = f"⏳ **Chill out, bandit!** You can rob again in {minutes} minutes."
        
        # Add a "vibe" tip for the Rumple Pass
        msg += "\n*Tip: Users with the **Rumple Pass** have no cooldown!*"
        
        if hasattr(ctx, 'reply'):
            await ctx.reply(msg)
        else:
            await ctx.response.send_message(msg, ephemeral=True)


@bot.command()
async def bail(ctx):
    user = DiscordUser.objects.get(discord_id=ctx.author.id)
    bail_cost = 250

    if not user.is_jailed:
        return await ctx.send("🐒 'You're not in jail. Want to be?'")

    if user.munkiebucks < bail_cost:
        return await ctx.send(f"🐒 'You don't have the 🍌 {bail_cost} to pay bail. Keep rotting!'")

    user.munkiebucks -= bail_cost
    user.is_jailed = False
    user.save()
    await ctx.send(f"🔓 You paid 🍌 {bail_cost} Munkiebucks and are free from Jungle Jail! Stay clean.")

@rob.error
async def rob_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("🐒 *'Who exactly are you trying to rob? The air? Mention a patron to swipe from, kid!'*")
    elif isinstance(error, commands.MemberNotFound):
        await ctx.send("🐒 *'I don't recognize that face. You can't rob someone who isn't even in the building.'*")
    else:
        # Log other errors so you can still see them in the terminal
        print(f"Error in rob command: {error}")

async def get_most_wanted():
    # Filter for ROBBERY category and positive amounts (the gain)
    # Order by amount descending
    top_heists = await sync_to_async(lambda: list(
        Transaction.objects.filter(category="ROBBERY", amount__gt=0)
        .order_by('-amount')[:5]
    ))()
    return top_heists

# ------------------------------------ !shop -------------------------------

@bot.command()
async def shop(ctx):
    # Fetch perks from Django
    perks = await sync_to_async(list)(Perk.objects.all())
    
    if not perks:
        return await ctx.send("🐒 'The shelves are bare! Check back later when the shipment arrives.'")

    embed = discord.Embed(
        title="🐒 Munkiebot's Jungle Bar & Casino",
        description="*The bartender wipes the counter with a dirty rag.* \n'Pick your poison from the menu below!'",
        color=0xFFD700
    )
    
    # Use the image URL generated earlier
    embed.set_thumbnail(url="attachment://munkiebot.jpg") 

    for p in perks:
        embed.add_field(name=f"🍌 {p.name}", value=f"Cost: {p.price}\n*{p.description}*", inline=False)

    # Attach the dropdown view
    view = PerkShopView(perks)
    await ctx.send(embed=embed, view=view)

class PerkSelect(discord.ui.Select):
    def __init__(self, perks):
        # Create the options for the dropdown
        options = [
            discord.SelectOption(
                label=p.name, 
                description=f"Price: 🍌 {p.price}", 
                value=str(p.id),
                emoji="🍌"
            ) for p in perks
        ]
        super().__init__(placeholder="Choose your jungle treasure...", options=options)

    async def callback(self, interaction: discord.Interaction):
        # Get the selected Perk and the User from the database
        perk = await sync_to_async(Perk.objects.get)(id=int(self.values[0]))
        user, _ = await sync_to_async(DiscordUser.objects.get_or_create)(discord_id=interaction.user.id)

        # 1. Check if they already have the role
        role = interaction.guild.get_role(perk.role_id)
        if role in interaction.user.roles:
            return await interaction.response.send_message(f"🐒 'You already have **{perk.name}**, pal. Don't be greedy!'", ephemeral=True)

        # 2. Check if they can afford it
        if user.munkiebucks < perk.price:
            return await interaction.response.send_message(f"🐒 'You're short on Munkiebucks! You need 🍌 {perk.price - user.munkiebucks} more.'", ephemeral=True)

        # 3. Process the Transaction
        user.munkiebucks -= perk.price
        await sync_to_async(user.save)()
        
        try:
            await interaction.user.add_roles(role)
            await interaction.response.send_message(f"🎊 **DEAL!** Munkiebot slides the **{perk.name}** across the counter. (Remaining: 🍌 {user.munkiebucks})", ephemeral=True)
        except Exception as e:
            await interaction.response.send_message("🚨 'I tried to give you the role, but the jungle vines (permissions) are too tight!'", ephemeral=True)

class PerkShopView(discord.ui.View):
    def __init__(self, perks):
        super().__init__()
        self.add_item(PerkSelect(perks))
# Purchase logic (simplified)
@bot.command()
async def buy(ctx, *, item_name: str):
    # 1. Fetch user and perk safely using sync_to_async
    user_data = await sync_to_async(DiscordUser.objects.filter(discord_id=ctx.author.id).first)()
    perk = await sync_to_async(Perk.objects.filter(name__iexact=item_name).first)()

    if not user_data:
        # Create user if they don't exist in DB yet
        user_data = await sync_to_async(DiscordUser.objects.create)(discord_id=ctx.author.id)

    if not perk:
        return await ctx.send("🐒 'Never heard of that item. Check the shop again, kid.'")

    # 2. Check balance (using munkiebucks field from your model)
    if user_data.munkiebucks < perk.price:
        return await ctx.send(f"❌ **INSUFFICIENT FUNDS:** You need **🍌 {perk.price:,}**, but you only have **🍌 {user_data.munkiebucks:,}**.")

    # 3. Handle Category logic (e.g., One Luck perk at a time)
    if perk.category == "LUCK":
        # Get all other Luck perk role IDs to remove them
        luck_perks = await sync_to_async(list)(Perk.objects.filter(category="LUCK"))
        luck_role_ids = [p.role_id for p in luck_perks if p.role_id != perk.role_id]
        
        for old_role_id in luck_role_ids:
            old_role = ctx.guild.get_role(old_role_id)
            if old_role in ctx.author.roles:
                await ctx.author.remove_roles(old_role)

    # 4. Deduct money and Save
    user_data.munkiebucks -= perk.price
    
    @sync_to_async
    def finalize_purchase():
        user_data.save()
        # Record the transaction in your new Audit Log
        Transaction.objects.create(
            user=user_data,
            amount=-perk.price,
            category="PURCHASE",
            description=f"Purchased Perk: {perk.name}"
        )
    
    await finalize_purchase()

    # ... (Your previous balance checking and deduction logic) ...

    # 5. Grant Discord Role
    role = ctx.guild.get_role(perk.role_id)
    
    if role:
        try:
            # Check if the bot's top role is high enough
            if ctx.guild.me.top_role <= role:
                await ctx.send(f"❌ **HIERARCHY ERROR:** My role must be higher than **{role.name}** to give it to you. Fix this in Server Settings!")
                return

            await ctx.author.add_roles(role)
            await ctx.send(f"✅ **DEAL SEALED:** You bought **{perk.name}**! Your new balance is **🍌 {user_data.munkiebucks:,}**.")
            
        except discord.Forbidden:
            await ctx.send("❌ **PERMISSION DENIED:** I have the 'Manage Roles' permission, but I still can't give this role. Check hierarchy!")
        except Exception as e:
            await ctx.send(f"⚠️ **TECHNICAL GLITCH:** Failed to add role: {e}")
    else:
        await ctx.send(f"⚠️ **ERROR:** I found the item in the DB, but ID `{perk.role_id}` doesn't exist in this Discord server!")

# ------------------------------------ Casino -------------------------------

#User Perks
async def get_user_boosts(user_role_ids): # Changed argument name to be explicit
    """Calculates modifiers from PERK_ROLES based on user's roles."""
    total_luck = 0.05 
    total_pay_mod = 0.0
    total_payout_mult = 1.0 

    for perk_name, data in PERK_ROLES.items():
        # Check if the perk's ID exists in the list we passed in
        if data.get("id") in user_role_ids:
            total_luck += data.get("luck_mod", 0.0)
            total_pay_mod += data.get("pay_mod", 0.0)
            
            if "payout_mult" in data:
                total_payout_mult *= data["payout_mult"]

    return total_luck, total_pay_mod, total_payout_mult
from asgiref.sync import sync_to_async

async def process_transaction(user_id, amount, description, is_win=True):
    """
    Updates the user's balance and logs the activity using your specific Django schema.
    """
    # 1. Get the user and update the balance
    # Make sure 'balance' is the correct field name on your DiscordUser model
    user = await sync_to_async(DiscordUser.objects.get)(discord_id=user_id)
    user.munkiebucks += amount 
    await sync_to_async(user.save)()

    # 2. Log to the Transaction table using your model's exact field names
    await sync_to_async(Transaction.objects.create)(
        user=user,
        display_name=user.display_name, # Pulling from your DiscordUser model
        amount=amount,
        category=Transaction.Type.GAMBLE, # Matches your GAMBLE text choice
        description=description # Matches your CharField
    )
    
    print(f"[ECONOMY LOG] {user.display_name}: {amount} | {description}")

@bot.command()
@commands.has_permissions(administrator=True)
async def postmanifesto(ctx):
    """Posts the Casino Manifesto with ffnmunkie.jpeg in the footer."""
    
    # Define paths - assuming they are in your /images/ subfolder
    hero_img_path = os.path.join(os.path.dirname(__file__), "images", "Coconut_High_Low_Interface.png")
    footer_img_path = os.path.join(os.path.dirname(__file__), "images", "ffnmunkie.jpeg")

    embed = discord.Embed(
        title="\N{TUMBLER GLASS} MUNKIEBOT CASINO: THE OFFICIAL MANIFESTO",
        description=(
            "Welcome to the Jungle's best-kept secret. This is the official guide "
            "to climbing the economic food chain.\n\n"
            "**Use the commands below to begin your grind.**"
        ),
        color=0x7B3F00
    )

    # ... [Insert your add_field logic from the previous step here] ...

    # 1. Main Banner Image (The Interface)
    embed.set_image(url="attachment://manifesto_hero.png")

    # 2. Footer Branding
    # We attach ffnmunkie.jpeg and reference it in the icon_url
    embed.set_footer(
        text="Fetish Fun Network • Munkiebot Security Division",
        icon_url="attachment://ffnmunkie.jpeg" 
    )

    # 3. Handle File Attachments
    files = []
    if os.path.exists(hero_img_path):
        files.append(discord.File(hero_img_path, filename="manifesto_hero.png"))
    
    if os.path.exists(footer_img_path):
        files.append(discord.File(footer_img_path, filename="ffnmunkie.jpeg"))

    try:
        await ctx.send(files=files, embed=embed)
        await ctx.message.delete()
    except Exception as e:
        await ctx.send(f"⚠️ Error loading manifesto visuals: {e}")



@bot.command()
@commands.has_permissions(administrator=True)
async def post_casino_guide(ctx):
    """Posts the fully updated Casino Guide with all games and ffnmunkie.jpeg."""
    
    # Pathing to your images folder
    img_path = os.path.join(os.path.dirname(__file__), "images", "ffnmunkie.jpeg")
    
    embed = discord.Embed(
        title="🎰 THE SPEAKEASY CASINO: HOUSE RULES",
        description=(
            "Welcome to the high-stakes floor. Before you place your bets, "
            "make sure you know the code of conduct. Munkiebot doesn't "
            "take kindly to card counters or sore losers.\n\n"
            "***"
        ),
        color=0x7B3F00 # Speakeasy Brown
    )

    # Section 1: The House Rules
    embed.add_field(
        name="📜 Casino Code of Conduct",
        value=(
            "• **The House Edge:** Luck is influenced by your Perks. Check your roles.\n"
            "• **No Refunds:** All bets are final once the command is processed.\n"
            "• **Anti-Exploit:** Anyone caught manipulating bot latency will be jailed.\n"
            "• **Daily Limits:** High-tier games have cooldowns to keep the economy stable."
        ),
        inline=False
    )

    # Section 2: Expanded Game Commands
    embed.add_field(
        name="🕹️ Game Floor & Commands",
        value=(
            "🎲 **`!roll <amount>`**\n*Classic dice duel against the house.*\n\n"
            "🃏 **`!blackjack <amount>`**\n*Beat the dealer. Don't bust over 21.*\n\n"
            "🎰 **`!slots <amount>`**\n*Pull the lever and match the icons.*\n\n"
            "🃏 **`!poker <amount>`**\n*Classic Video Poker. Hold the winning hand.*\n\n"
            "🥥 **`!highlow <amount>`**\n*Predict if the next card is higher or lower.*\n\n"
            "🎲 **`!craps <amount>`**\n*Chase the Point! Multi-stage dice game with high payouts.*\n\n"
            "🤥 **`!liar <amount>`**\n*Bluff Munkiebot. Receive your dice in DMs and bid for the pot.*"
        ),
        inline=False
    )

    # Section 3: The Perks (Active Boosts)
    embed.add_field(
        name="💎 Active Boosts",
        value=(
            "Check your status! Perks like **Silverback Luck** or **Pit Boss Eye** "
            "are applied automatically to your rolls and draws. If you don't have "
            "a perk, visit the shop to level up."
        ),
        inline=False
    )

    # Setting ffnmunkie.jpeg as the BIG central image
    embed.set_image(url="attachment://ffnmunkie.jpeg")
    
    embed.set_footer(text="Fetish Fun Network • Munkiebot Security Division")

    # Attachment & Sending Logic
    if os.path.exists(img_path):
        file = discord.File(img_path, filename="ffnmunkie.jpeg")
        try:
            await ctx.send(file=file, embed=embed)
            await ctx.message.delete()
        except Exception as e:
            print(f"Error posting casino guide: {e}")
    else:
        # Fallback if image is missing
        await ctx.send(content="⚠️ Error: `ffnmunkie.jpeg` missing in `/images/`.", embed=embed)


# --- The Wager Modal ---

import discord
from discord import ui

# --- THE POP-UP WINDOW (MODAL) ---
class UniversalWagerModal(ui.Modal):
    def __init__(self, game_type):
        super().__init__(title=f"🎰 Casino: {game_type.title()}")
        self.game_type = game_type # Stores 'roll', 'slots', or 'climb'

    bet_input = ui.TextInput(
        label="Enter Wager (🍌 Munkiebucks)",
        placeholder="How much you dropping, chimp?",
        min_length=1,
        max_length=8
    )

    async def on_submit(self, interaction: discord.Interaction):
        # 1. Acknowledge the interaction to prevent 404/Timeout
        await interaction.response.defer(ephemeral=True) 
        
        # 2. Validate the Bet
        try:
            bet_value = self.bet_input.value.strip()
            bet = int(bet_value)
            if bet <= 0:
                raise ValueError
        except ValueError:
            return await interaction.followup.send(
                "🐒 'That's not a real bet. Stop monkeying around!'", 
                ephemeral=True 
            )

        # 3. ROUTE TO THE CORRECT GAME
        user, _ = await sync_to_async(DiscordUser.objects.get_or_create)(discord_id=interaction.user.id)

        if self.game_type == "roll":
            await run_munkie_roll_logic(interaction, user, bet)
        elif self.game_type == "slots":
            await slots(interaction, bet=bet)
        elif self.game_type == "highlow":
            await highlow(interaction, bet=bet)
        elif self.game_type == "blackjack":
            await blackjack(interaction, bet=bet)
        elif self.game_type == "poker":
            await poker(interaction, bet=bet)
        elif self.game_type == "craps":
            await craps(interaction, bet=bet)
        elif self.game_type == "liar":
            await liar(interaction, bet=bet)

        # --- VINE CLIMB LOGIC START ---
        elif self.game_type == "climb":
            user_roles = [role.id for role in interaction.user.roles]
            # Added the third slot to handle the return from get_user_boosts
            luck_mod, pay_mod, _ = await get_user_boosts(user_roles)

            class BananaJackpotView(ui.View):
                def __init__(self, wager, luck, pay, user):
                    super().__init__(timeout=120)
                    self.wager = wager
                    self.luck = luck
                    self.pay = pay
                    self.user = user
                    self.level = 0
                    self.max_levels = 7
                    self.current_card = random.randint(1, 13)
                    self.has_save = True if luck >= 0.10 else False 

                def get_card_name(self, val):
                    return {1: "Ace", 11: "Jack", 12: "Queen", 13: "King"}.get(val, str(val))

                def create_game_embed(self, title, color, progress):
                    # Multiplier starts at 1.0 and goes up by 0.5 per level
                    current_mult = 1.0 + (self.level * 0.5) + self.pay
                    cash_out_val = int(self.wager * current_mult)
                    
                    embed = discord.Embed(title=f"🧗 {title}", color=color)
                    embed.add_field(name="Current Card", value=f"🃏 **{self.get_card_name(self.current_card)}**", inline=True)
                    embed.add_field(name="Next Level", value=f"📈 Level {self.level + 1}", inline=True)
                    embed.add_field(name="Progress", value=f"`{progress}`", inline=False)
                    embed.set_footer(text=f"Current Cash Out: {cash_out_val} Munkiebucks")
                    return embed

                async def process_guess(self, inter: discord.Interaction, guess_higher: bool):
                    next_card = random.randint(1, 13)
                    correct = (guess_higher and next_card >= self.current_card) or \
                              (not guess_higher and next_card <= self.current_card)

                    if correct:
                        self.level += 1
                        self.current_card = next_card
                        
                        if self.level == self.max_levels:
                            # 1. Calculate Winnings
                            jackpot_mult = 5.0 + self.pay
                            winnings = int(self.wager * jackpot_mult)
                            
                            # 2. Database Transaction
                            await process_transaction(self.user.id, winnings, "VINE CLIMB: JACKPOT")
                            
                            # 3. Create file object using BOT_IMAGES path
                            # This pulls "images/vinewin.png" from your dictionary
                            win_path = BOT_IMAGES.get("VINE_WIN")
                            file = discord.File(win_path, filename="vinewin.png")
                            
                            # 4. Build the Winner Embed
                            embed = discord.Embed(title="🍌 JACKPOT REACHED!", color=0xFFD700)
                            embed.description = f"You reached the very top!\n**Payout:** {winnings} Munkiebucks"
                            embed.set_image(url="attachment://vinewin.jpeg")
                            
                            # 5. Send with attachments
                            await inter.response.edit_message(embed=embed, attachments=[file], view=None)
                        
                        else:
                            # Normal progress (No local image needed for mid-steps usually)
                            progress = "✅" * self.level + "⬜" * (self.max_levels - self.level)
                            embed = self.create_game_embed("You climbed higher!", discord.Color.green(), progress)
                            await inter.response.edit_message(embed=embed, view=self)
                    else:
                        if self.has_save:
                            self.has_save = False
                            progress = "✅" * self.level + "⬜" * (self.max_levels - self.level)
                            embed = self.create_game_embed(f"✨ Luck Perk Saved You! (Was {self.get_card_name(next_card)})", discord.Color.purple(), progress)
                            await inter.response.edit_message(embed=embed, view=self)
                        else:
                            # FINAL LOSS
                            await process_transaction(self.user.id, -self.wager, f"Vine Snap Lvl {self.level}", is_win=False)
                            
                            # 1. Create file object using BOT_IMAGES path
                            # This pulls "images/vinelose.png" from your dictionary
                            lose_path = BOT_IMAGES.get("VINE_LOSE")
                            file = discord.File(lose_path, filename="vinelose.png")
                            
                            embed = discord.Embed(title="💢 ☠SNAP!🍃🍃 ", color=discord.Color.red())
                            embed.description = f"The card was **{self.get_card_name(next_card)}**.\nYou fell and lost **{self.wager}** Munkiebucks."
                            embed.set_image(url="attachment://vinelose.png")
                                
                            # 2. Send with attachments
                            await inter.response.edit_message(embed=embed, attachments=[file], view=None)
                @ui.button(label="Higher", style=discord.ButtonStyle.green, emoji="⬆️")
                async def higher(self, inter: discord.Interaction, button: ui.Button):
                    await self.process_guess(inter, True)

                @ui.button(label="Lower", style=discord.ButtonStyle.red, emoji="⬇️")
                async def lower(self, inter: discord.Interaction, button: ui.Button):
                    await self.process_guess(inter, False)

                @ui.button(label="Cash Out", style=discord.ButtonStyle.grey, emoji="💰")
                async def cash_out(self, inter: discord.Interaction, button: ui.Button):
                    if self.level == 0:
                        return await inter.response.send_message("You need to climb at least one level!", ephemeral=True)
                    
                    current_mult = 1.0 + (self.level * 0.5) + self.pay
                    winnings = int(self.wager * current_mult)
                    await process_transaction(self.user.id, winnings, f"Vine Cashout (Lvl {self.level})")
                    
                    embed = discord.Embed(title="💰 Cashed Out!", color=discord.Color.blue())
                    embed.description = f"You took your **{winnings}** Munkiebucks and climbed down."
                    await inter.response.edit_message(embed=embed, view=None)

            view = BananaJackpotView(bet, luck_mod, pay_mod, interaction.user)
            embed = view.create_game_embed("The Climb Begins", discord.Color.blurple(), "⬜" * view.max_levels)
            await interaction.followup.send(embed=embed, view=view)




    @ui.button(label="Vine Climb", style=discord.ButtonStyle.green, emoji="🧗")
    async def play_climb(self, interaction: discord.Interaction, button: ui.Button):
        # This opens the modal you just built
        await interaction.response.send_modal(UniversalWagerModal(game_type="climb"))

class CasinoLobbyView(ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    # DICE GAMES (Blurple)
    @ui.button(label="Banana Roll", style=discord.ButtonStyle.blurple, emoji="🎲")
    async def play_roll(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.send_modal(UniversalWagerModal(game_type="roll"))

    @ui.button(label="Munkie Craps", style=discord.ButtonStyle.blurple, emoji="🎲")
    async def play_craps(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.send_modal(UniversalWagerModal(game_type="craps"))

    # LUCK / SLOTS (Green)
    @ui.button(label="Munkie Slots", style=discord.ButtonStyle.green, emoji="🎰")
    async def play_slots(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.send_modal(UniversalWagerModal(game_type="slots"))

    @ui.button(label="Vine Climb", style=discord.ButtonStyle.green, emoji="🧗")
    async def play_climb(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.send_modal(UniversalWagerModal(game_type="climb"))

    # CARD GAMES (Grey/Secondary)
    @ui.button(label="High Low", style=discord.ButtonStyle.grey, emoji="👆")
    async def play_highlow(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.send_modal(UniversalWagerModal(game_type="highlow"))

    @ui.button(label="BlackJack", style=discord.ButtonStyle.grey, emoji="🃏")
    async def play_blackjack(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.send_modal(UniversalWagerModal(game_type="blackjack"))

    @ui.button(label="Gorilla Poker", style=discord.ButtonStyle.grey, emoji="🦍")
    async def play_poker(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.send_modal(UniversalWagerModal(game_type="poker"))

    # SPECIALTY (Red)
    @ui.button(label="Liar's Dice", style=discord.ButtonStyle.red, emoji="🙊")
    async def play_liars(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.send_modal(UniversalWagerModal(game_type="liar"))


@bot.command(name="casino")
async def casino(ctx):
    try:
        # 1. Pick a random path from your BOT_IMAGES dictionary
        image_path = random.choice(BOT_IMAGES["CASINO_RANDOMS"])
        
        # 2. Create the discord File object
        file = discord.File(image_path, filename="casino_image.png")
        
        embed = discord.Embed(
            title="🎰 tHe MuNkIE PiTt CASINO",
            description=(
                "🐒 *'Welcome to the floor, pal. Pick your poison.'*\n\n"
                "🎲 **Munkie Roll:** Classic dice. High wins.\n"
                "🎰 **Banana Slots:** Match the fruit for a jackpot.\n"
                "♠️ **BLACKJACK:** Can you get 21? Don't bust.\n"
                "🃏 **Gorilla Poker:** Straight Flush beats them all!\n"
                "🎲🎲 **Munkie Craps:** 7 or 11. Don't bust.\n"
                "🙊🎲 **Munkie Lies:** Can you bluff your way to victory?\n"
                "👆👇 **Highlow:** What's the next card? Bet you can call it."
            ),
            color=discord.Color.gold()
        )
        
        # Link the embed to the attached file
        embed.set_image(url="attachment://casino_image.png")
        embed.set_footer(text="Currency: 🍌 Munkiebucks")
        
        # 3. Send everything together
        await ctx.send(file=file, embed=embed, view=CasinoLobbyView())

    except FileNotFoundError:
        # Fallback if the image path is wrong
        await ctx.send("🎰 **The Munkie Pitt is Open!** (Image missing, check paths)", view=CasinoLobbyView())
    except Exception as e:
        print(f"Error in casino command: {e}")

# --- THE BUTTON VIEW ---
class RollLaunchView(ui.View):
    def __init__(self, user_roles, timeout=60):
        super().__init__(timeout=timeout)
        # Convert roles to a list of IDs immediately
        self.user_role_ids = [role.id for role in user_roles]
        
        # Manually trigger the style update
        self.apply_tailwind_styles()

    def apply_tailwind_styles(self):
        # Default Style
        self.place_bet_button.style = discord.ButtonStyle.secondary
        self.place_bet_button.label = "Place Wager"
        
        # Check Perks - Use .get() to prevent 'KeyError' crashes
        high_roller_id = PERK_ROLES.get("HIGH_ROLLER", {}).get("id")
        booster_id = PERK_ROLES.get("BOOSTER", {}).get("id")

        if high_roller_id in self.user_role_ids:
            self.place_bet_button.style = discord.ButtonStyle.success
            self.place_bet_button.label = "VIP High Roller Wager"
            self.place_bet_button.emoji = "💎"
        
        elif booster_id in self.user_role_ids:
            self.place_bet_button.style = discord.ButtonStyle.primary
            self.place_bet_button.label = "Booster Wager"
            self.place_bet_button.emoji = "🚀"

    @ui.button(label="Place Bet", style=discord.ButtonStyle.gray)
    async def place_bet_button(self, interaction: discord.Interaction, button: ui.Button):
        # Ensure UniversalWagerModal is defined and accepts game_type
        await interaction.response.send_modal(UniversalWagerModal(game_type="roll"))





# --- THE ROLL COMMAND ---
import asyncio
import random
import os

# --- 1. THE SHARED GAME LOGIC ---
# This can be called by the !roll command OR by the Modal
async def run_munkie_roll_logic(target, user_obj, bet):
    """
    target: ctx or interaction (where to send messages)
    user_obj: The Django DiscordUser object
    bet: The int amount
    """
    # [Insert your Suspense/Roll/Win/Loss logic here]
    # Example:
    win_chance = 0.38 # + your perk logic
    
    # Random Image Pick
    image_path = random.choice(BOT_IMAGES["CASINO_RANDOMS"])
    file = discord.File(image_path, filename="roll.png") if os.path.exists(image_path) else None

    # Determine Win
    if random.random() <= win_chance:
        user_obj.munkiebucks += bet 
        result_title = "🎉 JACKPOT!"
    else:
        user_obj.munkiebucks -= bet
        result_title = "💀 BUSTED"

    await sync_to_async(user_obj.save)()
    
    embed = discord.Embed(title=result_title, description=f"New Balance: {user_obj.munkiebucks}", color=0x00ff00)
    if file: embed.set_image(url="attachment://roll.png")
    
    # Send to the right place
    if isinstance(target, commands.Context):
        await target.send(file=file, embed=embed)
    else: # It's an interaction from a Modal
        await target.followup.send(file=file, embed=embed)

# --- 2. THE COMMAND ---
@bot.command(name="roll")
async def roll(ctx, bet: int = None):
    # Fetch user data first
    user, _ = await sync_to_async(DiscordUser.objects.get_or_create)(discord_id=ctx.author.id)

    if bet is None:
        # Show the button view if no bet is provided
        view = RollLaunchView(user_roles=ctx.author.roles)
        await ctx.send("🐒 'Click below to place your wager!'", view=view)
    else:
        # If they typed '!roll 50', call the logic directly
        if bet > user.munkiebucks:
            return await ctx.send("🐒 'You're too broke for that bet!'")
            
        # NOW CALLING THE LOGIC FUNCTION
        await run_munkie_roll_logic(ctx, user, bet)
# This must match the name 'munkie_roll' used above!
@roll.error
async def roll_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("🐒 *Munkiebot taps the sign on the bar.* \n'You gotta tell me how many Munkiebucks you're betting, kid! Try `!roll 50`.'")
    elif isinstance(error, commands.BadArgument):
        await ctx.send("🐒 'That's not a number. Have you been eating fermented berries again?'")


# ------------------------------------ High-Low Game -------------------------------
class HighLowView(discord.ui.View):
    def __init__(self, ctx, user, bet, initial_card, user_role_ids, luck_boost, pay_boost): # Now 8 slots!
        super().__init__(timeout=30.0)
        self.ctx = ctx
        self.user = user
        self.bet = bet
        self.current_card = initial_card
        self.user_role_ids = user_role_ids
        self.luck_boost = luck_boost  # Store it for later use
        self.pay_boost = pay_boost    # Store it for later use
        self.cards = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14]
        self.card_names = {11: "Jack", 12: "Queen", 13: "King", 14: "Ace"}

    def get_card_name(self, val):
        return self.card_names.get(val, str(val))

    async def process_guess(self, interaction: discord.Interaction, guess):
        try:
            # 1. Ownership Check
            author_id = self.ctx.author.id if hasattr(self.ctx, "author") else self.ctx.user.id
            if interaction.user.id != author_id:
                return await interaction.response.send_message("🐒 'Not your game!'", ephemeral=True)

            # 2. Logic & Calculations
            luck_chance = self.luck_boost 
            payout_mod = 0.8 + self.pay_boost
            
            possible_cards = [c for c in self.cards if c != self.current_card]
            next_card = random.choice(possible_cards)
            
            # Initial win check
            win = (guess == "high" and next_card > self.current_card) or \
                  (guess == "low" and next_card < self.current_card)
            initial_win = win

            # 3. Apply Perks (Check if PERK_ROLES exists)
            if not win:
                # Add role luck
                if "BOOSTER" in PERK_ROLES and PERK_ROLES["BOOSTER"]["id"] in self.user_role_ids:
                    luck_chance += 0.15
                if "SILVERBACK_LUCK" in PERK_ROLES and PERK_ROLES["SILVERBACK_LUCK"]["id"] in self.user_role_ids:
                    luck_chance += 0.20

                if random.random() < luck_chance:
                    winning_cards = [c for c in possible_cards if (c > self.current_card if guess == "high" else c < self.current_card)]
                    if winning_cards:
                        next_card = random.choice(winning_cards)
                        win = True # Force the win

            # 4. Payout Modifiers
            if "CLOVER_CHARM" in PERK_ROLES and PERK_ROLES["CLOVER_CHARM"]["id"] in self.user_role_ids:
                payout_mod += 0.15
            if "SILVERBACK_LUCK" in PERK_ROLES and PERK_ROLES["SILVERBACK_LUCK"]["id"] in self.user_role_ids:
                payout_mod += 0.50

            # 5. Final Payout
            if win:
                payout = int(self.bet * payout_mod)
                if payout < 1: payout = 1
                self.user.munkiebucks += payout
                color = discord.Color.green()
                luck_note = "\n✨ *Munkiebot Magic saved you!*" if not initial_win else ""
                result_text = f"✅ **WIN!** The card was a **{self.get_card_name(next_card)}**.\n\nMunkiebot slides you 🍌 **{payout}**! {luck_note}"
            else:
                self.user.munkiebucks -= self.bet
                color = discord.Color.red()
                result_text = f"❌ **LOSE!** The card was a **{self.get_card_name(next_card)}**.\n\nMunkiebot swipes your 🍌 **{self.bet}**."

            # 6. Database Save
            await sync_to_async(self.user.save)()

            # 7. Build Embed
            embed = discord.Embed(title="🥥 Coconut High-Low", description=result_text, color=color)
            
            # Check for BOT_IMAGES safely
            try:
                # 1. Check if BOT_IMAGES is a dictionary and has the key
                if isinstance(BOT_IMAGES, dict) and 'CASINO_RANDOM' in BOT_IMAGES:
                    casino_list = BOT_IMAGES['CASINO_RANDOM']
                    # 2. Make sure the list isn't empty before picking
                    if casino_list:
                        embed.set_image(url=random.choice(casino_list))
            except Exception as img_err:
                print(f"Image Error: {img_err}")
                # We don't crash the game if the image fails
                pass

            embed.set_footer(text=f"Balance: 🍌 {self.user.munkiebucks} | Payout: {payout_mod + 1:.2f}x")

            # 8. Disable UI
            for child in self.children:
                child.disabled = True

            # 9. FINAL SEND (The most important part)
            await interaction.response.edit_message(embed=embed, view=self)

        except Exception as e:
            # THIS WILL PRINT THE ERROR TO YOUR CONSOLE
            print(f"CRITICAL ERROR IN HIGHLOW: {e}")
            import traceback
            traceback.print_exc()
            if not interaction.response.is_done():
                await interaction.response.send_message("⚠️ Munkiebot tripped on a banana peel! (Error in game logic)", ephemeral=True)
    
    # --- 5. THE BUTTONS ---
    @discord.ui.button(label="Higher", style=discord.ButtonStyle.green, emoji="👆")
    async def high_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.process_guess(interaction, "high")

    @discord.ui.button(label="Lower", style=discord.ButtonStyle.red, emoji="👇")
    async def low_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.process_guess(interaction, "low")



@bot.command(name="highlow")
async def highlow(ctx, bet: int = 10):
    # --- STEP 1: Handle Interaction vs Text Context ---
    interaction = None
    if isinstance(ctx, discord.Interaction):
        interaction = ctx
        author = interaction.user
    else:
        author = ctx.author

    # --- STEP 2: Database & Perk Logic ---
    user, _ = await sync_to_async(DiscordUser.objects.get_or_create)(
        discord_id=author.id,
        defaults={'munkiebucks': 500}
    )

    if bet <= 0 or bet > user.munkiebucks:
        msg = "🐒 'You're too broke for that bet!'"
        if interaction:
            return await interaction.response.send_message(msg, ephemeral=True)
        return await ctx.send(msg)

    user_role_ids = [role.id for role in author.roles]
    luck_boost, pay_boost, _ = await get_user_boosts(user_role_ids)
    initial_card = random.randint(3, 10)

    # --- STEP 3: Setup Embed & View ---
    embed = discord.Embed(
        title="🥥 Coconut High-Low",
        description=f"Munkiebot reveals a **{initial_card}**.\n\nIs the next card **Higher** or **Lower**?",
        color=discord.Color.blue()
    )
    
    view = HighLowView(ctx, user, bet, initial_card, user_role_ids, luck_boost, pay_boost)

   # --- STEP 4: Smart Sending (Fail-Safe for missing images) ---
    img_path = os.path.join(os.path.dirname(__file__), 'munkiebot.jpeg')
    file = None
    
    if os.path.exists(img_path):
        file = discord.File(img_path, filename="munkiebot.jpeg")
        embed.set_thumbnail(url="attachment://munkiebot.jpeg")

    # Use a dictionary to build our response arguments
    send_params = {"embed": embed, "view": view}
    if file:
        send_params["file"] = file

    if interaction:
        if not interaction.response.is_done():
            await interaction.response.defer()
        await interaction.followup.send(**send_params)
    else:
        await ctx.send(**send_params)

# --- STEP 5: THE BUTTONS (These belong INSIDE the HighLowView class) ---
# Make sure these are indented inside the class, NOT inside the command above!
@discord.ui.button(label="Higher", style=discord.ButtonStyle.green, emoji="👆")
async def high_button(self, interaction: discord.Interaction, button: discord.ui.Button):
    await self.process_guess(interaction, "high")

@discord.ui.button(label="Lower", style=discord.ButtonStyle.red, emoji="👇")
async def low_button(self, interaction: discord.Interaction, button: discord.ui.Button):
    await self.process_guess(interaction, "low")



# ---------------------------------- BlackJack -------------------------------

class BlackjackView(discord.ui.View):
    def __init__(self, author, bet, user, win_chance, payout_mod, user_role_ids):
        super().__init__(timeout=90.0)
        self.owner = author
        self.bet = bet
        self.user = user
        self.win_chance = win_chance
        self.payout_mod = payout_mod
        self.user_role_ids = user_role_ids
        
        self.game_over = False
        # FIXED: Proper Unicode suits to avoid 'â™' encoding errors
        self.deck = [(rank, suit) for rank in range(2, 15) for suit in ['♠', '♥', '♦', '♣']]
        random.shuffle(self.deck)
        self.player_hand = [self.deck.pop(), self.deck.pop()]
        self.dealer_hand = [self.deck.pop(), self.deck.pop()]
        self.selected_img = random.choice(BOT_IMAGES.get('POKER_RANDOMS', []))

    def format_card(self, card):
        rank_map = {11: 'J', 12: 'Q', 13: 'K', 14: 'A'}
        return f"{rank_map.get(card[0], str(card[0]))}{card[1]}"

    def calculate_score(self, hand):
        score = 0
        aces = 0
        for rank, _ in hand:
            if rank == 14: # Ace
                aces += 1
                score += 11
            elif rank >= 10: # Face cards
                score += 10
            else:
                score += rank
        
        while score > 21 and aces:
            score -= 10
            aces -= 1
        return score

    def make_embed(self, result_msg, color):
        player_hand_str = " ".join([f"`{self.format_card(c)}`" for c in self.player_hand])
        dealer_hand_str = " ".join([f"`{self.format_card(c)}`" for c in self.dealer_hand])

        if not self.game_over:
            dealer_hand_str = f"`??` `{self.format_card(self.dealer_hand[1])}`"

        embed = discord.Embed(
            title="🃏 Munkiebot Blackjack", 
            description=f"> {result_msg}", 
            color=color
        )
        
        embed.add_field(
            name="Your Hand", 
            value=f"{player_hand_str}\n(Total: `{self.calculate_score(self.player_hand)}`)", 
            inline=True
        )
        
        embed.add_field(
            name="Dealer Hand", 
            value=f"{dealer_hand_str}", 
            inline=True
        )
        
        file = None
        if hasattr(self, 'selected_img') and self.selected_img and os.path.exists(self.selected_img):
            filename = os.path.basename(self.selected_img)
            file = discord.File(self.selected_img, filename=filename)
            embed.set_image(url=f"attachment://{filename}")

        return embed, file

    @discord.ui.button(label="Hit", style=discord.ButtonStyle.green)
    async def hit(self, itxn: discord.Interaction, btn: discord.ui.Button):
        if itxn.user.id != self.owner.id:
            return await itxn.response.send_message("🐒 'Not your seat!'", ephemeral=True)
            
        await itxn.response.defer() # Deferring means we MUST use edit_original_response
        self.player_hand.append(self.deck.pop())
        
        if self.calculate_score(self.player_hand) > 21:
            await self.finish_game(itxn, "Bust! Munkiebot takes the bananas.")
        else:
            embed, file = self.make_embed("You hit! What's next?", 0x1e293b)
            await itxn.edit_original_response(embed=embed, attachments=[file] if file else [])

    @discord.ui.button(label="Stand", style=discord.ButtonStyle.red)
    async def stand(self, itxn: discord.Interaction, btn: discord.ui.Button):
        if itxn.user.id != self.owner.id:
            return await itxn.response.send_message("🐒 'Wait your turn!'", ephemeral=True)
            
        await itxn.response.defer()
        self.game_over = True
        
        while self.calculate_score(self.dealer_hand) < 17:
            self.dealer_hand.append(self.deck.pop())
            
        p_score = self.calculate_score(self.player_hand)
        d_score = self.calculate_score(self.dealer_hand)
        
        if d_score > 21:
            await self.finish_game(itxn, "Dealer busted! You won! 🎉")
        elif p_score > d_score:
            await self.finish_game(itxn, "You won! 🎉")
        elif p_score < d_score:
            await self.finish_game(itxn, "Dealer wins. 🐒")
        else:
            await self.finish_game(itxn, "It's a push (tie).")

    async def finish_game(self, itxn, msg):
        self.game_over = True
        for child in self.children:
            child.disabled = True

        luck, pay_mod, pay_mult = await get_user_boosts(self.user_role_ids)
        p_score = self.calculate_score(self.player_hand)
        d_score = self.calculate_score(self.dealer_hand)
        
        multiplier = 0
        is_push = False

        if p_score <= 21:
            if d_score > 21 or p_score > d_score:
                multiplier = 1.0 
                if p_score == 21 and len(self.player_hand) == 2:
                    multiplier = 1.5 # Blackjack!
            elif p_score == d_score:
                is_push = True

        if multiplier > 0:
            final_payout = int((self.bet * (multiplier + pay_mod)) * pay_mult)
            net_profit = final_payout 
            result_color = 0x10b981
            result_text = f"💰 Won **🍌 {final_payout}**"
        elif is_push:
            net_profit = 0 
            result_color = 0x1e293b
            result_text = "🤝 It's a push. Your bet was returned."
        else:
            net_profit = -self.bet 
            result_color = 0xef4444
            result_text = f"💸 Lost **🍌 {self.bet}**"

        await EconomyManager.update_munkiebucks(self.owner.id, net_profit)

        status_msg = f"{msg}\n{result_text}"
        embed, file = self.make_embed(status_msg, result_color)

        try:
            await itxn.edit_original_response(embed=embed, view=self, attachments=[file] if file else [])
        except Exception as e:
            await itxn.channel.send(content=f"{self.owner.mention}", embed=embed)



@bot.command(name="blackjack", aliases=["bj"])
async def blackjack(ctx, bet: int = 10):
    # Handle Interaction vs Context
    author = ctx.user if isinstance(ctx, discord.Interaction) else ctx.author

    # Database Check
    user, _ = await sync_to_async(DiscordUser.objects.get_or_create)(
        discord_id=author.id, 
        defaults={'munkiebucks': 500}
    )

    if bet <= 0 or bet > user.munkiebucks:
        msg = "🐒 'You're trying to play on credit? Not in this jungle!'"
        if isinstance(ctx, discord.Interaction):
            return await ctx.response.send_message(msg, ephemeral=True)
        return await ctx.send(msg)

    # Fetch Boosts
    role_ids = [role.id for role in author.roles]
    luck_boost, pay_boost, total_payout_mult = await get_user_boosts(role_ids)

    # Base Stats & Role Perks
    win_chance = 0.38 + luck_boost
    payout_mod = 1.0 + pay_boost # Standard win is usually 1x the bet

    perks_active = []
    if PERK_ROLES["BOOSTER"]["id"] in role_ids: perks_active.append("🚀 Booster Luck")
    if PERK_ROLES["SILVERBACK_LUCK"]["id"] in role_ids: 
        win_chance += 0.05
        payout_mod += 0.5
        perks_active.append("🦍 Silverback")
    
    msg_status = f"Munkiebot deals... \n*{', '.join(perks_active)} active!*" if perks_active else "Munkiebot deals..."

    view = BlackjackView(
        author=author, 
        bet=bet, 
        user=user, 
        win_chance=win_chance, 
        payout_mod=payout_mod,
        user_role_ids=role_ids
    )

    embed, file = view.make_embed(msg_status, 0x1e293b)

    # --- SMART SENDING WITH IMAGE SUPPORT ---
    img_path = os.path.join(os.path.dirname(__file__), 'munkiebot.jpeg')
    embed, file = view.make_embed("Dealer stands on 17. Good luck!", 0x1e293b)

    if os.path.exists(img_path):
        file = discord.File(img_path, filename="munkiebot.jpeg")
        embed.set_thumbnail(url="attachment://munkiebot.jpeg")

    # This handles both standard commands and Modal/Slash interaction triggers
    if isinstance(ctx, discord.Interaction):
        if ctx.response.is_done():
            # If the modal already acknowledged the interaction, use followup
            await ctx.followup.send(embed=embed, view=view, file=file)
        else:
            # If this is the first time responding to the interaction
            await ctx.response.send_message(embed=embed, view=view, file=file)
    else:
        # Standard prefix command
        await ctx.send(embed=embed, view=view, file=file)

# ------------ Poker ---------------------
from utils import EconomyManager  # Assuming update_munkiebucks lives here


class PokerView(discord.ui.View):
    def __init__(self, ctx, user, bet, user_role_ids):
        super().__init__(timeout=90.0)
        self.ctx = ctx
        self.user = user
        self.bet = bet
        self.user_role_ids = user_role_ids
        self.owner = ctx.author if hasattr(ctx, 'author') else ctx.user
        self.draws_left = 2
        self.pay_mod = 0.0  # Default until evaluation
        self.selected_img = random.choice(BOT_IMAGES['POKER_RANDOMS'])
        # Select a persistent image for the round from your new list
        self.selected_img = random.choice(BOT_IMAGES['POKER_RANDOMS'])
        
        # Deck Setup
        self.deck = [(rank, suit) for rank in range(2, 15) for suit in ['♠', '♥', '♦', '♣']]
        random.shuffle(self.deck)
        self.hand = [self.deck.pop() for _ in range(5)]
        self.holds = [False] * 5 

    async def initialize_luck(self):
        # Accept all 3 values, use underscores for the ones you don't need
        luck_chance, _, _ = await get_user_boosts(self.user_role_ids)
        
        if random.random() < luck_chance:
            # Rig for Jacks or Better
            self.hand[0] = (11, '♠')
            self.hand[1] = (11, '♥')
            return True
        return False
    

    def get_hand_display(self):
        """Returns a string representation of the hand with 'Tailwind' styling."""
        display = []
        for i, card in enumerate(self.hand):
            name = self.format_card(card)
            # Bold if held, code-block if not
            if self.holds[i]:
                display.append(f"**[{name}]**")
            else:
                display.append(f"` {name} `")
        return " | ".join(display)
    

    def create_embed(self, msg, result_img=None):
        # Tailwind-inspired Slate/Emerald/Rose colors
        color = 0x1e293b # Slate-800
        if result_img:
            if "win" in result_img.lower(): color = 0x10b981 # Emerald-500
            elif "loss" in result_img.lower(): color = 0xef4444 # Rose-500

        embed = discord.Embed(
            title="🃏 Munkiebot Video Poker", 
            description=f"> {msg}", 
            color=color
        )
        
        # Display hand in a code block for consistent spacing
        embed.add_field(
            name="Current Hand", 
            value=f"```\n{self.get_hand_display()}\n```", 
            inline=False
        )
        
        # Game Stats Bar
        perk_text = "✨ Boosted" if self.pay_mod > 0 else "🌑 Standard"
        stats = f"💰 `{self.bet}` | 🎲 `{self.draws_left} Left` | ⚡ `{perk_text}`"
        embed.add_field(name="Session Stats", value=stats, inline=False)

        # Image Logic: Use set_image for the large format
        path = result_img if result_img else self.selected_img
        filename = os.path.basename(path)
        file = None
        
        if os.path.exists(path):
            file = discord.File(path, filename=filename)
            # CRITICAL: set_image makes the image full-width
            embed.set_image(url=f"attachment://{filename}")
            
        return embed, file


    def format_card(self, card):
        rank_map = {11: 'J', 12: 'Q', 13: 'K', 14: 'A'}
        return f"{rank_map.get(card[0], str(card[0]))}{card[1]}"

    def create_embed(self, msg, result_img=None):
        """Generates the embed and the file object for the current state."""
        embed = discord.Embed(title="🃏 Munkiebot's Video Poker", description=msg, color=0x7B3F00)
        
        display = []
        for i, card in enumerate(self.hand):
            name = self.format_card(card)
            display.append(f"**[{name}]**" if self.holds[i] else f"`{name}`")
        
        embed.add_field(name="Your Hand", value=" | ".join(display), inline=False)
        embed.set_footer(text=f"Draws: {self.draws_left} | Bet: 🍌 {self.bet}")

        # Determine which image to show
        path = result_img if result_img else self.selected_img
        filename = os.path.basename(path)
        
        file = None
        if os.path.exists(path):
            file = discord.File(path, filename=filename)
            embed.set_thumbnail(url=f"attachment://{filename}")
            
        return embed, file

    async def toggle_hold(self, itxn, index):
        if itxn.user.id != self.owner.id:
            return await itxn.response.send_message("🐒 'Not your cards!'", ephemeral=True)
        
        self.holds[index] = not self.holds[index]
        # Update button styles dynamically
        for i, child in enumerate(self.children):
            if child.label and child.label.startswith("Hold"):
                # Matches button index to hold index
                child.style = discord.ButtonStyle.green if self.holds[i] else discord.ButtonStyle.grey

        embed, file = self.create_embed("Strategy updated...")
    
    # Use attachments=[file] to refresh the LARGE image
        if file:
            await itxn.response.edit_message(embed=embed, view=self, attachments=[file])
        else:
            await itxn.response.edit_message(embed=embed, view=self)

    # --- BUTTONS ---
    @discord.ui.button(label="Hold 1", row=0)
    async def hold1(self, itxn, btn): await self.toggle_hold(itxn, 0)
    @discord.ui.button(label="Hold 2", row=0)
    async def hold2(self, itxn, btn): await self.toggle_hold(itxn, 1)
    @discord.ui.button(label="Hold 3", row=0)
    async def hold3(self, itxn, btn): await self.toggle_hold(itxn, 2)
    @discord.ui.button(label="Hold 4", row=0)
    async def hold4(self, itxn, btn): await self.toggle_hold(itxn, 3)
    @discord.ui.button(label="Hold 5", row=0)
    async def hold5(self, itxn, btn): await self.toggle_hold(itxn, 4)

    @discord.ui.button(label="DRAW CARDS", style=discord.ButtonStyle.danger, row=1)
    async def draw(self, itxn, button):
        if itxn.user.id != self.owner.id: 
            return await itxn.response.send_message("🐒 'Hands off!'", ephemeral=True)

        for i in range(5):
            if not self.holds[i]:
                self.hand[i] = self.deck.pop()

        self.draws_left -= 1
        self.holds = [False] * 5 

        if self.draws_left > 0:
            for child in self.children:
                if child.label and child.label.startswith("Hold"):
                    child.style = discord.ButtonStyle.grey
            
            embed, file = self.create_embed("Cards swapped! Final draw?")
            if file:
                await itxn.response.edit_message(embed=embed, view=self, attachments=[file])
            else:
                await itxn.response.edit_message(embed=embed, view=self)
        else:
            await self.finish_game(itxn)

    async def finish_game(self, itxn):
        # 1. Base Multiplier
        base_mult, hand_name = self.evaluate_hand(self.hand)
        
        # 2. Get Boosts (Stored in self during __init__)
        # Added an extra , _ to handle the third return value
        _, pay_mod, _ = await get_user_boosts(self.user_role_ids)
        
        # 3. Calculate Total (Only add pay_mod if they won something)
        total_mult = base_mult + pay_mod if base_mult > 0 else 0
        winnings = int(self.bet * total_mult)
        net_profit = winnings - self.bet

        # 4. Final Result UI
        for child in self.children:
            child.disabled = True

        if base_mult > 0:
            msg = f"✅ **{hand_name}**\n"
            msg += f"Payout: `{base_mult}x` + Booster: `{pay_mod}x`\n"
            msg += f"Total Won: **🍌 {winnings}**"
            res_img = BOT_IMAGES['RESULTS']['WIN']
        else:
            msg = f"❌ **BUST**\nBetter luck next time, pal. Lost **🍌 {self.bet}**."
            res_img = BOT_IMAGES['RESULTS']['LOSS']

        # Sync to DB
        await EconomyManager.update_munkiebucks(self.owner.id, net_profit)

        embed, file = self.create_embed(msg, result_img=res_img)
        await itxn.response.edit_message(embed=embed, view=self, attachments=[file] if file else [])


    def evaluate_hand(self, hand):
        ranks = sorted([c[0] for c in hand])
        suits = [c[1] for c in hand]
        is_flush = len(set(suits)) == 1
        
        # Check for Straight
        is_straight = all(ranks[i] == ranks[0] + i for i in range(len(ranks)))
        # Special case: Ace-low straight (A, 2, 3, 4, 5)
        if ranks == [2, 3, 4, 5, 14]:
            is_straight = True

        # Count frequencies
        counts = {r: ranks.count(r) for r in set(ranks)}
        freq = sorted(counts.values(), reverse=True)

        # --- PAYOUT LOGIC ---
        if is_flush and ranks == [10, 11, 12, 13, 14]:
            return 250, "ROYAL FLUSH"
        if is_straight and is_flush:
            return 50, "STRAIGHT FLUSH"
        if freq == [4, 1]:
            return 25, "FOUR OF A KIND"
        if freq == [3, 2]:
            return 9, "FULL HOUSE"
        if is_flush:
            return 6, "FLUSH"
        if is_straight:
            return 4, "STRAIGHT"
        if freq == [3, 1, 1]:
            return 3, "THREE OF A KIND"
        if freq == [2, 2, 1]:
            return 2, "TWO PAIR"
        if freq == [2, 1, 1, 1]:
            # Filter for Jacks (11) or higher
            pair_rank = [r for r, c in counts.items() if c == 2][0]
            if pair_rank >= 11:
                return 1, "JACKS OR BETTER"

        return 0, "High Card"


@bot.command(name="poker")
async def poker(ctx, bet: int, user=None):
    # 1. Standardize 'author' and 'send' method
    is_interaction = hasattr(ctx, 'response')
    author = ctx.user if is_interaction else ctx.author
    
    # 2. Get/Create User if not passed by Modal
    if user is None:
        from asgiref.sync import sync_to_async
        user, _ = await sync_to_async(DiscordUser.objects.get_or_create)(
            discord_id=author.id, 
            defaults={'munkiebucks': 500}
        )

    # 3. Validation logic
    if bet <= 0 or bet > user.munkiebucks:
        msg = "🐒 'Pocket's empty, pal!'"
        if is_interaction:
            return await ctx.response.send_message(msg, ephemeral=True)
        return await ctx.send(msg)

    # 4. Setup View and Embed
    user_role_ids = [role.id for role in author.roles]
    view = PokerView(ctx, user, bet, user_role_ids)
    luck_triggered = await view.initialize_luck()


    random_img_name = random.choice(BOT_IMAGES['CASINO_RANDOMS'])
    img_path = os.path.join(os.path.dirname(__file__), random_img_name)
    msg = "🃏 **Munkie Luck!** Munkiebot slid a pair into your hand!" if luck_triggered else "Select cards to **Hold**, then Swap!"
    embed = discord.Embed(title="🃏 Munkiebot's Video Poker", description=msg, color=0x7B3F00)
    embed.add_field(name="Your Hand", value=view.get_hand_display())

    # 5. The "Send" Logic (Fixed for Interaction vs Context)
    # 1. Safely get the image filename from the view
    img_name = getattr(view, 'selected_img', None)
    file = None
    
    if img_name:
        # 2. Build the absolute path to the image
        img_path = os.path.join(os.path.dirname(__file__), img_name)
        
        # 3. Pre-check if file exists to avoid FileNotFoundError
        if os.path.exists(img_path):
            # Extract just the filename (e.g., poker1.png) for the attachment protocol
            attachment_name = os.path.basename(img_name)
            file = discord.File(img_path, filename=attachment_name)
            
            # 4. Use the filename in the thumbnail URL
            if file:
                # attachment_name should be os.path.basename(view.selected_img)
                embed.set_image(url=f"attachment://{attachment_name}")
        else:
            print(f"Warning: Poker image not found at {img_path}")


    file = discord.File(img_path, filename=view.selected_img)
    # Pre-check if file exists to avoid the FileNotFoundError
    file = None
    if os.path.exists(img_path):
        file = discord.File(img_path, filename=random_img_name)
        # Use the chosen filename in the thumbnail URL
        embed.set_thumbnail(url=f"attachment://{random_img_name}")

    if is_interaction:
        # If it's from a Modal, use send_message
        if not ctx.response.is_done():
            await ctx.response.send_message(embed=embed, view=view, file=file)
    else:
        # If it's a prefix command (!poker), use send
        await ctx.send(embed=embed, view=view, file=file)

    # Prepare the kwargs (arguments) for the send function
    send_kwargs = {"embed": embed, "view": view}
    
    # Only add the file to the arguments if it actually exists
    send_kwargs = {"embed": embed, "view": view}
    if file:
        send_kwargs["file"] = file

    if is_interaction:
        if ctx.response.is_done():
            # Use **send_kwargs to unpack only the valid arguments
            await ctx.followup.send(**send_kwargs)
        else:
            await ctx.response.send_message(**send_kwargs)
    else:
        await ctx.send(**send_kwargs)
# ----------- Slots ------------------------

class SlotView(discord.ui.View):
    def __init__(self, ctx, author, user, bet):
        super().__init__(timeout=60)
        self.author = author
        self.ctx = ctx
        self.user = user
        self.bet = bet
        author = ctx.user if isinstance(ctx, discord.Interaction) else ctx.author

    @discord.ui.button(label="Spin Again 🍌", style=discord.ButtonStyle.primary)
    async def spin_again(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Security check: only the person who started the spin can spin again
        if interaction.user.id != self.author.id:
            return await interaction.response.send_message("🐒 'This isn't your lever, pal!'", ephemeral=True)

        # FIX: Explicitly pass bet as a keyword argument
        await slots(interaction, bet=self.bet)

@bot.command(name="slots", aliases=["spin"])
async def slots(ctx, *, bet: int = 10):
    # --- 1. NORMALIZATION (Context vs Interaction) ---
    interaction = None
    if isinstance(ctx, discord.Interaction):
        interaction = ctx
        author = interaction.user
    else:
        author = ctx.author
    # If for some reason author is still not found, we pull it from ctx
    if not author:
        author = ctx.user if hasattr(ctx, 'user') else ctx.author


    # --- 2. DATABASE (Async-safe) ---
    user, _ = await sync_to_async(DiscordUser.objects.get_or_create)(
        discord_id=author.id,
        defaults={'munkiebucks': 500}
    )

    if bet <= 0 or bet > user.munkiebucks:
        msg = "🐒 'You're trying to spin on credit? Not in this jungle, pal!'"
        if interaction:
            return await interaction.response.send_message(msg, ephemeral=True)
        return await ctx.send(msg)

    # --- 3. PERKS & BOOSTS ---
    user_role_ids = [role.id for role in author.roles]
    # Added the third slot to handle all return values
    luck_boost, pay_boost, _ = await get_user_boosts(user_role_ids)
    
    # Symbols: [🙈, 🙉, 🙊, 💎, 🍌, 🥥, 🍍, 🍃]
    current_weights = [3, 3, 3, 5, 15, 25, 30, 60] 
    perk_badges = []

    if luck_boost > 0:
        weight_shift = int(luck_boost * 100)
        current_weights[3] += weight_shift # Boost Diamonds
        current_weights[7] -= weight_shift # Reduce Leaves
        perk_badges.append("✨ `LUCK BOOST`")

    if PERK_ROLES["SILVERBACK_LUCK"]["id"] in user_role_ids:
        current_weights[7] -= 20
        perk_badges.append("🦍 `SILVERBACK`")

    # --- 4. SPIN LOGIC ---
    symbols_map = {"🙈": 0, "🙉": 0, "🙊": 0, "💎": 50, "🍌": 10, "🥥": 5, "🍍": 2, "🍃": 0}
    symbol_list = list(symbols_map.keys())
    result = random.choices(symbol_list, weights=current_weights, k=3)
    
    payout_multiplier = 1.0 + pay_boost
    if PERK_ROLES["CLOVER_CHARM"]["id"] in user_role_ids:
        payout_multiplier += 0.15
        perk_badges.append("🍀 `CLOVER +15%`")

    # --- 5. EVALUATE ---
    winnings = 0
    if result == ["🙈", "🙉", "🙊"]:
        winnings = int(bet * 100 * payout_multiplier)
        res_text = f"🔥 **MEGA MUNKIE JACKPOT!**\nYou won 🍌 **{winnings}**!"
    elif result[0] == result[1] == result[2]:
        winnings = int(bet * symbols_map[result[0]] * payout_multiplier)
        res_text = f"🎉 **WIN!** You won 🍌 **{winnings}**!"
    elif result[0] == result[1] or result[1] == result[2]:
        winnings = int(bet * 1.5 * payout_multiplier)
        res_text = f"✅ **NICE.** You won 🍌 **{winnings}**!"
    else:
        res_text = "💀 **BUST.** Munkiebot keeps the change."

    # --- 6. DB UPDATE (Save outcome) ---
    if winnings > 0:
        user.munkiebucks += (winnings - bet)
        res_color = discord.Color.green()
    else:
        user.munkiebucks -= bet
        res_color = discord.Color.red()
    await sync_to_async(user.save)()

    # --- 7. UI CONSTRUCTION (ANSI "Tailwind" Style) ---
    perk_display = " ".join(perk_badges) if perk_badges else "`NO ACTIVE PERKS`"
    
    # ANSI Box for the slot result
    slot_box = (
        f"```ansi\n"
        f"[1;33m╔══════════════════════╗[0m\n"
        f"║  {result[0]}  ║  {result[1]}  ║  {result[2]}  ║\n"
        f"╚══════════════════════╝\n"
        f"```"
    )

    embed = discord.Embed(title="🎰 Munkiebot's Banana Slots", color=res_color)
    embed.description = (
        f"{slot_box}\n"
        f"{res_text}\n\n"
        f"**Active Modifiers:**\n{perk_display}"
    )
    
    embed.set_footer(text=f"Balance: 🍌 {user.munkiebucks} | Mult: {payout_multiplier:.2f}x")
    
    # Apply random casino image
    if 'BOT_IMAGES' in globals() and 'CASINO_RANDOM' in BOT_IMAGES:
        embed.set_image(url=random.choice(BOT_IMAGES['CASINO_RANDOM']))

    # --- 8. SENDING ---
    # Pass ctx as the first positional argument
    view = SlotView(ctx, author=author, bet=bet, user=user)
    
    if interaction:
        if not interaction.response.is_done():
            await interaction.response.send_message(embed=embed, view=view)
        else:
            await interaction.followup.send(embed=embed, view=view)
    else:
        await ctx.send(embed=embed, view=view)

# -------------Craps -----------------------


# --- IMAGE PATH HELPER ---
def get_image_path(filename):
    # Adjust this if your images are in a different folder
    return os.path.join(os.path.dirname(__file__), "images", filename)


# --- BUTTON LOGIC FOR CRAPS ---
class CrapsView(discord.ui.View):
    def __init__(self, ctx, user, bet, point, luck_boost, payout_mult, img_path, user_role_ids):
        super().__init__(timeout=60)
        self.ctx = ctx
        self.user = user
        self.bet = bet
        self.point = point
        self.luck_boost = luck_boost
        self.payout_mult = payout_mult
        self.img_path = img_path
        self.user_role_ids = user_role_ids

    @discord.ui.button(label="Roll Dice 🎲", style=discord.ButtonStyle.green)
    async def roll_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Security check: Uses ctx.user or ctx.author correctly
        author_id = self.ctx.author.id if hasattr(self.ctx, "author") else self.ctx.user.id
        if interaction.user.id != author_id:
            return await interaction.response.send_message("🐒 'This isn't your table!'", ephemeral=True)

        d1, d2 = random.randint(1, 6), random.randint(1, 6)
        total = d1 + d2
        perk_saved = False

        # --- APPLY LUCK PERKS ---
        # If they roll a 7 (Loss), check if perks save them
        if total == 7:
            luck_chance = self.luck_boost
            if PERK_ROLES["BOOSTER"]["id"] in self.user_role_ids: luck_chance += 0.15
            if PERK_ROLES["SILVERBACK_LUCK"]["id"] in self.user_role_ids: luck_chance += 0.20

            if random.random() < luck_chance:
                total = self.point  # Munkiebot magic flips the dice to the point!
                perk_saved = True

        # --- SETUP EMBED ---
        embed = discord.Embed(title="🎲 Jungle Craps: The Point", color=0x7B3F00)
        
        # Win Condition
        if total == self.point:
            # Payout Perks
            final_payout_mult = self.payout_mult
            if PERK_ROLES["CLOVER_CHARM"]["id"] in self.user_role_ids: final_payout_mult += 0.15
            if PERK_ROLES["SILVERBACK_LUCK"]["id"] in self.user_role_ids: final_payout_mult += 0.50

            winnings = int(self.bet * 1.2 * final_payout_mult)
            self.user.munkiebucks += winnings
            
            luck_text = "\n✨ **Munkie Magic saved your bet!**" if perk_saved else ""
            embed.title = "💰 WINNER!"
            embed.description = f"You rolled a **{total}**! You hit the point and won 🍌 **{winnings}**!{luck_text}"
            embed.color = 0x00FF00
            
            await sync_to_async(self.user.save)()
            await interaction.response.edit_message(embed=embed, view=None)
            self.stop()

        # Loss Condition
        elif total == 7:
            self.user.munkiebucks -= self.bet
            embed.title = "💀 SEVENED OUT"
            embed.description = f"You rolled a **7**. Munkiebot swipes your 🍌 **{self.bet}**."
            embed.color = 0xFF0000
            
            await sync_to_async(self.user.save)()
            await interaction.response.edit_message(embed=embed, view=None)
            self.stop()

        # Keep Rolling
        else:
            embed.description = f"You rolled a **{total}**. Not the point yet... Roll again!"
            await interaction.response.edit_message(embed=embed)

@bot.command(name="craps")
async def craps(ctx, bet: int = 10):
    # --- STEP 1: Handle Interaction vs Context ---
    interaction = None
    if isinstance(ctx, discord.Interaction):
        interaction = ctx
        author = interaction.user
    else:
        author = ctx.author

    # --- STEP 2: Fetch User and Boosts ---
    user, _ = await sync_to_async(DiscordUser.objects.get_or_create)(
        discord_id=author.id, defaults={'munkiebucks': 500}
    )

    role_ids = [role.id for role in author.roles]
    # Added the third slot to handle the return from get_user_boosts
    luck_boost, pay_boost, _ = await get_user_boosts(role_ids)
    payout_mult = 1.0 + pay_boost

    # --- STEP 3: Initial Roll ---
    d1, d2 = random.randint(1, 6), random.randint(1, 6)
    total = d1 + d2
    img_path = os.path.join(os.path.dirname(__file__), "images", "dicemunkie.png")
    
    embed = discord.Embed(title="🎲 Munkiebot Casino: JUNGLE CRAPS", color=0x7B3F00)
    
    # Image Attachment Logic
    file = discord.File(img_path, filename="dicemunkie.png") if os.path.exists(img_path) else None
    if file: embed.set_image(url="attachment://dicemunkie.png")

    # Natural Win/Loss logic...
    if total in [7, 11]:
        winnings = int(bet * 1.5 * payout_mult)
        user.munkiebucks += winnings
        await sync_to_async(user.save)()
        embed.description = f"**Come-out Roll:** {total}\n✨ **NATURAL!** You won 🍌 **{winnings}**!"
        embed.color = 0x00FF00
        return await (interaction.followup.send(file=file, embed=embed) if interaction else ctx.send(file=file, embed=embed))

    if total in [2, 3, 12]:
        user.munkiebucks -= bet
        await sync_to_async(user.save)()
        embed.description = f"**Come-out Roll:** {total}\n💀 **CRAPS!** You lost your bet."
        embed.color = 0xFF0000
        return await (interaction.followup.send(file=file, embed=embed) if interaction else ctx.send(file=file, embed=embed))

    # --- STEP 4: Start the Point View ---
    embed.description = f"**Come-out Roll:** {total}\n📍 The Point is **{total}**. Roll again to hit it!"
    view = CrapsView(ctx, user, bet, total, luck_boost, payout_mult, img_path, role_ids)
    
    if interaction:
        await interaction.followup.send(file=file, embed=embed, view=view)
    else:
        await ctx.send(file=file, embed=embed, view=view)

# ------------- Liar --------------------------



class LiarView(discord.ui.View):
    def __init__(self, ctx, bet, p_hand, b_hand, face, count, payout_mult, img_path):
        super().__init__(timeout=60)
        self.ctx = ctx
        self.owner = ctx.user if isinstance(ctx, discord.Interaction) else ctx.author
        self.bet = bet
        self.p_hand = p_hand
        self.b_hand = b_hand
        self.face = face
        self.count = count
        self.payout_mult = payout_mult
        self.img_path = img_path

    # --- FIXED update_embed: Now correctly indented as a class method ---
    async def update_embed(self, interaction, title, desc, color, end_game=False):
        # Prevent "Unknown Interaction" by deferring if we haven't responded yet
        if not interaction.response.is_done():
            await interaction.response.defer()

        embed = discord.Embed(title=title, description=desc, color=color)
        embed.set_footer(text="Munkiebot Liar's Dice • Speakeasy Floor")
        
        if os.path.exists(self.img_path):
            file = discord.File(self.img_path, filename="dicemunkie.png")
            embed.set_image(url="attachment://dicemunkie.png")
            
            # Use edit_original_response since we deferred
            await interaction.edit_original_response(
                embed=embed, 
                view=None if end_game else self, 
                attachments=[file]
            )
        else:
            await interaction.edit_original_response(
                embed=embed, 
                view=None if end_game else self
            )

    @discord.ui.button(label="Liar! 🤥", style=discord.ButtonStyle.danger)
    async def call_liar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.owner:
            return await interaction.response.send_message("Not your game!", ephemeral=True)

        actual_count = (self.p_hand + self.b_hand).count(self.face)
        if actual_count < self.count:
            winnings = int(self.bet * 2.0 * self.payout_mult)
            title, color = "✅ CAUGHT HIM!", 0x00FF00
            desc = f"Munkiebot only had **{actual_count}** {self.face}s. You won **{winnings}**!"
        else:
            title, color = "💀 BUSTED!", 0xFF0000
            desc = f"There were actually **{actual_count}** {self.face}s. Munkiebot was right! You lost **{self.bet}**."

        await self.update_embed(interaction, title, desc, color, end_game=True)
        self.stop()

    @discord.ui.button(label="Raise ⬆️", style=discord.ButtonStyle.primary)
    async def raise_bid(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.owner:
            return await interaction.response.send_message("Not your game!", ephemeral=True)

        self.count += 1
        actual_count = (self.p_hand + self.b_hand).count(self.face)
        
        # Munkiebot Intelligence Logic
        if self.count >= 4 or (self.count > 2 and random.random() > 0.6):
            if actual_count >= self.count:
                winnings = int(self.bet * 2.5 * self.payout_mult)
                title, color = "🔥 LEGENDARY BLUFF!", 0x00FF00
                desc = f"Munkie called you a liar, but there were **{actual_count}** {self.face}s! You win **{winnings}**!"
            else:
                title, color = "🚫 CAUGHT BY MUNKIE", 0xFF0000
                desc = f"Munkie caught your bluff! There were only **{actual_count}** {self.face}s. You lose **{self.bet}**."
            
            await self.update_embed(interaction, title, desc, color, end_game=True)
            self.stop()
        else:
            self.count += 1
            title = "🎭 The Bid Continues"
            desc = f"You raised to {self.count-1}. Munkie raises back to **{self.count} {self.face}s**!"
            await self.update_embed(interaction, title, desc, 0x7B3F00)

#--- STARTING COMMAND ---
@bot.command()
async def liar(ctx, bet: int):
    # 1. Normalize the author/user
    author = ctx.user if isinstance(ctx, discord.Interaction) else ctx.author
    
    # 2. Safely get roles
    role_ids = [role.id for role in author.roles]
    
    # 3. Unpack boosts correctly (The 3-value fix)
    luck_boost, pay_boost, total_mult = await get_user_boosts(role_ids)
    
    # --- FIXED: Logic uses the variables we just unpacked ---
    # We define payout_mult using the boosts we just fetched
    payout_mult = 1.0 + pay_boost
    luck_mult = 1.0 + luck_boost 

    img_path = os.path.join(os.path.dirname(__file__), "images", "dicemunkie.png")
    player_hand = sorted([random.randint(1, 6) for _ in range(5)])
    bot_hand = [random.randint(1, 6) for _ in range(5)]
    
    peek_msg = ""
    # Using the standardized variable name here
    if luck_mult >= 1.10:
        peek = random.choice(bot_hand)
        peek_msg = f"\n🤫 **Shadow Hint:** Munkie's hand has at least one **{peek}**."

    try:
        # Using author.send instead of ctx.author.send (author is safer)
        await author.send(f"🎲 **Your Dice:** `{player_hand}` {peek_msg}\n*Keep it secret!*")
    except discord.Forbidden:
        return await ctx.send("❌ Error: I can't DM you! Open your DMs to play.")

    start_face = random.randint(1, 6)
    start_count = 2

    embed = discord.Embed(
        title="🙊 Munkie's Liar Dice",
        description=f"Munkiebot starts the bid at **{start_count} {start_face}s**.\n\nWhat's your move?",
        color=0x7B3F00
    )
    
    # Passing the synchronized variables to the View
    view = LiarView(ctx, bet, player_hand, bot_hand, start_face, start_count, payout_mult, img_path)

    # --- SMART SENDING FOR LIAR'S DICE ---
    # Prepare the file only if it exists
    file = discord.File(img_path, filename="dicemunkie.png") if os.path.exists(img_path) else None
    if file:
        embed.set_image(url="attachment://dicemunkie.png")

    # Determine how to send based on whether ctx is Interaction or Context
    if isinstance(ctx, discord.Interaction):
        # Use followup if the modal already acknowledged the interaction
        if ctx.response.is_done():
            await ctx.followup.send(embed=embed, view=view, file=file)
        else:
            await ctx.response.send_message(embed=embed, view=view, file=file)
    else:
        # Standard prefix command !liar
        await ctx.send(embed=embed, view=view, file=file)


@liar.error
@craps.error
@slots.error
@poker.error
@highlow.error
@blackjack.error
async def betting_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send("🐒 *Munkiebot points to the 'House Rules' sign.* \n'You gotta give me a number, pal! Try `!poker 100`, `!bj 100` or `!hl 50`.'")
    elif isinstance(error, commands.BadArgument):
        await ctx.send("🐒 'That's not a number. Lay off the fermented bananas!'")






bot.run(DISCORD_TOKEN)