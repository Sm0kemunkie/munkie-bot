from django.contrib import admin
from django.utils.html import format_html
from .models import *
from django.shortcuts import redirect

admin.site.site_header = "🍸The Speakeasy Admin"
admin.site.index_title = "Munkiebot Management"


@admin.register(JungleDashboard)
class JungleDashboardAdmin(admin.ModelAdmin):
    def changelist_view(self, request, extra_context=None):
        return redirect('/admin/dashboard/')
# --- 1. Global Settings ---
@admin.register(GlobalSettings)
class GlobalSettingsAdmin(admin.ModelAdmin):
    list_display = ('server_heat_display', 'community_pot')
    list_editable = ('community_pot',)

    def server_heat_display(self, obj):
        color = "red" if obj.server_heat > 1.5 else "green"
        return format_html('<b style="color: {};">{}x Heat</b>', color, obj.server_heat)
    
    def has_add_permission(self, request):
        return not GlobalSettings.objects.exists()

# --- 2. Enhanced User Admin ---
@admin.register(DiscordUser)
class UserAdmin(admin.ModelAdmin):
    list_display = ('display_name', 'munkiebucks', 'status_tag', 'weekly_heists', 'last_work')
    search_fields = ('display_name',)
    list_filter = ('is_jailed',)
    list_editable = ('munkiebucks', 'weekly_heists')
    
    def status_tag(self, obj):
        if obj.is_jailed:
            return format_html('<span style="color: white; background: red; padding: 3px 10px; border-radius: 5px;">JAILED</span>')
        return format_html('<span style="color: green;">FREE</span>')
    status_tag.short_description = "Legal Status"

# --- 3. Job & Shift Monitoring ---
@admin.register(JobShift)
class JobShiftAdmin(admin.ModelAdmin):
    list_display = ('user', 'job_title', 'is_active', 'start_time', 'idle_timer')
    list_filter = ('job_title', 'is_active')

    def idle_timer(self, obj):
        from django.utils import timezone
        diff = timezone.now() - obj.last_message_time
        minutes = int(diff.total_seconds() / 60)
        color = "orange" if minutes > 10 else "black"
        return format_html('<span style="color: {};">Last active {}m ago</span>', color, minutes)

# --- 4. Perks, Jail, and Transactions ---
@admin.register(Perk)
class PerkAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'boost_amount')

@admin.register(JailLog)
class JailLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'victim_id', 'crime_date', 'was_bailed')

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'user', 'amount', 'category')