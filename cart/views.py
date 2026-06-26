"""
Cart Views
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt

from .models import Cart, CartItem
from products.models import Product, ProductVariant


def _get_or_create_cart(request):
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
    else:
        if not request.session.session_key:
            request.session.create()
        cart, _ = Cart.objects.get_or_create(
            session_key=request.session.session_key,
            user__isnull=True
        )
    return cart


def cart_detail_view(request):
    cart = _get_or_create_cart(request)
    items = cart.items.select_related('product', 'variant').prefetch_related('product__images')

    return render(request, 'cart/cart.html', {
        'cart': cart,
        'items': items,
    })


@require_POST
def add_to_cart_view(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    variant_id = request.POST.get('variant_id')
    quantity = int(request.POST.get('quantity', 1))

    variant = None
    if variant_id:
        variant = get_object_or_404(ProductVariant, id=variant_id, product=product)

    # Stock check
    available_stock = variant.stock if variant else product.stock
    if quantity > available_stock:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': f'Only {available_stock} items available'}, status=400)
        messages.error(request, f'Only {available_stock} items available.')
        return redirect('products:detail', slug=product.slug)

    cart = _get_or_create_cart(request)
    item, created = CartItem.objects.get_or_create(
        cart=cart, product=product, variant=variant,
        defaults={'quantity': quantity}
    )

    if not created:
        new_qty = item.quantity + quantity
        if new_qty > available_stock:
            new_qty = available_stock
        item.quantity = new_qty
        item.save()

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'cart_count': cart.items_count,
            'message': f'"{product.name}" added to cart',
        })

    messages.success(request, f'"{product.name}" added to cart.')
    return redirect(request.META.get('HTTP_REFERER', 'cart:detail'))


@require_POST
def update_cart_view(request, item_id):
    item = get_object_or_404(CartItem, id=item_id)
    cart = _get_or_create_cart(request)

    if item.cart != cart:
        return JsonResponse({'error': 'Forbidden'}, status=403)

    quantity = int(request.POST.get('quantity', 1))
    available_stock = item.variant.stock if item.variant else item.product.stock

    if quantity <= 0:
        item.delete()
        message = 'Item removed from cart.'
    elif quantity > available_stock:
        item.quantity = available_stock
        item.save()
        message = f'Updated to max available: {available_stock}'
    else:
        item.quantity = quantity
        item.save()
        message = 'Cart updated.'

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'item_total': str(item.total_price) if quantity > 0 else '0',
            'cart_subtotal': str(cart.subtotal),
            'cart_total': str(cart.total),
            'cart_count': cart.items_count,
            'message': message,
        })

    messages.success(request, message)
    return redirect('cart:detail')


@require_POST
def remove_from_cart_view(request, item_id):
    cart = _get_or_create_cart(request)
    item = get_object_or_404(CartItem, id=item_id, cart=cart)
    product_name = item.product.name
    item.delete()

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'cart_count': cart.items_count,
            'cart_subtotal': str(cart.subtotal),
            'cart_total': str(cart.total),
            'message': f'"{product_name}" removed from cart.',
        })

    messages.success(request, f'"{product_name}" removed from cart.')
    return redirect('cart:detail')


@require_POST
def apply_coupon_view(request):
    from products.models import Coupon
    code = request.POST.get('code', '').strip().upper()
    cart = _get_or_create_cart(request)

    try:
        coupon = Coupon.objects.get(code=code)
        if not coupon.is_valid:
            messages.error(request, 'This coupon is expired or inactive.')
        elif cart.subtotal < coupon.minimum_order_amount:
            messages.error(request, f'Minimum order ₹{coupon.minimum_order_amount} required.')
        else:
            cart.coupon = coupon
            cart.save()
            messages.success(request, f'Coupon "{code}" applied! You save ₹{cart.discount_amount:.2f}')
    except Coupon.DoesNotExist:
        messages.error(request, 'Invalid coupon code.')

    return redirect('cart:detail')


@require_POST
def remove_coupon_view(request):
    cart = _get_or_create_cart(request)
    cart.coupon = None
    cart.save()
    messages.success(request, 'Coupon removed.')
    return redirect('cart:detail')


@require_POST
def buy_now_view(request, product_id):
    """Add to cart and redirect directly to checkout (Tap to Buy)"""
    from django.shortcuts import get_object_or_404, redirect
    from products.models import Product
    
    product = get_object_or_404(Product, id=product_id, is_active=True)
    quantity = int(request.POST.get("quantity", 1))
    variant_id = request.POST.get("variant_id")
    
    if not request.user.is_authenticated:
        return redirect(f"/accounts/login/?next=/orders/checkout/")
    
    variant = None
    if variant_id:
        from products.models import ProductVariant
        try:
            variant = ProductVariant.objects.get(id=variant_id, product=product)
        except ProductVariant.DoesNotExist:
            pass
    
    available_stock = variant.stock if variant else product.stock
    if quantity > available_stock:
        messages.error(request, f"Only {available_stock} items available.")
        return redirect("products:detail", slug=product.slug)
    
    cart = _get_or_create_cart(request)
    
    # Clear existing cart items and add only this product
    cart.items.all().delete()
    
    from .models import CartItem
    CartItem.objects.create(
        cart=cart, product=product, variant=variant,
        quantity=quantity
    )
    
    return redirect("orders:checkout")
