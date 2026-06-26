"""
Products Views - Home, List, Detail, Search, Category, Review
"""
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import models
from django.db.models import Q, Avg, Count, Min, Max, F
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.conf import settings

from .models import Product, Category, Review, Brand, Coupon
from .forms import ReviewForm, ProductSearchForm


def home_view(request):
    featured_products = Product.objects.filter(
        is_active=True, status='active', is_featured=True
    ).prefetch_related('images')[:8]

    new_arrivals = Product.objects.filter(
        is_active=True, status='active', is_new_arrival=True
    ).prefetch_related('images').order_by('-created_at')[:8]

    bestsellers = Product.objects.filter(
        is_active=True, status='active', is_bestseller=True
    ).prefetch_related('images')[:8]

    categories = Category.objects.filter(
        is_active=True, parent__isnull=True
    ).prefetch_related('children')[:8]

    brands = Brand.objects.filter(
        is_active=True, products__is_active=True, products__status='active'
    ).distinct()[:14]

    return render(request, 'products/home.html', {
        'featured_products': featured_products,
        'new_arrivals': new_arrivals,
        'bestsellers': bestsellers,
        'categories': categories,
        'brands': brands,
    })


def product_list_view(request):
    products = Product.objects.filter(
        is_active=True, status='active'
    ).prefetch_related('images')

    category_slug = request.GET.get('category')
    brand_slug    = request.GET.get('brand')
    min_price     = request.GET.get('min_price')
    max_price     = request.GET.get('max_price')
    sort_by       = request.GET.get('sort', '-created_at')
    search_query  = request.GET.get('q', '')
    in_stock      = request.GET.get('in_stock')
    on_sale       = request.GET.get('on_sale')

    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(tags__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )

    category = None
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug, is_active=True)
        child_ids = list(category.children.values_list('id', flat=True))
        products = products.filter(category__in=[category.id] + child_ids)

    if brand_slug:
        products = products.filter(brand__slug=brand_slug)

    if min_price:
        try:
            products = products.filter(price__gte=float(min_price))
        except ValueError:
            pass

    if max_price:
        try:
            products = products.filter(price__lte=float(max_price))
        except ValueError:
            pass

    if in_stock:
        products = products.filter(stock__gt=0)

    if on_sale:
        products = products.filter(
            compare_price__isnull=False,
            compare_price__gt=F('price')
        )

    sort_options = {
        '-created_at': '-created_at',
        'price_asc':   'price',
        'price_desc':  '-price',
        'name_asc':    'name',
        'popular':     '-sales_count',
        'rating':      '-views_count',
    }
    products = products.order_by(sort_options.get(sort_by, '-created_at'))

    price_range = products.aggregate(min=Min('price'), max=Max('price'))
    brands      = Brand.objects.filter(is_active=True, products__in=products).distinct()
    categories  = Category.objects.filter(is_active=True, parent__isnull=True)

    paginator     = Paginator(products, settings.PRODUCTS_PER_PAGE)
    page          = request.GET.get('page', 1)
    products_page = paginator.get_page(page)

    return render(request, 'products/list.html', {
        'products':     products_page,
        'category':     category,
        'categories':   categories,
        'brands':       brands,
        'price_range':  price_range,
        'sort_by':      sort_by,
        'search_query': search_query,
        'total_count':  paginator.count,
    })


def category_view(request, slug):
    category = get_object_or_404(Category, slug=slug, is_active=True)
    # Inject the category slug into GET so product_list_view can pick it up
    get_copy = request.GET.copy()
    get_copy['category'] = slug
    request.GET = get_copy
    return product_list_view(request)


