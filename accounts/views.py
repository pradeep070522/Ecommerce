"""
Accounts Views — Email+Phone Login, No OTP, Profile, Wishlist
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login as auth_login, logout as auth_logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .models import UserProfile, Address, Wishlist, WishlistItem
from .forms import (
    UserRegistrationForm, UserLoginForm,
    ProfileUpdateForm, AddressForm, PasswordChangeForm, ForgotPasswordForm
)
from products.models import Product

User = get_user_model()
BACKEND = 'django.contrib.auth.backends.ModelBackend'


def register_view(request):
    if request.user.is_authenticated:
        return redirect('products:home')
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.is_active   = True
            user.is_verified = True
            user.save()
            UserProfile.objects.get_or_create(user=user)
            Wishlist.objects.get_or_create(user=user)
            auth_login(request, user, backend=BACKEND)
            messages.success(request, 'Account created! Welcome to Shop With Me! 🎉')
            return redirect('products:home')
    else:
        form = UserRegistrationForm()
    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('products:home')

    form = UserLoginForm()

    if request.method == 'POST':
        form = UserLoginForm(request.POST)
        if form.is_valid():
            identifier = form.cleaned_data['identifier'].strip()
            password   = form.cleaned_data['password']
            user       = None
            digits     = ''.join(filter(str.isdigit, identifier))

            if len(digits) == 10:
                try:
                    u = User.objects.get(phone=digits, is_active=True)
                    if u.check_password(password):
                        user = u
                except User.DoesNotExist:
                    pass
            else:
                try:
                    u = User.objects.get(email__iexact=identifier, is_active=True)
                    if u.check_password(password):
                        user = u
                except User.DoesNotExist:
                    pass

            if user is not None:
                if not user.is_verified:
                    user.is_verified = True
                    user.save(update_fields=['is_verified'])
                auth_login(request, user, backend=BACKEND)
                user.last_login = timezone.now()
                user.save(update_fields=['last_login'])
                _merge_session_cart(request, user)
                messages.success(request, f'Welcome back, {user.get_short_name() or user.email}! 👋')
                return redirect(request.GET.get('next', '/'))
            else:
                messages.error(request, 'Invalid credentials. Please check your email/phone and password.')

    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    auth_logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('products:home')


def forgot_password_view(request):
    from django.contrib.auth.forms import PasswordResetForm
    if request.method == 'POST':
        form = PasswordResetForm(request.POST)
        if form.is_valid():
            form.save(
                request=request,
                use_https=request.is_secure(),
                email_template_name='registration/password_reset_email.html',
                subject_template_name='registration/password_reset_subject.txt',
            )
            messages.success(request, 'Password reset link sent to your email. Please check your inbox.')
            return redirect('accounts:login')
    else:
        form = PasswordResetForm()
    return render(request, 'accounts/forgot_password.html', {'form': form})


@login_required
def profile_view(request):
    profile = request.user.profile
    orders  = request.user.orders.order_by('-created_at')[:5]
    return render(request, 'accounts/profile.html', {
        'profile': profile, 'recent_orders': orders,
    })


@login_required
def profile_update_view(request):
    profile = request.user.profile
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, request.FILES, instance=profile, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated!')
            return redirect('accounts:profile')
    else:
        form = ProfileUpdateForm(instance=profile, user=request.user)
    return render(request, 'accounts/profile_update.html', {'form': form})


@login_required
def change_password_view(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            request.user.set_password(form.cleaned_data['new_password1'])
            request.user.save()
            messages.success(request, 'Password changed. Please login again.')
            return redirect('accounts:login')
    else:
        form = PasswordChangeForm(request.user)
    return render(request, 'accounts/change_password.html', {'form': form})


@login_required
def address_list_view(request):
    return render(request, 'accounts/addresses.html', {'addresses': request.user.addresses.all()})


@login_required
def address_add_view(request):
    if request.method == 'POST':
        form = AddressForm(request.POST)
        if form.is_valid():
            addr = form.save(commit=False); addr.user = request.user; addr.save()
            messages.success(request, 'Address added!')
            return redirect(request.GET.get('next', '/accounts/addresses/'))
    else:
        form = AddressForm()
    return render(request, 'accounts/address_form.html', {'form': form, 'action': 'Add'})


@login_required
def address_edit_view(request, pk):
    address = get_object_or_404(Address, pk=pk, user=request.user)
    if request.method == 'POST':
        form = AddressForm(request.POST, instance=address)
        if form.is_valid():
            form.save(); messages.success(request, 'Address updated!')
            return redirect('accounts:addresses')
    else:
        form = AddressForm(instance=address)
    return render(request, 'accounts/address_form.html', {'form': form, 'action': 'Edit'})


@login_required
@require_POST
def address_delete_view(request, pk):
    get_object_or_404(Address, pk=pk, user=request.user).delete()
    messages.success(request, 'Address deleted.')
    return redirect('accounts:addresses')


@login_required
def wishlist_view(request):
    wishlist, _ = Wishlist.objects.get_or_create(user=request.user)
    return render(request, 'accounts/wishlist.html', {
        'wishlist': wishlist,
        'items': wishlist.items.select_related('product').all(),
    })


@login_required
@require_POST
def wishlist_toggle_view(request, product_id):
    product     = get_object_or_404(Product, id=product_id, is_active=True)
    wishlist, _ = Wishlist.objects.get_or_create(user=request.user)
    item        = wishlist.items.filter(product=product).first()
    if item:
        item.delete()
        in_wishlist, msg = False, 'Removed from wishlist'
    else:
        WishlistItem.objects.create(wishlist=wishlist, product=product)
        in_wishlist, msg = True, 'Added to wishlist ❤️'
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'in_wishlist': in_wishlist, 'message': msg})
    messages.success(request, msg)
    return redirect(request.META.get('HTTP_REFERER', '/accounts/wishlist/'))


def _merge_session_cart(request, user):
    from cart.models import Cart
    session_key = request.session.session_key
    if not session_key:
        return
    try:
        session_cart = Cart.objects.get(session_key=session_key, user__isnull=True)
        user_cart, _ = Cart.objects.get_or_create(user=user)
        user_cart.merge_with_session_cart(session_cart)
    except Cart.DoesNotExist:
        pass
