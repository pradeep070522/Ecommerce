from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    path('razorpay/<str:order_number>/', views.create_razorpay_order_view, name='create_razorpay_order'),
    path('success/', views.payment_success_view, name='payment_success'),
    path('failed/', views.payment_failed_view, name='payment_failed'),
    path('webhook/razorpay/', views.razorpay_webhook_view, name='razorpay_webhook'),
]
