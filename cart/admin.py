from django.contrib import admin
from .models import Cart, CartItem

class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    readonly_fields = ['total_price']

@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['__str__', 'items_count', 'subtotal', 'created_at']
    inlines = [CartItemInline]
    readonly_fields = ['created_at', 'updated_at']
