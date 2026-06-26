"""Dashboard Admin - full control over everything"""
from django.contrib import admin
from django.utils.html import format_html
from .models import SiteSettings, OfferBanner, AdminCredential


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    fieldsets = (
        ('Basic Info', {
            'fields': ('site_name', 'site_tagline', 'site_logo', 'favicon',
                       'support_email', 'support_phone', 'support_whatsapp',
                       'address', 'gstin')
        }),
        ('Social Media', {
            'fields': ('instagram_url', 'facebook_url', 'twitter_url', 'youtube_url')
        }),
        ('SEO', {
            'fields': ('meta_title', 'meta_description', 'meta_keywords', 'google_analytics'),
            'classes': ('collapse',)
        }),
        ('Content', {
            'fields': ('footer_text', 'about_text'),
        }),
        ('Maintenance', {
            'fields': ('maintenance_mode', 'maintenance_msg'),
        }),
    )

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(OfferBanner)
class OfferBannerAdmin(admin.ModelAdmin):
    list_display = ['title', 'banner_type', 'badge_text', 'is_active', 'is_live_display', 'order', 'created_at']
    list_filter  = ['banner_type', 'is_active']
    list_editable = ['is_active', 'order']
    search_fields = ['title', 'subtitle']

    fieldsets = (
        ('Content', {
            'fields': ('title', 'subtitle', 'badge_text', 'banner_type', 'image')
        }),
        ('Style', {
            'fields': ('background_color', 'text_color', 'button_text', 'button_url', 'button_color')
        }),
        ('Schedule', {
            'fields': ('is_active', 'start_date', 'end_date', 'order')
        }),
    )

    def is_live_display(self, obj):
        color = '#388e3c' if obj.is_live else '#ef5350'
        label = 'Live' if obj.is_live else 'Off'
        return format_html(
            '<span style="color:{};font-weight:600;">{}</span>', color, label
        )
    is_live_display.short_description = 'Status'


@admin.register(AdminCredential)
class AdminCredentialAdmin(admin.ModelAdmin):
    list_display = ['username', 'display_name', 'role', 'is_active', 'created_at']
    list_filter  = ['role', 'is_active']
    list_editable = ['is_active']
