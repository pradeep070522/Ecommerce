from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('register/',                          views.register_view,            name='register'),
    path('login/',                             views.login_view,               name='login'),
    path('logout/',                            views.logout_view,              name='logout'),
    # Password reset (Django built-in email link flow)
    path('forgot-password/',                   views.forgot_password_view,     name='forgot_password'),
    # Profile
    path('profile/',                           views.profile_view,             name='profile'),
    path('profile/edit/',                      views.profile_update_view,      name='profile_update'),
    path('profile/change-password/',           views.change_password_view,     name='change_password'),
    # Addresses
    path('addresses/',                         views.address_list_view,        name='addresses'),
    path('addresses/add/',                     views.address_add_view,         name='address_add'),
    path('addresses/<uuid:pk>/edit/',          views.address_edit_view,        name='address_edit'),
    path('addresses/<uuid:pk>/delete/',        views.address_delete_view,      name='address_delete'),
    # Wishlist
    path('wishlist/',                          views.wishlist_view,            name='wishlist'),
    path('wishlist/toggle/<uuid:product_id>/', views.wishlist_toggle_view,     name='wishlist_toggle'),
]
