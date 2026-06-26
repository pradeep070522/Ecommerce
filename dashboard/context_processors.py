"""Dashboard context processors - inject site settings and banners globally"""
from .models import SiteSettings, OfferBanner


def site_settings(request):
    try:
        settings_obj = SiteSettings.get_settings()
    except Exception:
        settings_obj = None
    return {'site_settings': settings_obj}


def offer_banners(request):
    try:
        top_banners  = OfferBanner.objects.filter(banner_type='top_strip',  is_active=True)
        hero_banners = OfferBanner.objects.filter(banner_type='hero',       is_active=True)
        popup_banner = OfferBanner.objects.filter(banner_type='popup',      is_active=True).first()
    except Exception:
        top_banners = hero_banners = []
        popup_banner = None

    # Filter live banners
    live_top  = [b for b in top_banners  if b.is_live]
    live_hero = [b for b in hero_banners if b.is_live]
    live_popup = popup_banner if popup_banner and popup_banner.is_live else None

    return {
        'top_banners':  live_top,
        'hero_banners': live_hero,
        'popup_banner': live_popup,
    }
