from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('checkout/', views.checkout_view, name='checkout'),
    path('success/<str:order_number>/', views.order_success_view, name='success'),
    path('', views.order_list_view, name='list'),
    path('<str:order_number>/', views.order_detail_view, name='detail'),
    path('<str:order_number>/cancel/', views.cancel_order_view, name='cancel'),
    path('<str:order_number>/invoice/', views.invoice_view, name='invoice'),
    path('<str:order_number>/invoice/pdf/', views.invoice_pdf_view, name='invoice_pdf'),
]
