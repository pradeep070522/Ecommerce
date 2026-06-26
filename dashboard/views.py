"""
Dashboard Views — Complete Admin Panel
Staff = Orders + Products + Inventory only
Admin = Everything
"""
import json
from datetime import timedelta, datetime

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db.models import Sum, Count, Q
from django.db.models.functions import TruncMonth, TruncDay
from django.utils import timezone
from django.utils.timezone import make_aware
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.views.decorators.http import require_POST

from orders.models import Order, OrderTracking, OrderItem
from products.models import Product, Category, Brand, Review, Coupon
from accounts.models import Address
from payments.models import Payment
from .models import SiteSettings, OfferBanner

User = get_user_model()


def admin_required(view_func):
    """Full admin access only"""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f'/accounts/login/?next={request.path}')
        if not (request.user.is_staff or request.user.role in ['admin', 'staff']):
            messages.error(request, 'Access denied. Staff only area.')
            return redirect('/')
        return view_func(request, *args, **kwargs)
    wrapper.__name__ = view_func.__name__
    return wrapper


def superadmin_required(view_func):
    """Super admin only - blocks staff role"""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f'/accounts/login/?next={request.path}')
        if not (request.user.is_superuser or request.user.role == 'admin'):
            messages.error(request, 'This section requires Admin access. Contact your administrator.')
            return redirect('dashboard:home')
        return view_func(request, *args, **kwargs)
    wrapper.__name__ = view_func.__name__
    return wrapper


def _pending_count():
    return Order.objects.filter(status='pending').count()


def _is_admin(user):
    return user.is_superuser or user.role == 'admin'


# ════════════════════════════════════════════════════════
# DASHBOARD HOME
# ════════════════════════════════════════════════════════
@admin_required
def dashboard_home_view(request):
    now        = timezone.now()
    thirty_ago = now - timedelta(days=30)
    seven_ago  = now - timedelta(days=7)

    stats = {
        'total_orders':      Order.objects.count(),
        'orders_today':      Order.objects.filter(created_at__date=now.date()).count(),
        'orders_week':       Order.objects.filter(created_at__gte=seven_ago).count(),
        'total_revenue':     Order.objects.filter(payment_status='paid').aggregate(t=Sum('total_amount'))['t'] or 0,
        'revenue_today':     Order.objects.filter(payment_status='paid', created_at__date=now.date()).aggregate(t=Sum('total_amount'))['t'] or 0,
        'revenue_month':     Order.objects.filter(payment_status='paid', created_at__gte=thirty_ago).aggregate(t=Sum('total_amount'))['t'] or 0,
        'total_products':    Product.objects.filter(is_active=True).count(),
        'active_products':   Product.objects.filter(is_active=True, status='active').count(),
        'total_customers':   User.objects.filter(role='customer').count(),
        'new_customers':     User.objects.filter(role='customer', date_joined__gte=thirty_ago).count(),
        'total_staff':       User.objects.filter(role__in=['staff','admin']).count(),
        'pending_orders':    Order.objects.filter(status='pending').count(),
        'confirmed_orders':  Order.objects.filter(status='confirmed').count(),
        'processing_orders': Order.objects.filter(status='processing').count(),
        'shipped_orders':    Order.objects.filter(status='shipped').count(),
        'delivered_orders':  Order.objects.filter(status='delivered').count(),
        'cancelled_orders':  Order.objects.filter(status='cancelled').count(),
        'low_stock':         Product.objects.filter(stock__lte=10, stock__gt=0, is_active=True).count(),
        'out_of_stock':      Product.objects.filter(stock=0, is_active=True).count(),
        'pending_reviews':   Review.objects.filter(is_approved=False).count(),
    }

    recent_orders = Order.objects.select_related('user').order_by('-created_at')[:8]
    chart_data    = list(
        Order.objects.filter(payment_status='paid', created_at__gte=thirty_ago)
        .annotate(day=TruncDay('created_at')).values('day')
        .annotate(revenue=Sum('total_amount'), count=Count('id')).order_by('day')
    )
    revenue_data = {
        'labels':  [i['day'].strftime('%d %b') for i in chart_data],
        'revenue': [float(i['revenue'] or 0) for i in chart_data],
        'orders':  [i['count'] for i in chart_data],
    }
    top_products  = Product.objects.filter(is_active=True).order_by('-sales_count')[:5]
    top_customers = User.objects.filter(role='customer').annotate(
        total_spent=Sum('orders__total_amount', filter=Q(orders__payment_status='paid'))
    ).order_by('-total_spent')[:5]

    return render(request, 'dashboard/home.html', {
        'stats': stats, 'recent_orders': recent_orders,
        'revenue_data': json.dumps(revenue_data),
        'top_products': top_products, 'top_customers': top_customers,
        'pending_orders_count': stats['pending_orders'],
        'is_admin': _is_admin(request.user),
    })


