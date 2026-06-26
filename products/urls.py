from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('products/', views.product_list_view, name='list'),
    path('products/search/', views.search_view, name='search'),
    path('category/<slug:slug>/', views.category_view, name='category'),
    path('product/<slug:slug>/', views.product_detail_view, name='detail'),
    path('product/<uuid:product_id>/review/', views.add_review_view, name='add_review'),
    path('validate-coupon/', views.validate_coupon_view, name='validate_coupon'),
]
