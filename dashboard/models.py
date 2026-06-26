"""
Dashboard Models - SiteSettings, OfferBanner, AdminCredential
"""
from django.db import models
from django.utils import timezone


class SiteSettings(models.Model):
    """All site-wide settings managed from dashboard"""
    # Basic
    site_name        = models.CharField(max_length=100, default='Shop With Me')
    site_tagline     = models.CharField(max_length=200, default='Your Trusted Shopping Partner')
    site_logo        = models.ImageField(upload_to='site/', null=True, blank=True)
    favicon          = models.ImageField(upload_to='site/', null=True, blank=True)
    support_email    = models.EmailField(default='support@shopwithme.com')
    support_phone    = models.CharField(max_length=20, default='+91 98765 43210')
    support_whatsapp = models.CharField(max_length=20, blank=True)
    address          = models.TextField(blank=True)
    gstin            = models.CharField(max_length=20, blank=True)

    # Social Media
    instagram_url    = models.URLField(blank=True)
    facebook_url     = models.URLField(blank=True)
    twitter_url      = models.URLField(blank=True)
    youtube_url      = models.URLField(blank=True)

    # SEO
    meta_title       = models.CharField(max_length=200, blank=True)
    meta_description = models.TextField(max_length=500, blank=True)
    meta_keywords    = models.CharField(max_length=300, blank=True)
    google_analytics = models.CharField(max_length=50, blank=True)

    # Footer text
    footer_text      = models.TextField(blank=True, default='© 2025 Shop With Me. All rights reserved.')
    about_text       = models.TextField(blank=True)

    # Maintenance
    maintenance_mode = models.BooleanField(default=False)
    maintenance_msg  = models.TextField(blank=True, default='We are under maintenance. Back soon!')

    created_at       = models.DateTimeField(auto_now_add=True)
    updated_at       = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name        = 'Site Settings'
        verbose_name_plural = 'Site Settings'

    def __str__(self):
        return self.site_name

    @classmethod
    def get_settings(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class OfferBanner(models.Model):
    """Animated offer banners shown on homepage"""
    BANNER_TYPES = [
        ('top_strip',  'Top Notification Strip'),
        ('hero',       'Hero Section Banner'),
        ('popup',      'Popup Banner'),
        ('sidebar',    'Sidebar Banner'),
    ]

    title            = models.CharField(max_length=200)
    subtitle         = models.CharField(max_length=300, blank=True)
    badge_text       = models.CharField(max_length=50, blank=True, help_text='e.g. "LIMITED OFFER"')
    background_color = models.CharField(max_length=7, default='#2874f0', help_text='Hex color')
    text_color       = models.CharField(max_length=7, default='#ffffff')
    button_text      = models.CharField(max_length=50, blank=True, default='Shop Now')
    button_url       = models.CharField(max_length=200, blank=True, default='/products/')
    button_color     = models.CharField(max_length=7, default='#fb641b')
    image            = models.ImageField(upload_to='banners/', null=True, blank=True)
    banner_type      = models.CharField(max_length=20, choices=BANNER_TYPES, default='top_strip')
    is_active        = models.BooleanField(default=True)
    start_date       = models.DateTimeField(null=True, blank=True)
    end_date         = models.DateTimeField(null=True, blank=True)
    order            = models.PositiveIntegerField(default=0)
    created_at       = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', '-created_at']

    def __str__(self):
        return f'{self.title} ({self.get_banner_type_display()})'

    @property
    def is_live(self):
        if not self.is_active:
            return False
        now = timezone.now()
        if self.start_date and now < self.start_date:
            return False
        if self.end_date and now > self.end_date:
            return False
        return True


class AdminCredential(models.Model):
    """Custom dashboard login credentials (separate from Django superuser)"""
    username         = models.CharField(max_length=50, unique=True)
    display_name     = models.CharField(max_length=100)
    role             = models.CharField(max_length=20, choices=[
        ('super_admin', 'Super Admin'),
        ('manager',     'Manager'),
        ('analyst',     'Analyst'),
    ], default='manager')
    is_active        = models.BooleanField(default=True)
    created_at       = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.display_name} ({self.role})'
