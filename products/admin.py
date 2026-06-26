"""
Products Admin Configuration
"""
from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Category, Brand, Product, ProductAttribute, ProductAttributeValue,
    ProductVariant, ProductImage, Review, Coupon
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'parent', 'is_active', 'product_count', 'order']
    list_filter = ['is_active', 'parent']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['is_active', 'order']
    ordering = ['order', 'name']


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_active']
    list_filter = ['is_active']
    search_fields = ['name']
    prepopulated_fields = {'slug': ('name',)}


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 3
    fields = ['image', 'alt_text', 'is_primary', 'order']


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1
    fields = ['sku', 'price', 'stock', 'is_active']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'category', 'price', 'compare_price', 'stock',
        'status', 'is_active', 'is_featured', 'sales_count', 'thumbnail'
    ]
    list_filter = ['status', 'is_active', 'is_featured', 'is_bestseller', 'is_new_arrival', 'category']
    search_fields = ['name', 'sku', 'description', 'tags']
    prepopulated_fields = {'slug': ('name',)}
    list_editable = ['status', 'is_active', 'is_featured', 'price']
    readonly_fields = ['sku', 'views_count', 'sales_count', 'created_at', 'updated_at']
    inlines = [ProductImageInline, ProductVariantInline]
    save_on_top = True

    fieldsets = (
        ('Basic Info', {
            'fields': ('name', 'slug', 'sku', 'category', 'brand', 'short_description', 'description')
        }),
        ('Pricing', {
            'fields': ('price', 'compare_price', 'cost_price', 'tax_rate')
        }),
        ('Inventory', {
            'fields': ('stock', 'low_stock_threshold', 'weight', 'has_variants')
        }),
        ('Status & Flags', {
            'fields': ('status', 'is_active', 'is_featured', 'is_bestseller', 'is_new_arrival')
        }),
        ('SEO', {
            'fields': ('meta_title', 'meta_description', 'tags'),
            'classes': ('collapse',)
        }),
        ('Stats', {
            'fields': ('views_count', 'sales_count', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def thumbnail(self, obj):
        img = obj.main_image
        if img:
            return format_html('<img src="{}" width="50" height="50" style="object-fit:cover;border-radius:4px;" />', img.image.url)
        return '—'
    thumbnail.short_description = 'Image'

    actions = ['make_active', 'make_inactive', 'mark_featured', 'unmark_featured']

    def make_active(self, request, queryset):
        queryset.update(status='active', is_active=True)
    make_active.short_description = 'Activate selected products'

    def make_inactive(self, request, queryset):
        queryset.update(is_active=False)
    make_inactive.short_description = 'Deactivate selected products'

    def mark_featured(self, request, queryset):
        queryset.update(is_featured=True)
    mark_featured.short_description = 'Mark as Featured'

    def unmark_featured(self, request, queryset):
        queryset.update(is_featured=False)
    unmark_featured.short_description = 'Unmark Featured'


@admin.register(ProductAttribute)
class ProductAttributeAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}


@admin.register(ProductAttributeValue)
class ProductAttributeValueAdmin(admin.ModelAdmin):
    list_display = ['attribute', 'value', 'color_code']
    list_filter = ['attribute']


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['product', 'user', 'rating', 'title', 'is_approved', 'is_verified_purchase', 'created_at']
    list_filter = ['rating', 'is_approved', 'is_verified_purchase']
    search_fields = ['product__name', 'user__email', 'title', 'body']
    list_editable = ['is_approved']
    readonly_fields = ['created_at', 'updated_at']

    actions = ['approve_reviews', 'reject_reviews']

    def approve_reviews(self, request, queryset):
        queryset.update(is_approved=True)
    approve_reviews.short_description = 'Approve selected reviews'

    def reject_reviews(self, request, queryset):
        queryset.update(is_approved=False)
    reject_reviews.short_description = 'Reject selected reviews'


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ['code', 'discount_type', 'discount_value', 'usage_count', 'usage_limit',
                    'valid_from', 'valid_until', 'is_active', 'is_valid']
    list_filter = ['discount_type', 'is_active']
    search_fields = ['code']
    list_editable = ['is_active']
    readonly_fields = ['usage_count']
