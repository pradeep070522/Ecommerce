"""
Orders Admin Configuration
"""
from django.contrib import admin
from django.utils.html import format_html
from .models import Order, OrderItem, OrderTracking, Return


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['product_name', 'product_sku', 'variant_name', 'quantity', 'unit_price', 'total_price']
    can_delete = False

    def total_price(self, obj):
        return f'₹{obj.total_price:.2f}'


class OrderTrackingInline(admin.TabularInline):
    model = OrderTracking
    extra = 1
    readonly_fields = ['created_at']
    fields = ['status', 'description', 'location', 'created_by', 'created_at']


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = [
        'order_number', 'user_name', 'total_amount', 'status_badge',
        'payment_status', 'payment_method', 'created_at'
    ]
    list_filter = ['status', 'payment_status', 'payment_method', 'created_at']
    search_fields = ['order_number', 'shipping_name', 'shipping_email', 'user__email']
    readonly_fields = [
        'order_number', 'created_at', 'updated_at',
        'razorpay_order_id', 'razorpay_payment_id'
    ]
    inlines = [OrderItemInline, OrderTrackingInline]
    list_per_page = 25
    date_hierarchy = 'created_at'
    save_on_top = True

    fieldsets = (
        ('Order Info', {
            'fields': ('order_number', 'user', 'status', 'notes', 'admin_notes')
        }),
        ('Shipping', {
            'fields': ('shipping_name', 'shipping_phone', 'shipping_email',
                      'shipping_address', 'shipping_city', 'shipping_state',
                      'shipping_postal_code', 'shipping_country')
        }),
        ('Payment', {
            'fields': ('payment_method', 'payment_status', 'subtotal', 'discount_amount',
                      'shipping_amount', 'tax_amount', 'total_amount', 'coupon_code')
        }),
        ('Razorpay', {
            'fields': ('razorpay_order_id', 'razorpay_payment_id'),
            'classes': ('collapse',)
        }),
        ('Tracking', {
            'fields': ('tracking_number', 'courier_name', 'delivered_at'),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def user_name(self, obj):
        if obj.user:
            return obj.user.get_full_name()
        return obj.shipping_name
    user_name.short_description = 'Customer'

    def status_badge(self, obj):
        colors = {
            'pending': '#f59e0b', 'confirmed': '#3b82f6', 'processing': '#6366f1',
            'shipped': '#0ea5e9', 'delivered': '#10b981', 'cancelled': '#ef4444',
        }
        color = colors.get(obj.status, '#6b7280')
        return format_html(
            '<span style="background:{};color:white;padding:3px 8px;border-radius:12px;font-size:11px;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Status'

    actions = ['mark_confirmed', 'mark_processing', 'mark_shipped', 'mark_delivered']

    def mark_confirmed(self, request, queryset):
        queryset.update(status='confirmed')
    mark_confirmed.short_description = 'Mark as Confirmed'

    def mark_processing(self, request, queryset):
        queryset.update(status='processing')
    mark_processing.short_description = 'Mark as Processing'

    def mark_shipped(self, request, queryset):
        queryset.update(status='shipped')
    mark_shipped.short_description = 'Mark as Shipped'

    def mark_delivered(self, request, queryset):
        from django.utils import timezone
        queryset.update(status='delivered', payment_status='paid', delivered_at=timezone.now())
    mark_delivered.short_description = 'Mark as Delivered'


@admin.register(Return)
class ReturnAdmin(admin.ModelAdmin):
    list_display = ['order', 'reason', 'status', 'refund_amount', 'created_at']
    list_filter = ['status', 'reason']
    list_editable = ['status']
