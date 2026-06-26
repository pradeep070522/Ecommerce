"""
Management command to generate placeholder images for any products
that don't already have an image. Safe to re-run anytime.

Usage: python manage.py add_product_images
"""
from django.core.management.base import BaseCommand
from django.utils.text import slugify


class Command(BaseCommand):
    help = 'Generate placeholder images for products that have no image yet'

    def handle(self, *args, **options):
        from products.models import Product, ProductImage
        from products.image_utils import generate_product_image

        products = Product.objects.filter(is_active=True)
        count = 0
        for i, product in enumerate(products):
            if product.images.exists():
                continue
            category_name = product.category.name if product.category else 'default'
            img_content = generate_product_image(product.name, category_name, seed_variant=i)
            filename = f'{slugify(product.name)}.jpg'
            product_image = ProductImage(product=product, is_primary=True, alt_text=product.name)
            product_image.image.save(filename, img_content, save=True)
            count += 1
            self.stdout.write(f'  🖼️  Image added: {product.name}')

        if count == 0:
            self.stdout.write(self.style.SUCCESS('✅ All products already have images.'))
        else:
            self.stdout.write(self.style.SUCCESS(f'\n✅ Added images to {count} product(s).'))
