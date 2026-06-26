"""
Payments Views - Razorpay Integration
"""
import json
import hmac
import hashlib
import razorpay

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.http import JsonResponse, HttpResponseBadRequest
from django.contrib import messages
from django.conf import settings
from django.utils import timezone

from orders.models import Order, OrderTracking
from .models import Payment


def _get_razorpay_client():
    return razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))


@login_required
def create_razorpay_order_view(request, order_number):
    order = get_object_or_404(Order, order_number=order_number, user=request.user)

    if order.payment_status == 'paid':
        return redirect('orders:success', order_number=order_number)

    try:
        client = _get_razorpay_client()
        amount_paise = int(order.total_amount * 100)  # Convert to paise

        rz_order = client.order.create({
            'amount': amount_paise,
            'currency': settings.RAZORPAY_CURRENCY,
            'receipt': order.order_number,
            'notes': {
                'order_id': str(order.id),
                'user_email': order.shipping_email,
            }
        })

        # Save gateway order ID
        order.razorpay_order_id = rz_order['id']
        order.save(update_fields=['razorpay_order_id'])

        # Create payment record
        Payment.objects.update_or_create(
            order=order,
            defaults={
                'gateway': 'razorpay',
                'amount': order.total_amount,
                'currency': settings.RAZORPAY_CURRENCY,
                'status': 'created',
                'gateway_order_id': rz_order['id'],
                'gateway_response': rz_order,
            }
        )

        return render(request, 'payments/razorpay_checkout.html', {
            'order': order,
            'razorpay_order_id': rz_order['id'],
            'razorpay_key': settings.RAZORPAY_KEY_ID,
            'amount': amount_paise,
            'currency': settings.RAZORPAY_CURRENCY,
            'name': settings.SITE_NAME,
            'description': f'Order #{order.order_number}',
            'prefill': {
                'name': order.shipping_name,
                'email': order.shipping_email,
                'contact': order.shipping_phone,
            }
        })

    except Exception as e:
        messages.error(request, f'Payment initialization failed: {str(e)}')
        return redirect('orders:detail', order_number=order_number)


@csrf_exempt
@require_POST
def payment_success_view(request):
    data = request.POST

    razorpay_order_id = data.get('razorpay_order_id', '')
    razorpay_payment_id = data.get('razorpay_payment_id', '')
    razorpay_signature = data.get('razorpay_signature', '')

    # Verify signature
    try:
        client = _get_razorpay_client()
        params_dict = {
            'razorpay_order_id': razorpay_order_id,
            'razorpay_payment_id': razorpay_payment_id,
            'razorpay_signature': razorpay_signature,
        }
        client.utility.verify_payment_signature(params_dict)
    except razorpay.errors.SignatureVerificationError:
        return redirect('payments:payment_failed')
    except Exception:
        return redirect('payments:payment_failed')

    # Update order
    try:
        order = Order.objects.get(razorpay_order_id=razorpay_order_id)
        order.razorpay_payment_id = razorpay_payment_id
        order.razorpay_signature = razorpay_signature
        order.payment_status = 'paid'
        order.status = 'confirmed'
        order.save(update_fields=['razorpay_payment_id', 'razorpay_signature', 'payment_status', 'status'])

        # Update payment record
        Payment.objects.filter(order=order).update(
            status='captured',
            gateway_payment_id=razorpay_payment_id,
            gateway_signature=razorpay_signature,
        )

        OrderTracking.objects.create(
            order=order,
            status='confirmed',
            description=f'Payment received via Razorpay. Payment ID: {razorpay_payment_id}'
        )

        return redirect('orders:success', order_number=order.order_number)

    except Order.DoesNotExist:
        return redirect('payments:payment_failed')


def payment_failed_view(request):
    return render(request, 'payments/failed.html')


@csrf_exempt
@require_POST
def razorpay_webhook_view(request):
    """Handle Razorpay webhooks for server-side payment verification"""
    webhook_secret = settings.RAZORPAY_KEY_SECRET
    webhook_signature = request.META.get('HTTP_X_RAZORPAY_SIGNATURE', '')

    body = request.body
    expected_signature = hmac.new(
        webhook_secret.encode('utf-8'),
        body,
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(expected_signature, webhook_signature):
        return HttpResponseBadRequest('Invalid signature')

    try:
        payload = json.loads(body)
        event = payload.get('event')

        if event == 'payment.captured':
            payment_entity = payload['payload']['payment']['entity']
            order_id = payment_entity.get('order_id')

            try:
                order = Order.objects.get(razorpay_order_id=order_id)
                if order.payment_status != 'paid':
                    order.payment_status = 'paid'
                    order.status = 'confirmed'
                    order.razorpay_payment_id = payment_entity.get('id', '')
                    order.save()

                    Payment.objects.filter(order=order).update(
                        status='captured',
                        gateway_payment_id=payment_entity.get('id', ''),
                    )
            except Order.DoesNotExist:
                pass

        elif event == 'payment.failed':
            payment_entity = payload['payload']['payment']['entity']
            order_id = payment_entity.get('order_id')

            try:
                order = Order.objects.get(razorpay_order_id=order_id)
                Payment.objects.filter(order=order).update(
                    status='failed',
                    failure_reason=payment_entity.get('error_description', '')
                )
            except Order.DoesNotExist:
                pass

    except Exception:
        pass

    return JsonResponse({'status': 'ok'})
