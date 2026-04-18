from django.shortcuts import render

# Create your views here.
from django.views.generic import TemplateView
from django.db.models import Sum, Max
from .models import DiscordUser, GlobalSettings, Transaction

class JungleDashboardView(TemplateView):
    template_name = "admin/jungle_dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Total Stats
        context['total_bucks'] = DiscordUser.objects.aggregate(Sum('munkiebucks'))['munkiebucks__sum'] or 0
        context['community_pot'] = GlobalSettings.objects.first().community_pot if GlobalSettings.objects.exists() else 0
        context['jailed_count'] = DiscordUser.objects.filter(is_jailed=True).count()
        
        # Leaderboards
        context['top_heists'] = DiscordUser.objects.order_by('-weekly_heists')[:5]
        context['wealthiest_munkies'] = DiscordUser.objects.order_by('-munkiebucks')[:5]
        
        # Recent Activity
        context['recent_crimes'] = Transaction.objects.filter(category='ROBBERY').order_by('-timestamp')[:10]
        
        return context