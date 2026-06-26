"""Accounts Context Processor"""
from .models import Wishlist


def wishlist_processor(request):
    wishlist_count = 0
    if request.user.is_authenticated:
        try:
            wishlist = Wishlist.objects.get(user=request.user)
            wishlist_count = wishlist.items.count()
        except Wishlist.DoesNotExist:
            pass
    return {'wishlist_count': wishlist_count}
