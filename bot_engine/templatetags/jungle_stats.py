from django import template
from django.db.models import Sum
from bot_engine.models import *

register = template.Library()

@register.filter(name='format_bucks')
def format_bucks(value):
    try:
        # Formats 50000 as 50,000
        return f"🍌 {int(value):,}"
    except (ValueError, TypeError):
        return value
    
@register.filter(name='short_number')
def short_number(value):
    try:
        value = float(value)
        if value >= 1_000_000_000:
            return f"{value / 1_000_000_000:.1f}B"
        if value >= 1_000_000:
            return f"{value / 1_000_000:.1f}M"
        if value >= 1_000:
            return f"{value / 1_000:.1f}K"
        return f"{int(value)}"
    except (ValueError, TypeError):
        return value

# We are naming the function 'get_jungle_summary' to match your HTML error
@register.simple_tag
def get_jungle_stats():
    settings = GlobalSettings.objects.first()
    pot = settings.community_pot if settings else 0
    total_bucks = DiscordUser.objects.aggregate(Sum('munkiebucks'))['munkiebucks__sum'] or 0
    pot_percentage = min(max(int((pot / 50000) * 100), 0), 100)
    
    if pot_percentage >= 90:
        pot_status = "🚨 THE POT IS OVERFLOWING! HEIST NOW!"
    elif pot_percentage >= 50:
        pot_status = "💰 Pot is getting juicy..."
    else:
        pot_status = "🌱 Pot is growing."






    settings = GlobalSettings.objects.first()
    stats = {
        'community_pot': pot,
        'pot_percentage': pot_percentage,
        'pot_status': pot_status,
        'server_heat': settings.server_heat if settings else 1.0,
        'total_bucks': total_bucks,
        'pot_percentage': pot_percentage,
        'community_pot': GlobalSettings.objects.first().community_pot if GlobalSettings.objects.exists() else 0,
        'jailed_count': DiscordUser.objects.filter(is_jailed=True).count(),
        'server_heat': settings.server_heat if settings else 1.0,
        'wealthiest_munkies': DiscordUser.objects.order_by('-munkiebucks')[:8],
        'top_heists': DiscordUser.objects.order_by('-weekly_heists')[:8],
        'total_transactions': Transaction.objects.count(),
        'total_jail_records': JailLog.objects.count(),
        'top_jailed': DiscordUser.objects.filter(is_jailed=True).order_by('-id')[:3],
        
        # Change '-id' to '-timestamp' (or whatever your Transaction model uses)
        'last_transactions': Transaction.objects.all().order_by('-id')[:3],
    }
    return stats