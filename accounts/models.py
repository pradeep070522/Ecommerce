"""
Accounts Models - Custom User, Profile, Address, Wishlist
"""
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
import uuid


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError(_('Email is required'))
        email = self.normalize_email(email)
        extra_fields.setdefault('is_active', True)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_verified', True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    ROLE_CHOICES = [
        ('customer', 'Customer'),
        ('staff', 'Staff'),
        ('admin', 'Admin'),
    ]
    id           = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email        = models.EmailField(_('email address'), unique=True)
    first_name   = models.CharField(_('first name'), max_length=150)
    last_name    = models.CharField(_('last name'), max_length=150, blank=True)
    phone        = models.CharField(max_length=15, blank=True, unique=True, null=True)
    role         = models.CharField(max_length=20, choices=ROLE_CHOICES, default='customer')
    is_staff     = models.BooleanField(default=False)
    is_active    = models.BooleanField(default=True)
    is_verified  = models.BooleanField(default=False)
    date_joined  = models.DateTimeField(default=timezone.now)
    last_login   = models.DateTimeField(null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD  = 'email'
    REQUIRED_FIELDS = ['first_name']

    class Meta:
        verbose_name        = _('user')
        verbose_name_plural = _('users')
        ordering            = ['-date_joined']

    def __str__(self):
        return f"{self.get_full_name()} <{self.email}>"

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip() or self.email

    def get_short_name(self):
        return self.first_name

    @property
    def is_admin(self):
        return self.role == 'admin' or self.is_superuser


class UserProfile(models.Model):
    GENDER_CHOICES = [('M','Male'),('F','Female'),('O','Other'),('N','Prefer not to say')]
    user                  = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    avatar                = models.ImageField(upload_to='avatars/', null=True, blank=True)
    bio                   = models.TextField(max_length=500, blank=True)
    gender                = models.CharField(max_length=1, choices=GENDER_CHOICES, blank=True)
    date_of_birth         = models.DateField(null=True, blank=True)
    newsletter_subscribed = models.BooleanField(default=False)
    created_at            = models.DateTimeField(auto_now_add=True)
    updated_at            = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile of {self.user.get_full_name()}"

    @property
    def avatar_url(self):
        return self.avatar.url if self.avatar else '/static/images/default-avatar.png'


class Address(models.Model):
    ADDRESS_TYPES = [('home','Home'),('work','Work'),('other','Other')]
    id            = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user          = models.ForeignKey(User, on_delete=models.CASCADE, related_name='addresses')
    address_type  = models.CharField(max_length=10, choices=ADDRESS_TYPES, default='home')
    full_name     = models.CharField(max_length=200)
    phone         = models.CharField(max_length=15)
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True)
    city          = models.CharField(max_length=100)
    state         = models.CharField(max_length=100)
    postal_code   = models.CharField(max_length=10)
    country       = models.CharField(max_length=100, default='India')
    is_default    = models.BooleanField(default=False)
    created_at    = models.DateTimeField(auto_now_add=True)
    updated_at    = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'Addresses'
        ordering = ['-is_default', '-created_at']

    def __str__(self):
        return f"{self.full_name}, {self.city}, {self.state}"

    def save(self, *args, **kwargs):
        if self.is_default:
            Address.objects.filter(user=self.user, is_default=True).update(is_default=False)
        super().save(*args, **kwargs)

    def get_full_address(self):
        parts = [self.address_line1]
        if self.address_line2:
            parts.append(self.address_line2)
        parts.extend([self.city, self.state, self.postal_code, self.country])
        return ', '.join(parts)


class Wishlist(models.Model):
    user       = models.OneToOneField(User, on_delete=models.CASCADE, related_name='wishlist')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Wishlist of {self.user.get_full_name()}"


class WishlistItem(models.Model):
    wishlist = models.ForeignKey(Wishlist, on_delete=models.CASCADE, related_name='items')
    product  = models.ForeignKey('products.Product', on_delete=models.CASCADE)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('wishlist', 'product')
        ordering        = ['-added_at']

    def __str__(self):
        return f"{self.product.name} in {self.wishlist}"


class OTPVerification(models.Model):
    PURPOSE_CHOICES = [
        ('email_verify',   'Email Verification'),
        ('password_reset', 'Password Reset'),
        ('phone_verify',   'Phone Verification'),
        ('phone_login',    'Phone Login OTP'),
    ]
    user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='otps')
    otp        = models.CharField(max_length=6)
    purpose    = models.CharField(max_length=20, choices=PURPOSE_CHOICES)
    is_used    = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"OTP for {self.user.email} - {self.purpose}"

    @property
    def is_expired(self):
        return timezone.now() > self.expires_at

    @property
    def is_valid(self):
        return not self.is_used and not self.is_expired