# ════════════════════════════════════════════════════════
# ORDERS  (staff + admin)
# ════════════════════════════════════════════════════════
@admin_required
def orders_list_view(request):
    orders = Order.objects.select_related('user').order_by('-created_at')
    status = request.GET.get('status',''); payment_status = request.GET.get('payment_status','')
    search = request.GET.get('search','');  date_from = request.GET.get('date_from','')
    date_to = request.GET.get('date_to','')
    if status:          orders = orders.filter(status=status)
    if payment_status:  orders = orders.filter(payment_status=payment_status)
    if search:
        orders = orders.filter(Q(order_number__icontains=search)|Q(shipping_name__icontains=search)|
                               Q(shipping_email__icontains=search)|Q(shipping_phone__icontains=search))
    if date_from:
        try: orders = orders.filter(created_at__date__gte=date_from)
        except: pass
    if date_to:
        try: orders = orders.filter(created_at__date__lte=date_to)
        except: pass
    if request.GET.get('export') == 'excel':
        return _export_orders_excel(orders)
    return render(request, 'dashboard/orders.html', {
        'orders': Paginator(orders,25).get_page(request.GET.get('page',1)),
        'status_choices': Order.STATUS_CHOICES, 'current_status': status,
        'pending_orders_count': _pending_count(), 'is_admin': _is_admin(request.user),
    })


@admin_required
def order_detail_view(request, order_number):
    order = get_object_or_404(Order.objects.prefetch_related('items','tracking_history'), order_number=order_number)
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'update_status':
            ns = request.POST.get('status')
            if ns in [s[0] for s in Order.STATUS_CHOICES]:
                order.status = ns
                if ns == 'delivered': order.delivered_at = timezone.now(); order.payment_status = 'paid'
                order.save()
                OrderTracking.objects.create(order=order, status=ns,
                    description=request.POST.get('note', f'Status → {ns}'), created_by=request.user)
                messages.success(request, f'Order status → {ns}')
        elif action == 'add_tracking':
            order.tracking_number = request.POST.get('tracking_number','')
            order.courier_name    = request.POST.get('courier_name','')
            if order.status == 'confirmed':
                order.status = 'shipped'
                OrderTracking.objects.create(order=order, status='shipped',
                    description=f'Shipped via {order.courier_name}. Tracking: {order.tracking_number}',
                    created_by=request.user)
            order.save(); messages.success(request, 'Tracking saved.')
        return redirect('dashboard:order_detail', order_number=order_number)
    return render(request, 'dashboard/order_detail.html', {
        'order': order, 'status_choices': Order.STATUS_CHOICES,
        'pending_orders_count': _pending_count(), 'is_admin': _is_admin(request.user),
    })


# ════════════════════════════════════════════════════════
# PRODUCTS  (staff + admin)
# ════════════════════════════════════════════════════════
@admin_required
def products_list_view(request):
    products = Product.objects.select_related('category','brand').order_by('-created_at')
    if request.GET.get('search'):
        products = products.filter(Q(name__icontains=request.GET['search'])|Q(sku__icontains=request.GET['search']))
    if request.GET.get('category'): products = products.filter(category_id=request.GET['category'])
    if request.GET.get('status'):   products = products.filter(status=request.GET['status'])
    if request.GET.get('export') == 'excel': return _export_products_excel(products)
    return render(request, 'dashboard/products.html', {
        'products': Paginator(products,20).get_page(request.GET.get('page',1)),
        'categories': Category.objects.filter(is_active=True),
        'pending_orders_count': _pending_count(), 'is_admin': _is_admin(request.user),
    })


def _product_form_context(request):
    return {
        'categories': Category.objects.filter(is_active=True),
        'brands': Brand.objects.filter(is_active=True),
        'pending_orders_count': _pending_count(),
        'is_admin': _is_admin(request.user),
        'product': None,
    }


def _field_values_from_post(post_data):
    """Build a flat dict of field values from a submitted POST (used to re-populate the form on error)."""
    return {
        'name': post_data.get('name', ''),
        'short_description': post_data.get('short_description', ''),
        'description': post_data.get('description', ''),
        'price': post_data.get('price', ''),
        'compare_price': post_data.get('compare_price', ''),
        'tax_rate': post_data.get('tax_rate', '18'),
        'stock': post_data.get('stock', ''),
        'tags': post_data.get('tags', ''),
        'status': post_data.get('status', ''),
        'category': post_data.get('category', ''),
        'brand': post_data.get('brand', ''),
        'is_active': 'is_active' in post_data,
        'is_featured': 'is_featured' in post_data,
        'is_new_arrival': 'is_new_arrival' in post_data,
        'is_bestseller': 'is_bestseller' in post_data,
    }


