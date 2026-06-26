"""
API Serializers
"""
from rest_framework import serializers
from django.contrib.auth import get_user_model
from products.models import Product, Category, ProductImage, Review, ProductVariant
from orders.models import Order, OrderItem
from accounts.models import Address

User = get_user_model()


class CategorySerializer(serializers.ModelSerializer):
    product_count = serializers.ReadOnlyField()

    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'description', 'image', 'product_count']


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ['id', 'image', 'alt_text', 'is_primary', 'order']


class ProductVariantSerializer(serializers.ModelSerializer):
    effective_price = serializers.ReadOnlyField()
    is_in_stock = serializers.ReadOnlyField()

    class Meta:
        model = ProductVariant
        fields = ['id', 'sku', 'price', 'effective_price', 'stock', 'is_in_stock', 'image']


class ReviewSerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = ['id', 'rating', 'title', 'body', 'user_name', 'is_verified_purchase',
                  'helpful_count', 'created_at']

    def get_user_name(self, obj):
        return obj.user.get_full_name()


class ProductListSerializer(serializers.ModelSerializer):
    main_image_url = serializers.SerializerMethodField()
    average_rating = serializers.ReadOnlyField()
    review_count = serializers.ReadOnlyField()
    discount_percentage = serializers.ReadOnlyField()
    is_on_sale = serializers.ReadOnlyField()
    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = Product
        fields = ['id', 'name', 'slug', 'price', 'compare_price', 'discount_percentage',
                  'is_on_sale', 'main_image_url', 'average_rating', 'review_count',
                  'category_name', 'is_in_stock', 'is_featured', 'is_new_arrival']

    def get_main_image_url(self, obj):
        img = obj.main_image
        if img:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(img.image.url)
            return img.image.url
        return None


class ProductDetailSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    reviews = ReviewSerializer(many=True, read_only=True, source='approved_reviews')
    average_rating = serializers.ReadOnlyField()
    review_count = serializers.ReadOnlyField()
    discount_percentage = serializers.ReadOnlyField()
    category = CategorySerializer(read_only=True)

    class Meta:
        model = Product
        fields = ['id', 'name', 'slug', 'sku', 'description', 'short_description',
                  'price', 'compare_price', 'discount_percentage', 'tax_rate',
                  'stock', 'is_in_stock', 'is_low_stock', 'weight',
                  'category', 'images', 'variants', 'reviews',
                  'average_rating', 'review_count', 'is_featured',
                  'is_bestseller', 'is_new_arrival', 'tag_list', 'created_at']


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'phone', 'date_joined']
        read_only_fields = ['id', 'email', 'date_joined']


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['email', 'first_name', 'last_name', 'phone', 'password', 'password2']

    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError("Passwords don't match.")
        return data

    def create(self, validated_data):
        validated_data.pop('password2')
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = ['id', 'address_type', 'full_name', 'phone', 'address_line1',
                  'address_line2', 'city', 'state', 'postal_code', 'country', 'is_default']


class OrderItemSerializer(serializers.ModelSerializer):
    total_price = serializers.ReadOnlyField()

    class Meta:
        model = OrderItem
        fields = ['id', 'product_name', 'product_sku', 'variant_name',
                  'quantity', 'unit_price', 'total_price']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    payment_status_display = serializers.CharField(source='get_payment_status_display', read_only=True)
    items_count = serializers.ReadOnlyField()

    class Meta:
        model = Order
        fields = ['id', 'order_number', 'status', 'status_display', 'payment_status',
                  'payment_status_display', 'payment_method', 'subtotal', 'discount_amount',
                  'shipping_amount', 'tax_amount', 'total_amount',
                  'shipping_name', 'shipping_address', 'shipping_city', 'shipping_state',
                  'shipping_postal_code', 'shipping_country', 'tracking_number',
                  'items', 'items_count', 'notes', 'created_at']
        read_only_fields = ['order_number', 'status', 'payment_status']
