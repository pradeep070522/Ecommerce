"""
Cart Models
"""
from django.db import models
import uuid


class Cart(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField('accounts.User', on_delete=models.CASCADE, null=True, blank=True, related_name='cart')
    session_key = models.CharField(max_length=40, null=True, blank=True)
    coupon = models.ForeignKey('products.Coupon', on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        if self.user:
            return f"Cart of {self.user.get_full_name()}"
        return f"Anonymous Cart ({self.session_key})"

    @property
    def items_count(self):
        return self.items.aggregate(total=models.Sum('quantity'))['total'] or 0

    @property
    def subtotal(self):
        total = sum(item.total_price for item in self.items.all())
        return total

    @property
    def discount_amount(self):
        if not self.coupon or not self.coupon.is_valid:
            return 0
        coupon = self.coupon
        subtotal = self.subtotal
        if subtotal < coupon.minimum_order_amount:
            return 0
        if coupon.discount_type == 'percentage':
            discount = subtotal * (coupon.discount_value / 100)
            if coupon.maximum_discount_amount:
                discount = min(discount, coupon.maximum_discount_amount)
            return discount
        elif coupon.discount_type == 'fixed':
            return min(coupon.discount_value, subtotal)
        return 0

    @property
    def shipping_cost(self):
        from django.conf import settings
        if self.coupon and self.coupon.is_valid and self.coupon.discount_type == 'free_shipping':
            return 0
        subtotal = self.subtotal - self.discount_amount
        if subtotal >= settings.FREE_SHIPPING_THRESHOLD:
            return 0
        return settings.STANDARD_SHIPPING_RATE

    @property
    def tax_amount(self):
        from django.conf import settings
        from decimal import Decimal
        taxable = self.subtotal - self.discount_amount
        return round(taxable * Decimal(str(settings.TAX_RATE)), 2)

    @property
    def total(self):
        return self.subtotal - self.discount_amount + self.shipping_cost + self.tax_amount

    def merge_with_session_cart(self, session_cart):
        """Merge session cart into user cart when user logs in"""
        for item in session_cart.items.all():
            existing = self.items.filter(product=item.product, variant=item.variant).first()
            if existing:
                existing.quantity += item.quantity
                existing.save()
            else:
                item.cart = self
                item.save()
        session_cart.delete()


class CartItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE)
    variant = models.ForeignKey('products.ProductVariant', on_delete=models.SET_NULL, null=True, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('cart', 'product', 'variant')

    def __str__(self):
        return f"{self.quantity}x {self.product.name} in cart"

    @property
    def unit_price(self):
        if self.variant and self.variant.price:
            return self.variant.price
        return self.product.price

    @property
    def total_price(self):
        return self.unit_price * self.quantity

    @property
    def is_available(self):
        if self.variant:
            return self.variant.stock >= self.quantity
        return self.product.stock >= self.quantity