def _field_values_from_product(product):
    """Build the same flat dict shape from an existing Product instance (for the Edit form)."""
    return {
        'name': product.name,
        'short_description': product.short_description,
        'description': product.description,
        'price': product.price,
        'compare_price': product.compare_price,
        'tax_rate': product.tax_rate,
        'stock': product.stock,
        'tags': product.tags,
        'status': product.status,
        'category': str(product.category_id) if product.category_id else '',
        'brand': str(product.brand_id) if product.brand_id else '',
        'is_active': product.is_active,
        'is_featured': product.is_featured,
        'is_new_arrival': product.is_new_arrival,
        'is_bestseller': product.is_bestseller,
    }


_EMPTY_FIELD_VALUES = {
    'name': '', 'short_description': '', 'description': '', 'price': '',
    'compare_price': '', 'tax_rate': '18', 'stock': '', 'tags': '', 'status': '',
    'category': '', 'brand': '', 'is_active': True, 'is_featured': False,
    'is_new_arrival': False, 'is_bestseller': False,
}


def _validate_product_fields(request, require_image):
    """Returns a list of human-readable error messages for missing required fields."""
    errors = []
    if not request.POST.get('name', '').strip():
        errors.append('Product Name is required.')
    if not request.POST.get('short_description', '').strip():
        errors.append('Short Description is required.')
    if not request.POST.get('description', '').strip():
        errors.append('Full Description is required.')
    price = request.POST.get('price', '').strip()
    if not price:
        errors.append('Selling Price is required.')
    else:
        try:
            if float(price) <= 0:
                errors.append('Selling Price must be greater than 0.')
        except ValueError:
            errors.append('Selling Price must be a valid number.')
    compare_price = request.POST.get('compare_price', '').strip()
    if not compare_price:
        errors.append('Original Price is required.')
    stock = request.POST.get('stock', '').strip()
    if stock == '':
        errors.append('Stock Quantity is required.')
    else:
        try:
            if int(stock) < 0:
                errors.append('Stock Quantity cannot be negative.')
        except ValueError:
            errors.append('Stock Quantity must be a valid number.')
    if not request.POST.get('tax_rate', '').strip():
        errors.append('GST Rate is required.')
    if not request.POST.get('category', '').strip():
        errors.append('Category is required.')
    if not request.POST.get('brand', '').strip():
        errors.append('Brand is required.')
    if not request.POST.get('status', '').strip():
        errors.append('Publish Status is required.')
    if not request.POST.get('tags', '').strip():
        errors.append('At least one tag is required (helps search).')
    if require_image and 'image' not in request.FILES:
        errors.append('Product Image is required.')
    return errors


@admin_required
def product_add_view(request):
    if request.method == 'POST':
        from django.utils.text import slugify
        import uuid

        errors = _validate_product_fields(request, require_image=True)
        if errors:
            for e in errors:
                messages.error(request, e)
            return render(request, 'dashboard/product_form.html', {
                **_product_form_context(request), 'action': 'Add',
                'fv': _field_values_from_post(request.POST),
            })

        name = request.POST.get('name', '').strip()
        slug = slugify(name)
        if Product.objects.filter(slug=slug).exists():
            slug = f"{slug}-{str(uuid.uuid4())[:4]}"

        product = Product(
            name=name, slug=slug,
            description=request.POST.get('description', '').strip(),
            short_description=request.POST.get('short_description', '').strip(),
            price=request.POST.get('price'),
            compare_price=request.POST.get('compare_price') or None,
            stock=request.POST.get('stock'),
            status=request.POST.get('status'),
            is_active='is_active' in request.POST,
            is_featured='is_featured' in request.POST,
            is_new_arrival='is_new_arrival' in request.POST,
            is_bestseller='is_bestseller' in request.POST,
            tags=request.POST.get('tags', '').strip(),
            tax_rate=request.POST.get('tax_rate'),
        )
        product.category = Category.objects.get(id=request.POST.get('category'))
        product.brand = Brand.objects.get(id=request.POST.get('brand'))
        product.save()

        from products.models import ProductImage
        ProductImage.objects.create(
            product=product, image=request.FILES['image'], alt_text=name, is_primary=True
        )

        messages.success(request, f'✅ Product "{name}" created!')
        return redirect('dashboard:products')

    return render(request, 'dashboard/product_form.html', {
        **_product_form_context(request), 'action': 'Add',
        'fv': _EMPTY_FIELD_VALUES,
    })


