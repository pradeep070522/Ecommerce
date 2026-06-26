"""
Orders Views — Checkout, Order Detail, History, Invoice, Cancel
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.conf import settings
from django.utils import timezone

from .models import Order, OrderItem, OrderTracking
from accounts.models import Address, User
from cart.models import Cart


def _get_cart(request):
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
    else:
        if not request.session.session_key:
            request.session.create()
        cart, _ = Cart.objects.get_or_create(
            session_key=request.session.session_key, user__isnull=True
        )
    return cart


@login_required
def checkout_view(request):
    cart = _get_cart(request)

    if not cart.items.exists():
        messages.warning(request, 'Your cart is empty.')
        return redirect('cart:detail')

    addresses    = request.user.addresses.all()
    default_addr = addresses.filter(is_default=True).first() or addresses.first()

    if request.method == 'POST':
        address_id     = request.POST.get('address_id', '').strip()
        payment_method = request.POST.get('payment_method', 'cod').strip()
        notes          = request.POST.get('notes', '').strip()

        # ── Resolve delivery address ──────────────────────────
        address = None
        if address_id and address_id != 'new':
            try:
                address = Address.objects.get(id=address_id, user=request.user)
            except (Address.DoesNotExist, Exception):
                messages.error(request, 'Selected address not found. Please choose again.')
                return render(request, 'orders/checkout.html', {
                    'cart': cart, 'addresses': addresses, 'default_address': default_addr,
                    'razorpay_key': settings.RAZORPAY_KEY_ID,
                })

        if address_id == 'new' or not address:
            # Build address from inline form fields (prefix: addr-)
            full_name    = request.POST.get('addr-full_name', '').strip()
            phone        = request.POST.get('addr-phone', '').strip()
            addr_line1   = request.POST.get('addr-address_line1', '').strip()
            addr_line2   = request.POST.get('addr-address_line2', '').strip()
            city         = request.POST.get('addr-city', '').strip()
            state        = request.POST.get('addr-state', '').strip()
            postal_code  = request.POST.get('addr-postal_code', '').strip()

            if not all([full_name, phone, addr_line1, city, state, postal_code]):
                messages.error(request, 'Please fill in all address fields.')
                return render(request, 'orders/checkout.html', {
                    'cart': cart, 'addresses': addresses, 'default_address': default_addr,
                    'razorpay_key': settings.RAZORPAY_KEY_ID,
                })

            address = Address.objects.create(
                user          = request.user,
                full_name     = full_name,
                phone         = phone,
                address_line1 = addr_line1,
                address_line2 = addr_line2,
                city          = city,
                state         = state,
                postal_code   = postal_code,
                country       = 'India',
                is_default    = not addresses.exists(),
            )

        # ── Create Order ─────────────────────────────────────
        order = Order.objects.create(
            user                 = request.user,
            shipping_name        = address.full_name,
            shipping_phone       = address.phone,
            shipping_email       = request.user.email,
            shipping_address     = address.address_line1 + (', ' + address.address_line2 if address.address_line2 else ''),
            shipping_city        = address.city,
            shipping_state       = address.state,
            shipping_postal_code = address.postal_code,
            shipping_country     = address.country,
            subtotal             = cart.subtotal,
            discount_amount      = cart.discount_amount,
            shipping_amount      = cart.shipping_cost,
            tax_amount           = cart.tax_amount,
            total_amount         = cart.total,
            coupon_code          = cart.coupon.code if cart.coupon else '',
            payment_method       = payment_method,
            notes                = notes,
            status               = 'pending',
            payment_status       = 'pending',
        )

        # ── Create order items & update stock ─────────────────
        for item in cart.items.select_related('product', 'variant').all():
            OrderItem.objects.create(
                order         = order,
                product       = item.product,
                variant       = item.variant,
                product_name  = item.product.name,
                product_sku   = item.variant.sku if item.variant else item.product.sku,
                variant_name  = str(item.variant) if item.variant else '',
                product_image = item.product.main_image.image.url if item.product.main_image else '',
                quantity      = item.quantity,
                unit_price    = item.unit_price,
                tax_rate      = item.product.tax_rate,
            )
            if item.variant:
                item.variant.stock = max(0, item.variant.stock - item.quantity)
                item.variant.save(update_fields=['stock'])
            else:
                item.product.stock       = max(0, item.product.stock - item.quantity)
                item.product.sales_count += item.quantity
                item.product.save(update_fields=['stock', 'sales_count'])

        # ── Coupon usage ──────────────────────────────────────
        if cart.coupon:
            cart.coupon.usage_count += 1
            cart.coupon.save(update_fields=['usage_count'])

        # ── Initial tracking ─────────────────────────────────
        OrderTracking.objects.create(order=order, status='pending', description='Order placed successfully.')

        # ── Clear cart ────────────────────────────────────────
        cart.items.all().delete()
        cart.coupon = None
        cart.save()

        # ── Route by payment method ───────────────────────────
        if payment_method == 'razorpay':
            return redirect('payments:create_razorpay_order', order_number=order.order_number)

        # COD — confirm immediately
        order.status = 'confirmed'
        order.save(update_fields=['status'])
        OrderTracking.objects.create(
            order=order, status='confirmed',
            description='Order confirmed. Cash on Delivery.'
        )
        messages.success(request, f'🎉 Order #{order.order_number} placed successfully!')
        return redirect('orders:success', order_number=order.order_number)

    return render(request, 'orders/checkout.html', {
        'cart':            cart,
        'addresses':       addresses,
        'default_address': default_addr,
        'razorpay_key':    settings.RAZORPAY_KEY_ID,
    })


@login_required
def order_success_view(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    return render(request, 'orders/success.html', {'order': order})


@login_required
def order_list_view(request):
    orders    = request.user.orders.prefetch_related('items').order_by('-created_at')
    paginator = Paginator(orders, 10)
    return render(request, 'orders/list.html', {'orders': paginator.get_page(request.GET.get('page', 1))})


@login_required
def order_detail_view(request, order_number):
    order = get_object_or_404(
        Order.objects.prefetch_related('items', 'tracking_history'),
        order_number=order_number, user=request.user
    )
    return render(request, 'orders/detail.html', {'order': order})


@login_required
@require_POST
def cancel_order_view(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    if not order.can_cancel():
        messages.error(request, 'This order cannot be cancelled.')
        return redirect('orders:detail', order_number=order_number)

    reason        = request.POST.get('reason', '')
    order.status  = 'cancelled'
    order.cancellation_reason = reason
    order.save(update_fields=['status', 'cancellation_reason'])

    for item in order.items.all():
        if item.variant:
            item.variant.stock += item.quantity
            item.variant.save(update_fields=['stock'])
        elif item.product:
            item.product.stock       += item.quantity
            item.product.sales_count  = max(0, item.product.sales_count - item.quantity)
            item.product.save(update_fields=['stock', 'sales_count'])

    OrderTracking.objects.create(
        order=order, status='cancelled',
        description=f'Cancelled by customer. Reason: {reason}',
        created_by=request.user
    )
    messages.success(request, f'Order #{order_number} cancelled.')
    return redirect('orders:detail', order_number=order_number)


@login_required
def invoice_view(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    return render(request, 'orders/invoice.html', {'order': order})


@login_required
def invoice_pdf_view(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)
    try:
        from reportlab.pdfgen import canvas as rl_canvas
        from reportlab.lib.pagesizes import A4
        import io as _io
        buf = _io.BytesIO()
        p   = rl_canvas.Canvas(buf, pagesize=A4)
        w, h = A4
        p.setFillColorRGB(.16,.28,.94); p.rect(0, h-70, w, 70, fill=True, stroke=False)
        p.setFillColorRGB(1,1,1); p.setFont('Helvetica-Bold', 20); p.drawString(30, h-40, 'Shop With Me')
        p.setFont('Helvetica', 10); p.drawString(30, h-58, 'INVOICE')
        p.setFillColorRGB(0,0,0); y = h-100
        p.setFont('Helvetica-Bold', 11); p.drawString(30, y, f'Invoice #: {order.order_number}')
        p.setFont('Helvetica', 9)
        p.drawString(30, y-14, f'Date: {order.created_at.strftime("%d %B %Y")}')
        p.drawString(30, y-26, f'Status: {order.get_status_display()}')
        y -= 60
        p.setFont('Helvetica-Bold', 10); p.drawString(30, y, 'Ship To:')
        p.setFont('Helvetica', 9)
        p.drawString(30, y-14, order.shipping_name)
        p.drawString(30, y-26, order.shipping_address)
        p.drawString(30, y-38, f'{order.shipping_city}, {order.shipping_state} {order.shipping_postal_code}')
        p.drawString(30, y-50, f'Phone: {order.shipping_phone}')
        y -= 80
        p.setFillColorRGB(.93,.93,.93); p.rect(30, y-4, w-60, 18, fill=True, stroke=False)
        p.setFillColorRGB(0,0,0); p.setFont('Helvetica-Bold', 9)
        p.drawString(35, y, 'PRODUCT'); p.drawString(310, y, 'QTY'); p.drawString(370, y, 'PRICE'); p.drawString(440, y, 'TOTAL')
        y -= 20; p.setFont('Helvetica', 9)
        for item in order.items.all():
            p.drawString(35, y, item.product_name[:50]); p.drawString(310, y, str(item.quantity))
            p.drawString(370, y, f'Rs.{item.unit_price}'); p.drawString(440, y, f'Rs.{item.total_price}')
            y -= 16
        y -= 10; p.line(30, y, w-30, y); y -= 14
        p.drawString(370, y, f'Subtotal: Rs.{order.subtotal}')
        if order.discount_amount > 0: y -= 14; p.drawString(370, y, f'Discount: -Rs.{order.discount_amount}')
        y -= 14; p.drawString(370, y, f'Shipping: Rs.{order.shipping_amount}')
        y -= 14; p.drawString(370, y, f'Tax: Rs.{order.tax_amount}')
        y -= 18; p.setFont('Helvetica-Bold', 11); p.drawString(370, y, f'TOTAL: Rs.{order.total_amount}')
        p.showPage(); p.save(); buf.seek(0)
        resp = HttpResponse(buf, content_type='application/pdf')
        resp['Content-Disposition'] = f'attachment; filename="invoice_{order.order_number}.pdf"'
        return resp
    except ImportError:
        messages.error(request, 'PDF library not available.')
        return redirect('orders:invoice', order_number=order_number)