def product_detail_view(request, slug):
    product = get_object_or_404(
        Product.objects.prefetch_related(
            'images', 'variants__attributes', 'reviews__user'
        ),
        slug=slug, is_active=True, status='active'
    )

    Product.objects.filter(pk=product.pk).update(views_count=F('views_count') + 1)

    in_wishlist  = False
    user_review  = None
    if request.user.is_authenticated:
        try:
            in_wishlist = product.wishlistitem_set.filter(
                wishlist__user=request.user
            ).exists()
            user_review = Review.objects.filter(
                product=product, user=request.user
            ).first()
        except Exception:
            pass

    reviews            = product.reviews.filter(is_approved=True).order_by('-created_at')
    rating_distribution = reviews.values('rating').annotate(count=Count('rating'))

    related = Product.objects.filter(
        category=product.category, is_active=True, status='active'
    ).exclude(pk=product.pk).prefetch_related('images')[:4]

    return render(request, 'products/detail.html', {
        'product':             product,
        'reviews':             reviews,
        'rating_distribution': rating_distribution,
        'related_products':    related,
        'in_wishlist':         in_wishlist,
        'user_review':         user_review,
        'review_form':         ReviewForm(),
    })


@login_required
@require_POST
def add_review_view(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)

    if Review.objects.filter(product=product, user=request.user).exists():
        messages.warning(request, 'You have already reviewed this product.')
        return redirect('products:detail', slug=product.slug)

    form = ReviewForm(request.POST)
    if form.is_valid():
        review = form.save(commit=False)
        review.product = product
        review.user    = request.user

        from orders.models import OrderItem
        review.is_verified_purchase = OrderItem.objects.filter(
            order__user=request.user,
            product=product,
            order__payment_status='paid'
        ).exists()
        review.is_approved = True
        review.save()
        messages.success(request, 'Thank you for your review!')
    else:
        messages.error(request, 'Invalid review submission.')

    return redirect('products:detail', slug=product.slug)


def search_view(request):
    query    = request.GET.get('q', '').strip()
    products = Product.objects.none()

    if query:
        products = Product.objects.filter(
            is_active=True, status='active'
        ).filter(
            Q(name__icontains=query) |
            Q(tags__icontains=query) |
            Q(category__name__icontains=query) |
            Q(brand__name__icontains=query)
        ).prefetch_related('images')

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        results = [{
            'id':    str(p.id),
            'name':  p.name,
            'price': str(p.price),
            'image': p.main_image.image.url if p.main_image else '',
            'url':   p.get_absolute_url(),
        } for p in products[:8]]
        return JsonResponse({'results': results})

    paginator     = Paginator(products, settings.PRODUCTS_PER_PAGE)
    page          = request.GET.get('page', 1)
    products_page = paginator.get_page(page)

    return render(request, 'products/search.html', {
        'query':       query,
        'products':    products_page,
        'total_count': paginator.count,
    })


def custom_404(request, exception):
    return render(request, 'errors/404.html', status=404)


def custom_500(request):
    return render(request, 'errors/500.html', status=500)


# ── Coupon validation (used from cart page via AJAX) ──────────────────────────
def validate_coupon_view(request):
    """AJAX endpoint to validate a coupon code against the current cart."""
    if request.method != 'POST':
        from django.http import JsonResponse
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    code = request.POST.get('code', '').strip().upper()
    from cart.models import Cart

    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
    else:
        if not request.session.session_key:
            request.session.create()
        cart, _ = Cart.objects.get_or_create(
            session_key=request.session.session_key, user__isnull=True
        )

    try:
        coupon = Coupon.objects.get(code=code)
    except Coupon.DoesNotExist:
        from django.http import JsonResponse
        return JsonResponse({'error': 'Invalid coupon code.'})

    from django.http import JsonResponse
    if not coupon.is_valid:
        return JsonResponse({'error': 'This coupon is expired or inactive.'})
    if cart.subtotal < coupon.minimum_order_amount:
        return JsonResponse({
            'error': f'Minimum order amount ₹{coupon.minimum_order_amount} required.'
        })

    cart.coupon = coupon
    cart.save()
    return JsonResponse({
        'success': True,
        'discount': str(cart.discount_amount),
        'message': f'Coupon applied! You save ₹{cart.discount_amount:.2f}'
    })