@admin_required
def product_edit_view(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    if request.method == 'POST':
        # Image is only required on edit if the product currently has none and none was uploaded
        require_image_extra = not product.images.exists() and 'image' not in request.FILES
        errors = _validate_product_fields(request, require_image=False)
        if require_image_extra:
            errors.append('Product Image is required.')
        if errors:
            for e in errors:
                messages.error(request, e)
            return render(request, 'dashboard/product_form.html', {
                **_product_form_context(request), 'product': product, 'action': 'Edit',
                'fv': _field_values_from_post(request.POST),
            })

        product.name = request.POST.get('name', '').strip()
        product.description = request.POST.get('description', '').strip()
        product.short_description = request.POST.get('short_description', '').strip()
        product.price = request.POST.get('price')
        product.compare_price = request.POST.get('compare_price') or None
        product.stock = request.POST.get('stock')
        product.status = request.POST.get('status')
        product.is_active = 'is_active' in request.POST
        product.is_featured = 'is_featured' in request.POST
        product.is_new_arrival = 'is_new_arrival' in request.POST
        product.is_bestseller = 'is_bestseller' in request.POST
        product.tags = request.POST.get('tags', '').strip()
        product.tax_rate = request.POST.get('tax_rate')
        product.category = Category.objects.get(id=request.POST.get('category'))
        product.brand = Brand.objects.get(id=request.POST.get('brand'))
        product.save()

        if 'image' in request.FILES:
            from products.models import ProductImage
            product.images.filter(is_primary=True).update(is_primary=False)
            ProductImage.objects.create(
                product=product, image=request.FILES['image'], alt_text=product.name, is_primary=True
            )

        messages.success(request, f'✅ Product "{product.name}" updated!')
        return redirect('dashboard:products')

    return render(request, 'dashboard/product_form.html', {
        **_product_form_context(request), 'product': product, 'action': 'Edit',
        'fv': _field_values_from_product(product),
    })


@admin_required
@require_POST
def product_delete_view(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    name = product.name; product.is_active=False; product.status='archived'; product.save()
    messages.success(request, f'Product "{name}" archived.')
    return redirect('dashboard:products')


@admin_required
def product_gallery_view(request, product_id):
    """Manage extra product photos and the optional product video."""
    from products.models import ProductImage
    product = get_object_or_404(Product, id=product_id)

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'add_photos':
            files = request.FILES.getlist('photos')
            if not files:
                messages.error(request, 'Please choose at least one photo to upload.')
            else:
                has_primary = product.images.filter(is_primary=True).exists()
                next_order = product.images.count()
                for i, f in enumerate(files):
                    ProductImage.objects.create(
                        product=product, image=f, alt_text=product.name,
                        is_primary=(not has_primary and i == 0),
                        order=next_order + i,
                    )
                messages.success(request, f'✅ {len(files)} photo(s) added to gallery!')

        elif action == 'set_primary':
            img = get_object_or_404(ProductImage, id=request.POST.get('image_id'), product=product)
            product.images.filter(is_primary=True).update(is_primary=False)
            img.is_primary = True
            img.save()
            messages.success(request, 'Primary photo updated.')

        elif action == 'delete_photo':
            img = get_object_or_404(ProductImage, id=request.POST.get('image_id'), product=product)
            was_primary = img.is_primary
            img.delete()
            if was_primary:
                fallback = product.images.first()
                if fallback:
                    fallback.is_primary = True
                    fallback.save()
            messages.success(request, 'Photo removed.')

        elif action == 'upload_video':
            if 'video' in request.FILES:
                product.video = request.FILES['video']
                product.save(update_fields=['video'])
                messages.success(request, '✅ Product video uploaded!')
            else:
                messages.error(request, 'Please choose a video file to upload.')

        elif action == 'remove_video':
            product.video.delete(save=False)
            product.video = None
            product.save(update_fields=['video'])
            messages.success(request, 'Product video removed.')

        return redirect('dashboard:product_gallery', product_id=product.id)

    return render(request, 'dashboard/product_gallery.html', {
        **_product_form_context(request),
        'product': product,
        'photos': product.images.all(),
    })


# ════════════════════════════════════════════════════════
# CATEGORIES  (admin only)
# ════════════════════════════════════════════════════════
@superadmin_required
def categories_view(request):
    categories = Category.objects.all().order_by('order', 'name')
    brands = Brand.objects.all().order_by('name')

    if request.method == 'POST':
        action = request.POST.get('action')

        # ── Category actions ──────────────────────────────
        if action == 'create_category' or action == 'create':
            from django.utils.text import slugify
            name = request.POST.get('name', '').strip()
            if name:
                slug = slugify(name)
                if Category.objects.filter(slug=slug).exists():
                    slug = f"{slug}-2"
                parent_id = request.POST.get('parent_id')
                cat = Category(
                    name=name, slug=slug, description=request.POST.get('description', ''),
                    is_active='is_active' in request.POST,
                    order=int(request.POST.get('order', 0) or 0),
                )
                if parent_id:
                    try:
                        cat.parent = Category.objects.get(id=parent_id)
                    except Category.DoesNotExist:
                        pass
                if 'image' in request.FILES:
                    cat.image = request.FILES['image']
                cat.save()
                messages.success(request, f'✅ Category "{name}" created!')
            else:
                messages.error(request, 'Category name required.')

        elif action == 'toggle_category' or action == 'toggle':
            cat = get_object_or_404(Category, id=request.POST.get('cat_id'))
            cat.is_active = not cat.is_active
            cat.save()

        elif action == 'delete_category':
            cat = get_object_or_404(Category, id=request.POST.get('cat_id'))
            product_count = Product.objects.filter(category=cat).count()
            if product_count > 0:
                messages.error(
                    request,
                    f'Cannot delete "{cat.name}" — {product_count} product(s) still use this category. '
                    f'Reassign or delete those products first.'
                )
            else:
                name = cat.name
                cat.delete()
                messages.success(request, f'Category "{name}" deleted.')

        # ── Brand actions ──────────────────────────────────
        elif action == 'create_brand':
            name = request.POST.get('brand_name', '').strip()
            if name:
                if Brand.objects.filter(name__iexact=name).exists():
                    messages.error(request, f'Brand "{name}" already exists.')
                else:
                    brand = Brand(name=name, is_active='brand_is_active' in request.POST)
                    if 'logo' in request.FILES:
                        brand.logo = request.FILES['logo']
                    brand.save()
                    messages.success(request, f'✅ Brand "{name}" created!')
            else:
                messages.error(request, 'Brand name required.')

        elif action == 'toggle_brand':
            brand = get_object_or_404(Brand, id=request.POST.get('brand_id'))
            brand.is_active = not brand.is_active
            brand.save()

        elif action == 'delete_brand':
            brand = get_object_or_404(Brand, id=request.POST.get('brand_id'))
            product_count = Product.objects.filter(brand=brand).count()
            if product_count > 0:
                messages.error(
                    request,
                    f'Cannot delete "{brand.name}" — {product_count} product(s) still use this brand. '
                    f'Reassign or delete those products first.'
                )
            else:
                name = brand.name
                brand.delete()
                messages.success(request, f'Brand "{name}" deleted.')

        return redirect('dashboard:categories')

    return render(request, 'dashboard/categories.html', {
        'categories': categories, 'brands': brands,
        'pending_orders_count': _pending_count(), 'is_admin': _is_admin(request.user),
    })


# ════════════════════════════════════════════════════════
# STAFF MANAGEMENT  (admin only)
# ════════════════════════════════════════════════════════
@superadmin_required
def staff_list_view(request):
    staff_users = User.objects.filter(role__in=['staff','admin']).order_by('-date_joined')
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create':
            email=request.POST.get('email','').strip(); fname=request.POST.get('first_name','').strip()
            lname=request.POST.get('last_name','').strip(); phone=request.POST.get('phone','').strip() or None
            role=request.POST.get('role','staff'); password=request.POST.get('password','').strip()
            if not all([email,fname,password]):
                messages.error(request, 'Email, name and password required.')
            elif User.objects.filter(email=email).exists():
                messages.error(request, f'Email already exists.')
            elif phone and User.objects.filter(phone=phone).exists():
                messages.error(request, f'Phone already registered.')
            else:
                user = User.objects.create_user(email=email,password=password,first_name=fname,
                    last_name=lname,phone=phone,role=role,is_staff=True,is_verified=True)
                from accounts.models import UserProfile, Wishlist
                UserProfile.objects.get_or_create(user=user)
                Wishlist.objects.get_or_create(user=user)
                messages.success(request, f'✅ Staff "{email}" created with {role} access!')
        elif action == 'toggle_active':
            user = get_object_or_404(User, id=request.POST.get('user_id'))
            user.is_active = not user.is_active; user.save()
            messages.success(request, f'User {"activated" if user.is_active else "deactivated"}.')
        elif action == 'reset_password':
            user=get_object_or_404(User,id=request.POST.get('user_id'))
            new_pwd=request.POST.get('new_password','').strip()
            if len(new_pwd)>=8: user.set_password(new_pwd); user.save(); messages.success(request,f'Password reset for {user.email}')
            else: messages.error(request,'Password must be 8+ characters.')
        elif action == 'delete':
            user = get_object_or_404(User, id=request.POST.get('user_id'))
            if user != request.user:
                user.is_active=False; user.role='customer'; user.is_staff=False; user.save()
                messages.success(request, 'Staff account deactivated.')
            else: messages.error(request, 'Cannot deactivate yourself.')
        return redirect('dashboard:staff')
    return render(request,'dashboard/staff.html',{
        'staff_users':staff_users,'pending_orders_count':_pending_count(),'is_admin':_is_admin(request.user)})


# ════════════════════════════════════════════════════════
# CUSTOMERS  (admin only)
# ════════════════════════════════════════════════════════
@superadmin_required
def users_list_view(request):
    users = User.objects.filter(role='customer').annotate(
        order_count=Count('orders'),
        total_spent=Sum('orders__total_amount',filter=Q(orders__payment_status='paid'))
    ).order_by('-date_joined')
    if request.GET.get('search'):
        s=request.GET['search']
        users=users.filter(Q(email__icontains=s)|Q(first_name__icontains=s)|Q(last_name__icontains=s)|Q(phone__icontains=s))
    if request.GET.get('export')=='excel': return _export_customers_excel(users)
    return render(request,'dashboard/users.html',{
        'users':Paginator(users,25).get_page(request.GET.get('page',1)),
        'pending_orders_count':_pending_count(),'is_admin':_is_admin(request.user)})


# ════════════════════════════════════════════════════════
# COUPONS  (admin only)
# ════════════════════════════════════════════════════════
@superadmin_required
def coupons_view(request):
    coupons = Coupon.objects.all().order_by('-id')
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create':
            from decimal import Decimal
            try:
                Coupon.objects.create(
                    code=request.POST.get('code','').strip().upper(),
                    discount_type=request.POST.get('discount_type','percentage'),
                    discount_value=Decimal(request.POST.get('discount_value',0) or 0),
                    minimum_order_amount=Decimal(request.POST.get('minimum_order_amount',0) or 0),
                    usage_limit=int(request.POST.get('usage_limit',0) or 0) or None,
                    valid_from=timezone.now(),
                    valid_until=timezone.now()+timedelta(days=int(request.POST.get('valid_days',30) or 30)),
                    is_active='is_active' in request.POST,
                )
                messages.success(request,'✅ Coupon created!')
            except Exception as e: messages.error(request,f'Error: {e}')
        elif action=='toggle':
            c=get_object_or_404(Coupon,id=request.POST.get('coupon_id')); c.is_active=not c.is_active; c.save()
        elif action=='delete':
            get_object_or_404(Coupon,id=request.POST.get('coupon_id')).delete(); messages.success(request,'Deleted.')
        return redirect('dashboard:coupons')
    return render(request,'dashboard/coupons.html',{
        'coupons':coupons,'pending_orders_count':_pending_count(),'is_admin':_is_admin(request.user)})


# ════════════════════════════════════════════════════════
# REVIEWS  (staff + admin)
# ════════════════════════════════════════════════════════
@admin_required
def reviews_view(request):
    reviews = Review.objects.select_related('product','user').order_by('-created_at')
    if request.GET.get('filter')=='pending': reviews=reviews.filter(is_approved=False)
    if request.method=='POST':
        action=request.POST.get('action'); review=get_object_or_404(Review,id=request.POST.get('review_id'))
        if action=='approve': review.is_approved=True; review.save(); messages.success(request,'Approved.')
        elif action=='reject': review.is_approved=False; review.save(); messages.success(request,'Rejected.')
        elif action=='delete': review.delete(); messages.success(request,'Deleted.')
        return redirect('dashboard:reviews')
    return render(request,'dashboard/reviews.html',{
        'reviews':Paginator(reviews,20).get_page(request.GET.get('page',1)),
        'pending_count':Review.objects.filter(is_approved=False).count(),
        'pending_orders_count':_pending_count(),'is_admin':_is_admin(request.user)})


# ════════════════════════════════════════════════════════
# INVENTORY  (staff + admin)
# ════════════════════════════════════════════════════════
@admin_required
def inventory_view(request):
    if request.method=='POST' and request.POST.get('action')=='update_stock':
        prod=get_object_or_404(Product,id=request.POST.get('product_id'))
        prod.stock=int(request.POST.get('stock',prod.stock) or 0); prod.save(update_fields=['stock'])
        messages.success(request,f'Stock updated → {prod.stock}')
        return redirect('dashboard:inventory')
    products = Product.objects.select_related('category').order_by('stock')
    return render(request,'dashboard/inventory.html',{
        'out_of_stock':products.filter(stock=0,is_active=True),
        'low_stock':products.filter(stock__lte=10,stock__gt=0,is_active=True),
        'in_stock':products.filter(stock__gt=10,is_active=True)[:30],
        'pending_orders_count':_pending_count(),'is_admin':_is_admin(request.user)})


# ════════════════════════════════════════════════════════
# SALES REPORT  (admin only)
# ════════════════════════════════════════════════════════
@superadmin_required
def sales_report_view(request):
    period=request.GET.get('period','30'); date_from=request.GET.get('date_from',''); date_to=request.GET.get('date_to','')
    if date_from and date_to:
        try:
            start=make_aware(datetime.strptime(date_from,'%Y-%m-%d'))
            end=make_aware(datetime.strptime(date_to,'%Y-%m-%d'))+timedelta(days=1)
            orders=Order.objects.filter(payment_status='paid',created_at__gte=start,created_at__lt=end)
        except: orders=Order.objects.filter(payment_status='paid')
    else:
        orders=Order.objects.filter(payment_status='paid',created_at__gte=timezone.now()-timedelta(days=int(period)))
    total_revenue=orders.aggregate(t=Sum('total_amount'))['t'] or 0
    total_orders=orders.count(); avg_val=total_revenue/total_orders if total_orders else 0
    category_sales=list(OrderItem.objects.filter(order__in=orders).values('product__category__name')
        .annotate(revenue=Sum('unit_price'),count=Count('id')).order_by('-revenue')[:10])
    monthly_trend=list(orders.annotate(month=TruncMonth('created_at')).values('month')
        .annotate(revenue=Sum('total_amount'),count=Count('id')).order_by('month'))
    if request.GET.get('export')=='excel': return _export_sales_excel(orders,date_from or f'Last {period} days',date_to)
    return render(request,'dashboard/sales_report.html',{
        'period':period,'date_from':date_from,'date_to':date_to,
        'total_revenue':total_revenue,'total_orders':total_orders,'avg_order_value':avg_val,
        'category_sales':category_sales,'monthly_trend':monthly_trend,
        'pending_orders_count':_pending_count(),'is_admin':_is_admin(request.user)})


# ════════════════════════════════════════════════════════
# SITE SETTINGS  (admin only)
# ════════════════════════════════════════════════════════
@superadmin_required
def site_settings_view(request):
    site = SiteSettings.get_settings()
    if request.method=='POST':
        for f in ['site_name','site_tagline','support_email','support_phone','support_whatsapp',
                  'address','gstin','instagram_url','facebook_url','twitter_url','youtube_url',
                  'meta_title','meta_description','footer_text','about_text','maintenance_msg']:
            setattr(site,f,request.POST.get(f,'') or getattr(site,f,''))
        site.maintenance_mode='maintenance_mode' in request.POST
        if 'site_logo' in request.FILES: site.site_logo=request.FILES['site_logo']
        site.save(); messages.success(request,'✅ Settings saved!')
        return redirect('dashboard:site_settings')
    return render(request,'dashboard/site_settings.html',{
        'site':site,'pending_orders_count':_pending_count(),'is_admin':_is_admin(request.user)})


# ════════════════════════════════════════════════════════
# OFFER BANNERS  (admin only) — with IMAGE upload
# ════════════════════════════════════════════════════════
@superadmin_required
def banners_view(request):
    if request.method=='POST':
        action=request.POST.get('action')
        if action=='create':
            banner = OfferBanner(
                title=request.POST.get('title',''),
                subtitle=request.POST.get('subtitle',''),
                badge_text=request.POST.get('badge_text',''),
                banner_type=request.POST.get('banner_type','top_strip'),
                background_color=request.POST.get('background_color','#2874f0'),
                text_color=request.POST.get('text_color','#ffffff'),
                button_text=request.POST.get('button_text','Shop Now'),
                button_url=request.POST.get('button_url','/products/'),
                button_color=request.POST.get('button_color','#fb641b'),
                is_active='is_active' in request.POST,
                order=int(request.POST.get('order',0) or 0),
            )
            if 'banner_image' in request.FILES:
                banner.image = request.FILES['banner_image']
            banner.save()
            messages.success(request,'✅ Banner created!')
        elif action=='toggle':
            b=get_object_or_404(OfferBanner,id=request.POST.get('banner_id'))
            b.is_active=not b.is_active; b.save()
        elif action=='delete':
            get_object_or_404(OfferBanner,id=request.POST.get('banner_id')).delete()
            messages.success(request,'Banner deleted.')
        return redirect('dashboard:banners')
    return render(request,'dashboard/banners.html',{
        'banners':OfferBanner.objects.all(),
        'banner_types':OfferBanner.BANNER_TYPES,
        'pending_orders_count':_pending_count(),'is_admin':_is_admin(request.user)})


# ════════════════════════════════════════════════════════
# EXCEL EXPORTS
# ════════════════════════════════════════════════════════
def _xlsx_response(filename):
    resp=HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    resp['Content-Disposition']=f'attachment; filename="{filename}_{timezone.now().strftime("%Y%m%d_%H%M")}.xlsx"'
    return resp

def _style_header(ws,cols):
    import openpyxl
    from openpyxl.styles import Font,PatternFill,Alignment
    for i,h in enumerate(cols,1):
        c=ws.cell(row=1,column=i,value=h)
        c.font=Font(bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='2874F0')
        c.alignment=Alignment(horizontal='center'); ws.row_dimensions[1].height=20

def _auto_width(ws):
    for col in ws.columns:
        mx=max((len(str(c.value or '')) for c in col),default=10)
        ws.column_dimensions[col[0].column_letter].width=min(mx+4,35)

def _export_orders_excel(orders):
    import openpyxl
    wb=openpyxl.Workbook(); ws=wb.active; ws.title='Orders'
    cols=['Order #','Date','Customer','Email','Phone','Items','Subtotal','Discount','Shipping','Tax','Total','Payment','Status','City','State']
    _style_header(ws,cols)
    for r,o in enumerate(orders,2):
        for c,v in enumerate([o.order_number,o.created_at.strftime('%Y-%m-%d %H:%M'),o.shipping_name,
            o.shipping_email,o.shipping_phone,o.items_count,float(o.subtotal),float(o.discount_amount),
            float(o.shipping_amount),float(o.tax_amount),float(o.total_amount),
            o.get_payment_method_display(),o.get_status_display(),o.shipping_city,o.shipping_state],1):
            ws.cell(r,c,v)
    _auto_width(ws); resp=_xlsx_response('orders'); wb.save(resp); return resp

def _export_customers_excel(users):
    import openpyxl
    wb=openpyxl.Workbook(); ws=wb.active; ws.title='Customers'
    cols=['Name','Email','Phone','Orders','Total Spent (₹)','Joined','Verified','Active']
    _style_header(ws,cols)
    for r,u in enumerate(users,2):
        for c,v in enumerate([u.get_full_name(),u.email,u.phone or '',u.order_count or 0,
            float(u.total_spent or 0),u.date_joined.strftime('%Y-%m-%d'),
            'Yes' if u.is_verified else 'No','Yes' if u.is_active else 'No'],1): ws.cell(r,c,v)
    _auto_width(ws); resp=_xlsx_response('customers'); wb.save(resp); return resp

def _export_products_excel(products):
    import openpyxl
    wb=openpyxl.Workbook(); ws=wb.active; ws.title='Products'
    cols=['Name','SKU','Category','Price','Compare Price','Stock','Sales','Status','Featured']
    _style_header(ws,cols)
    for r,p in enumerate(products,2):
        for c,v in enumerate([p.name,p.sku,p.category.name if p.category else '',float(p.price),
            float(p.compare_price) if p.compare_price else '',p.stock,p.sales_count,p.status,
            'Yes' if p.is_featured else 'No'],1): ws.cell(r,c,v)
    _auto_width(ws); resp=_xlsx_response('products'); wb.save(resp); return resp

def _export_sales_excel(orders,label,date_to):
    import openpyxl
    from openpyxl.styles import Font
    wb=openpyxl.Workbook(); ws=wb.active; ws.title='Sales'
    cols=['Order #','Date','Customer','Items','Total','Payment','City','State']
    _style_header(ws,cols)
    total=0
    for r,o in enumerate(orders,2):
        for c,v in enumerate([o.order_number,o.created_at.strftime('%Y-%m-%d'),o.shipping_name,
            o.items_count,float(o.total_amount),o.get_payment_method_display(),
            o.shipping_city,o.shipping_state],1): ws.cell(r,c,v)
        total+=float(o.total_amount)
    last=orders.count()+2
    ws.cell(last,4,'GRAND TOTAL').font=Font(bold=True); ws.cell(last,5,total).font=Font(bold=True)
    _auto_width(ws); resp=_xlsx_response('sales_report'); wb.save(resp); return resp


# ════════════════════════════════════════════════════════
# PRINT DELIVERY LABELS  (admin only)
# ════════════════════════════════════════════════════════
@superadmin_required
def print_labels_view(request):
    orders = Order.objects.order_by("-created_at")
    status    = request.GET.get("status", "")
    date_from = request.GET.get("date_from", "")
    date_to   = request.GET.get("date_to", "")
    if status:
        orders = orders.filter(status=status)
    if date_from:
        try: orders = orders.filter(created_at__date__gte=date_from)
        except: pass
    if date_to:
        try: orders = orders.filter(created_at__date__lte=date_to)
        except: pass
    orders = orders[:200]  # max 200 labels at once
    return render(request, "dashboard/print_labels.html", {
        "orders": orders,
        "pending_orders_count": _pending_count(),
        "is_admin": _is_admin(request.user),
    })


# ════════════════════════════════════════════════════════
# USER GUIDE  (admin only)
# ════════════════════════════════════════════════════════
@superadmin_required
def user_guide_view(request):
    return render(request, 'dashboard/user_guide.html', {
        'pending_orders_count': _pending_count(),
        'is_admin': _is_admin(request.user),
    })
