from django.db import models
from django.core.exceptions import ValidationError

class DiscordUser(models.Model):
    discord_id = models.BigIntegerField(unique=True)
    username = models.CharField(max_length=100, null=True, blank=True)
    display_name = models.CharField(max_length=100, null=True, blank=True)
    munkiebucks = models.IntegerField(default=500) # The currency
    bananas_eaten = models.IntegerField(default=0) # A fun stat for the Admin
    is_jailed = models.BooleanField(default=False)  # New Field
    jail_release_time = models.DateTimeField(null=True, blank=True) # Optional: for timed release
    last_daily = models.DateTimeField(null=True, blank=True)
    last_work = models.DateTimeField(null=True, blank=True)
    weekly_heists = models.IntegerField(default=0)
    daily_streak = models.IntegerField(default=0)
    total_bumps = models.IntegerField(default=0)
    weekly_bumps = models.IntegerField(default=0)
    

    def __str__(self):
        # This makes the user look good in dropdowns and logs
        name = self.display_name if self.display_name else str(self.discord_id)
        status = " [🔒 JAILED]" if self.is_jailed else ""
        return f"{name}{status} - 🍌 {self.munkiebucks}"

class Perk(models.Model):
    class Category(models.TextChoices):
        LUCK = 'LUCK', '🍀 Lucky Charms'
        PAYOUT = 'PAY', '💰 Payout Boosters'
        VIP = 'VIP', '🍌 Jungle Royalty'
        DEFENSE = 'CLB', '🥥 Coconut Lockbox'

    name = models.CharField(max_length=100)
    category = models.CharField(max_length=10, choices=Category.choices)
    price = models.IntegerField()
    role_id = models.BigIntegerField()
    description = models.TextField()
    boost_amount = models.FloatField(default=0.0) # Check the underscore!

    def __str__(self):
        return f"{self.name} ({self.price} Bucks)"
    
    def clean(self):
        # Prevent game-breaking perks
        if self.category == 'LUCK' and self.boost_amount > 0.20:
            raise ValidationError("Luck boosts higher than 20% will break the House Edge!")
    
class JailLog(models.Model):
    user = models.ForeignKey(DiscordUser, on_delete=models.CASCADE)
    display_name = models.CharField(max_length=100, null=True, blank=True)
    crime_date = models.DateTimeField(auto_now_add=True)
    victim_id = models.BigIntegerField()
    was_bailed = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.display_name } jailed on {self.crime_date.date()}"

class JobShift(models.Model):
    user = models.OneToOneField(DiscordUser, on_delete=models.CASCADE)
    display_name = models.CharField(max_length=100, null=True, blank=True)
    job_title = models.CharField(max_length=50) # Bartender, Lookout, Bouncer
    start_time = models.DateTimeField(auto_now_add=True)
    last_message_time = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.display_name} - {self.job_title}"

class GlobalSettings(models.Model):
    server_heat = models.FloatField(default=1.0) # 1.0 is normal, 2.0 is double risk
    community_pot = models.IntegerField(default=50000)

    class Meta:
        verbose_name_plural = "Global Settings"  


class Transaction(models.Model):
    class Type(models.TextChoices):
        PURCHASE = 'PURCHASE', 'Shop Purchase'
        WORK = 'WORK', 'Labor Payment'
        DAILY = 'DAILY', 'Daily Allowance'
        GAMBLE = 'GAMBLE', 'Casino Result'
        ROBBERY = 'ROBBERY', 'Heist Outcome'
        ADMIN = 'ADMIN', 'Management Adjustment'

    user = models.ForeignKey(DiscordUser, on_delete=models.CASCADE, related_name='transactions')
    display_name = models.CharField(max_length=100, null=True, blank=True)
    amount = models.IntegerField()  # Positive for gains, negative for costs
    category = models.CharField(max_length=20, choices=Type.choices)
    description = models.CharField(max_length=255)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.display_name} | {self.category} | {self.amount}"


class ChatHistory(models.Model):
    discord_id = models.CharField(max_length=100)
    display_name = models.CharField(max_length=100, null=True, blank=True)
    role = models.CharField(max_length=50, choices=[('user', 'User'), ('assistant','Assistant')])
    content = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['timestamp']        

class JungleDashboard(GlobalSettings):
    class Meta:
        proxy = True
        verbose_name = "📊 SPEAKEASY DASHBOARD"
        verbose_name_plural = "📊 SPEAKEASY DASHBOARD"