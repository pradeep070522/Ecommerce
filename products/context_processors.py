"""Products Context Processors"""
from .models import Category


def categories_processor(request):
    categories = Category.objects.filter(is_active=True, parent__isnull=True).prefetch_related('children')
    return {'nav_categories': categories}
