from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('',                                    views.dashboard_home_view,  name='home'),
    path('orders/',                             views.orders_list_view,     name='orders'),
    path('orders/<str:order_number>/',          views.order_detail_view,    name='order_detail'),
    path('products/',                           views.products_list_view,   name='products'),
    path('products/add/',                       views.product_add_view,     name='product_add'),
    path('products/<uuid:product_id>/edit/',    views.product_edit_view,    name='product_edit'),
    path('products/<uuid:product_id>/gallery/', views.product_gallery_view, name='product_gallery'),
    path('products/<uuid:product_id>/delete/',  views.product_delete_view,  name='product_delete'),
    path('categories/',                         views.categories_view,      name='categories'),
    path('staff/',                              views.staff_list_view,      name='staff'),
    path('customers/',                          views.users_list_view,      name='users'),
    path('coupons/',                            views.coupons_view,         name='coupons'),
    path('reviews/',                            views.reviews_view,         name='reviews'),
    path('inventory/',                          views.inventory_view,       name='inventory'),
    path('sales-report/',                       views.sales_report_view,    name='sales_report'),
    path('site-settings/',                      views.site_settings_view,   name='site_settings'),
    path('banners/',                            views.banners_view,         name='banners'),
    path('print-labels/',                       views.print_labels_view,    name='print_labels'),
    path('user-guide/',                         views.user_guide_view,      name='user_guide'),
]
