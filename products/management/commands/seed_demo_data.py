"""
Management command to seed demo data for Shop With Me.
Usage: python manage.py seed_demo_data
       python manage.py seed_demo_data --clear
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.utils.text import slugify
from decimal import Decimal
import random

User = get_user_model()


class Command(BaseCommand):
    help = 'Seed demo data: admin user, categories, 60+ products with images, coupons'

    def add_arguments(self, parser):
        parser.add_argument('--clear', action='store_true', help='Clear existing data first')

    def handle(self, *args, **options):
        if options['clear']:
            self.clear_data()

        self.create_superuser()
        self.create_categories()
        self.create_brands()
        self.create_products()
        self.create_coupons()
        self.stdout.write(self.style.SUCCESS('\n✅ Demo data seeded successfully!\n'))
        self.stdout.write('  👤 Admin: admin@shopverse.com / admin123\n')
        self.stdout.write('  🛍️  60+ products with images, categories, and coupons created\n')

    def clear_data(self):
        from products.models import Product, Category, Brand, Coupon
        Product.objects.all().delete()
        Category.objects.all().delete()
        Brand.objects.all().delete()
        Coupon.objects.all().delete()
        self.stdout.write('  🗑️  Cleared existing data')

    def create_superuser(self):
        if not User.objects.filter(email='admin@shopverse.com').exists():
            User.objects.create_superuser(
                email='admin@shopverse.com',
                password='admin123',
                first_name='Admin',
                last_name='ShopVerse',
                role='admin',
            )
            self.stdout.write('  ✅ Superuser created: admin@shopverse.com / admin123')
        else:
            self.stdout.write('  ℹ️  Superuser already exists')

    def create_categories(self):
        from products.models import Category
        categories_data = [
            {'name': 'Electronics', 'description': 'Gadgets, phones, laptops and more'},
            {'name': 'Fashion', 'description': 'Clothing, shoes and accessories'},
            {'name': 'Home & Living', 'description': 'Furniture, decor and kitchen'},
            {'name': 'Sports & Fitness', 'description': 'Equipment, apparel and supplements'},
            {'name': 'Books', 'description': 'Fiction, non-fiction, textbooks'},
            {'name': 'Beauty & Personal Care', 'description': 'Skincare, makeup and grooming'},
            {'name': 'Toys & Kids', 'description': 'Toys, games and baby products'},
            {'name': 'Grocery', 'description': 'Daily essentials and packaged food'},
        ]
        self.categories = {}
        for data in categories_data:
            cat, created = Category.objects.get_or_create(
                name=data['name'],
                defaults={'description': data['description'], 'is_active': True}
            )
            self.categories[data['name']] = cat
            if created:
                self.stdout.write(f'  ✅ Category: {cat.name}')

        sub_data = [
            ('Electronics', 'Smartphones'),
            ('Electronics', 'Laptops'),
            ('Electronics', 'Accessories'),
            ('Fashion', 'Men'),
            ('Fashion', 'Women'),
            ('Fashion', 'Kids'),
        ]
        for parent_name, child_name in sub_data:
            parent = self.categories.get(parent_name)
            if parent:
                Category.objects.get_or_create(
                    name=child_name,
                    defaults={'parent': parent, 'is_active': True}
                )

    def create_brands(self):
        from products.models import Brand
        brands = [
            'Apple', 'Samsung', 'Nike', 'Adidas', 'Sony', 'Dell', 'Puma', "Levi's",
            'OnePlus', 'boAt', 'HP', 'Lenovo', 'Philips', 'Prestige', 'H&M',
            'Zara', 'Penguin Books', 'Mamaearth', "L'Oreal", 'Hot Wheels',
        ]
        self.brands = {}
        for name in brands:
            brand, _ = Brand.objects.get_or_create(name=name, defaults={'is_active': True})
            self.brands[name] = brand

    def create_products(self):
        from products.models import Product, ProductImage
        from products.image_utils import generate_product_image

        products_data = [
            # ── Electronics (14) ──────────────────────────────────────
            {'name': 'iPhone 15 Pro Max', 'category': 'Electronics', 'brand': 'Apple',
             'price': Decimal('134900'), 'compare_price': Decimal('149900'), 'stock': 45,
             'description': 'The most powerful iPhone ever with A17 Pro chip, titanium design, and ProRes video recording.',
             'short_description': 'A17 Pro chip. Titanium. 48MP camera.',
             'is_featured': True, 'is_new_arrival': True, 'status': 'active', 'tags': 'apple,iphone,smartphone,5g'},
            {'name': 'Samsung Galaxy S24 Ultra', 'category': 'Electronics', 'brand': 'Samsung',
             'price': Decimal('124999'), 'compare_price': Decimal('134999'), 'stock': 30,
             'description': 'Galaxy AI unleashed. With an integrated S Pen and 200MP camera.',
             'short_description': '200MP Camera. Galaxy AI. S Pen included.',
             'is_featured': True, 'is_bestseller': True, 'status': 'active', 'tags': 'samsung,galaxy,android,5g'},
            {'name': 'OnePlus 12', 'category': 'Electronics', 'brand': 'OnePlus',
             'price': Decimal('64999'), 'compare_price': Decimal('69999'), 'stock': 55,
             'description': 'Snapdragon 8 Gen 3, Hasselblad camera system, 100W SuperVOOC charging.',
             'short_description': 'Snapdragon 8 Gen 3. 100W fast charging.',
             'is_new_arrival': True, 'status': 'active', 'tags': 'oneplus,smartphone,android'},
            {'name': 'Sony WH-1000XM5 Headphones', 'category': 'Electronics', 'brand': 'Sony',
             'price': Decimal('29990'), 'compare_price': Decimal('34990'), 'stock': 60,
             'description': 'Industry-leading noise cancelling with exceptional sound quality. 30-hour battery life.',
             'short_description': 'Industry-leading noise cancellation. 30hr battery.',
             'is_featured': True, 'is_bestseller': True, 'status': 'active', 'tags': 'sony,headphones,wireless'},
            {'name': 'boAt Airdopes 141', 'category': 'Electronics', 'brand': 'boAt',
             'price': Decimal('1299'), 'compare_price': Decimal('2990'), 'stock': 250,
             'description': 'True wireless earbuds with 42H playback and ENx technology for clear calls.',
             'short_description': '42H playback. ENx tech. IPX4 rated.',
             'is_bestseller': True, 'status': 'active', 'tags': 'boat,earbuds,wireless,audio'},
            {'name': 'MacBook Pro 14" M3', 'category': 'Electronics', 'brand': 'Apple',
             'price': Decimal('199900'), 'compare_price': Decimal('219900'), 'stock': 20,
             'description': 'Supercharged by M3 Pro or M3 Max chip. Up to 22 hours battery.',
             'short_description': 'M3 chip. 14-inch Liquid Retina XDR. 22hr battery.',
             'is_featured': True, 'status': 'active', 'tags': 'apple,macbook,laptop,m3'},
            {'name': 'Dell XPS 15 (2024)', 'category': 'Electronics', 'brand': 'Dell',
             'price': Decimal('149990'), 'compare_price': Decimal('169990'), 'stock': 15,
             'description': 'Intel Core Ultra 9, OLED touch display, RTX 4070, 32GB RAM.',
             'short_description': 'Intel Ultra 9. 4K OLED. RTX 4070.',
             'is_new_arrival': True, 'status': 'active', 'tags': 'dell,laptop,xps,gaming'},
            {'name': 'HP Pavilion 15', 'category': 'Electronics', 'brand': 'HP',
             'price': Decimal('54990'), 'compare_price': Decimal('64990'), 'stock': 40,
             'description': 'AMD Ryzen 7, 16GB RAM, 512GB SSD. Perfect for work and entertainment.',
             'short_description': 'Ryzen 7. 16GB RAM. 512GB SSD.',
             'status': 'active', 'tags': 'hp,laptop,ryzen'},
            {'name': 'Lenovo IdeaPad Slim 5', 'category': 'Electronics', 'brand': 'Lenovo',
             'price': Decimal('59990'), 'compare_price': Decimal('67990'), 'stock': 35,
             'description': 'Intel Core i5 13th Gen, 16GB RAM, thin and light design for everyday productivity.',
             'short_description': 'Intel i5 13th Gen. Thin & light.',
             'status': 'active', 'tags': 'lenovo,laptop,ideapad'},
            {'name': 'Apple Watch Series 9', 'category': 'Electronics', 'brand': 'Apple',
             'price': Decimal('41900'), 'compare_price': Decimal('45900'), 'stock': 50,
             'description': 'The most advanced Apple Watch with the new S9 chip and double tap gesture.',
             'short_description': 'S9 chip. Double tap. Always-on display.',
             'is_featured': True, 'status': 'active', 'tags': 'apple,watch,wearable'},
            {'name': 'Samsung Galaxy Tab S9', 'category': 'Electronics', 'brand': 'Samsung',
             'price': Decimal('72999'), 'compare_price': Decimal('79999'), 'stock': 25,
             'description': 'AMOLED display, S Pen included, IP68 water resistance.',
             'short_description': 'AMOLED. S Pen included. IP68.',
             'is_new_arrival': True, 'status': 'active', 'tags': 'samsung,tablet,tab'},
            {'name': 'Sony PlayStation 5', 'category': 'Electronics', 'brand': 'Sony',
             'price': Decimal('54990'), 'compare_price': Decimal('59990'), 'stock': 18,
             'description': 'Lightning-fast loading, deeper immersion with haptic feedback and 3D Audio.',
             'short_description': 'Ultra-fast SSD. Haptic feedback. 4K gaming.',
             'is_bestseller': True, 'status': 'active', 'tags': 'sony,playstation,gaming,console'},
            {'name': 'JBL Flip 6 Speaker', 'category': 'Electronics', 'brand': 'Sony',
             'price': Decimal('9999'), 'compare_price': Decimal('12999'), 'stock': 80,
             'description': 'Portable waterproof Bluetooth speaker with powerful JBL Pro Sound.',
             'short_description': 'Waterproof. 12hr playtime. Pro Sound.',
             'status': 'active', 'tags': 'jbl,speaker,bluetooth,portable'},
            {'name': 'Logitech MX Master 3S Mouse', 'category': 'Electronics', 'brand': 'Dell',
             'price': Decimal('8995'), 'compare_price': Decimal('9995'), 'stock': 70,
             'description': 'Ultra-precise 8K DPI sensor, quiet clicks, ergonomic design for all-day comfort.',
             'short_description': '8K DPI. Quiet clicks. Ergonomic.',
             'status': 'active', 'tags': 'logitech,mouse,accessory'},

            # ── Fashion (12) ──────────────────────────────────────────
            {'name': 'Nike Air Max 270', 'category': 'Fashion', 'brand': 'Nike',
             'price': Decimal('8995'), 'compare_price': Decimal('11995'), 'stock': 120,
             'description': "The Nike Air Max 270 features Nike's biggest heel Air unit yet for an ultra-soft ride.",
             'short_description': 'Max Air cushioning. Lightweight design.',
             'is_featured': True, 'is_bestseller': True, 'has_variants': True, 'status': 'active', 'tags': 'nike,shoes,sneakers'},
            {'name': 'Adidas Ultraboost 23', 'category': 'Fashion', 'brand': 'Adidas',
             'price': Decimal('15999'), 'compare_price': Decimal('19999'), 'stock': 85,
             'description': 'Energy-returning BOOST midsole for a responsive run. Primeknit+ upper.',
             'short_description': 'BOOST cushioning. Primeknit+ upper.',
             'is_new_arrival': True, 'has_variants': True, 'status': 'active', 'tags': 'adidas,running,shoes'},
            {'name': "Levi's 501 Original Jeans", 'category': 'Fashion', 'brand': "Levi's",
             'price': Decimal('3999'), 'compare_price': Decimal('4999'), 'stock': 200,
             'description': 'The original blue jean since 1873. Straight fit with button fly.',
             'short_description': 'Original straight fit. 100% cotton denim.',
             'is_bestseller': True, 'has_variants': True, 'status': 'active', 'tags': 'levis,jeans,denim'},
            {'name': 'Puma RS-X Sneakers', 'category': 'Fashion', 'brand': 'Puma',
             'price': Decimal('7499'), 'compare_price': Decimal('9999'), 'stock': 95,
             'description': 'Bold retro-running silhouette with bold color blocking and chunky sole.',
             'short_description': 'Retro-running design. Chunky sole.',
             'status': 'active', 'tags': 'puma,sneakers,shoes'},
            {'name': 'H&M Cotton Hoodie', 'category': 'Fashion', 'brand': 'H&M',
             'price': Decimal('1799'), 'compare_price': Decimal('2499'), 'stock': 180,
             'description': 'Soft brushed-inside cotton blend hoodie with kangaroo pocket.',
             'short_description': 'Cotton blend. Kangaroo pocket. Unisex.',
             'is_new_arrival': True, 'has_variants': True, 'status': 'active', 'tags': 'hm,hoodie,casual'},
            {'name': 'Zara Slim Fit Blazer', 'category': 'Fashion', 'brand': 'Zara',
             'price': Decimal('5990'), 'compare_price': Decimal('7990'), 'stock': 60,
             'description': 'Tailored slim-fit blazer in premium wool blend, perfect for formal occasions.',
             'short_description': 'Slim fit. Wool blend. Formal wear.',
             'status': 'active', 'tags': 'zara,blazer,formal'},
            {'name': 'Nike Dri-FIT T-Shirt', 'category': 'Fashion', 'brand': 'Nike',
             'price': Decimal('1495'), 'compare_price': Decimal('1995'), 'stock': 220,
             'description': 'Sweat-wicking Dri-FIT fabric keeps you dry and comfortable during workouts.',
             'short_description': 'Dri-FIT fabric. Sweat-wicking.',
             'has_variants': True, 'status': 'active', 'tags': 'nike,tshirt,sportswear'},
            {'name': 'Adidas Track Jacket', 'category': 'Fashion', 'brand': 'Adidas',
             'price': Decimal('4499'), 'compare_price': Decimal('5999'), 'stock': 75,
             'description': 'Classic three-stripe track jacket made from recycled polyester.',
             'short_description': 'Three stripes. Recycled polyester.',
             'is_new_arrival': True, 'status': 'active', 'tags': 'adidas,jacket,track'},
            {'name': "Levi's Denim Jacket", 'category': 'Fashion', 'brand': "Levi's",
             'price': Decimal('5499'), 'compare_price': Decimal('6999'), 'stock': 65,
             'description': 'Timeless trucker jacket in classic blue denim wash.',
             'short_description': 'Trucker fit. Classic blue wash.',
             'status': 'active', 'tags': 'levis,jacket,denim'},
            {'name': 'Puma Running Shorts', 'category': 'Fashion', 'brand': 'Puma',
             'price': Decimal('1299'), 'compare_price': Decimal('1799'), 'stock': 150,
             'description': 'Lightweight breathable shorts with built-in liner for running comfort.',
             'short_description': 'Lightweight. Breathable. Built-in liner.',
             'status': 'active', 'tags': 'puma,shorts,running'},
            {'name': 'H&M Summer Dress', 'category': 'Fashion', 'brand': 'H&M',
             'price': Decimal('2299'), 'compare_price': Decimal('2999'), 'stock': 110,
             'description': 'Flowy floral print dress, perfect for summer days and casual outings.',
             'short_description': 'Floral print. Flowy fit. Summer wear.',
             'is_new_arrival': True, 'has_variants': True, 'status': 'active', 'tags': 'hm,dress,summer'},
            {'name': 'Zara Leather Belt', 'category': 'Fashion', 'brand': 'Zara',
             'price': Decimal('1990'), 'compare_price': Decimal('2490'), 'stock': 140,
             'description': 'Genuine leather belt with classic metal buckle, versatile for any outfit.',
             'short_description': 'Genuine leather. Metal buckle.',
             'status': 'active', 'tags': 'zara,belt,accessory'},

            # ── Home & Living (8) ──────────────────────────────────────
            {'name': 'Dyson V15 Detect Vacuum', 'category': 'Home & Living', 'brand': 'Philips',
             'price': Decimal('52900'), 'compare_price': Decimal('64900'), 'stock': 35,
             'description': 'Detects, captures and counts microscopic dust. 60 min run time.',
             'short_description': 'Laser dust detection. 60 min cordless.',
             'is_featured': True, 'status': 'active', 'tags': 'dyson,vacuum,home'},
            {'name': 'Instant Pot Duo 7-in-1', 'category': 'Home & Living', 'brand': 'Prestige',
             'price': Decimal('8999'), 'compare_price': Decimal('11999'), 'stock': 90,
             'description': '7-in-1 multi-use programmable pressure cooker. 6 quart capacity.',
             'short_description': '7-in-1 multi-cooker. 6 quart. Easy clean.',
             'is_bestseller': True, 'status': 'active', 'tags': 'instant pot,kitchen,cooking'},
            {'name': 'Philips Air Fryer HD9252', 'category': 'Home & Living', 'brand': 'Philips',
             'price': Decimal('7995'), 'compare_price': Decimal('9995'), 'stock': 100,
             'description': 'Rapid Air technology for healthy fried food with up to 90% less fat.',
             'short_description': 'Rapid Air tech. 90% less fat. 4.1L.',
             'is_bestseller': True, 'status': 'active', 'tags': 'philips,airfryer,kitchen'},
            {'name': 'Prestige Induction Cooktop', 'category': 'Home & Living', 'brand': 'Prestige',
             'price': Decimal('2599'), 'compare_price': Decimal('3299'), 'stock': 130,
             'description': 'Energy efficient induction cooktop with 8 preset cooking menus.',
             'short_description': '8 preset menus. Energy efficient.',
             'status': 'active', 'tags': 'prestige,cooktop,induction'},
            {'name': 'Philips LED Smart Bulb (4-Pack)', 'category': 'Home & Living', 'brand': 'Philips',
             'price': Decimal('1499'), 'compare_price': Decimal('1999'), 'stock': 200,
             'description': '16 million colors, voice control compatible, app-controlled smart lighting.',
             'short_description': '16M colors. Voice control. Smart app.',
             'is_new_arrival': True, 'status': 'active', 'tags': 'philips,smart bulb,lighting'},
            {'name': 'Memory Foam Mattress (Queen)', 'category': 'Home & Living', 'brand': 'Prestige',
             'price': Decimal('14999'), 'compare_price': Decimal('19999'), 'stock': 40,
             'description': 'Orthopedic memory foam mattress with pressure-relieving comfort layers.',
             'short_description': 'Orthopedic. Pressure-relieving. Queen size.',
             'status': 'active', 'tags': 'mattress,bedroom,furniture'},
            {'name': 'Cotton Bedsheet Set (King)', 'category': 'Home & Living', 'brand': 'H&M',
             'price': Decimal('1899'), 'compare_price': Decimal('2599'), 'stock': 150,
             'description': '100% cotton bedsheet set with 2 pillow covers, breathable and soft.',
             'short_description': '100% cotton. King size. 2 pillow covers.',
             'has_variants': True, 'status': 'active', 'tags': 'bedsheet,cotton,home'},
            {'name': 'Non-Stick Cookware Set (5pc)', 'category': 'Home & Living', 'brand': 'Prestige',
             'price': Decimal('3499'), 'compare_price': Decimal('4999'), 'stock': 85,
             'description': 'Durable non-stick cookware set including pans and pots for everyday cooking.',
             'short_description': '5-piece set. Non-stick. Durable.',
             'is_bestseller': True, 'status': 'active', 'tags': 'cookware,kitchen,nonstick'},

            # ── Sports & Fitness (6) ────────────────────────────────────
            {'name': 'Adidas Yoga Mat', 'category': 'Sports & Fitness', 'brand': 'Adidas',
             'price': Decimal('1999'), 'compare_price': Decimal('2799'), 'stock': 160,
             'description': 'Premium 6mm thick yoga mat with non-slip surface for stability and comfort.',
             'short_description': '6mm thick. Non-slip. Eco-friendly.',
             'status': 'active', 'tags': 'adidas,yoga,fitness'},
            {'name': 'Adjustable Dumbbell Set (20kg)', 'category': 'Sports & Fitness', 'brand': 'Adidas',
             'price': Decimal('5999'), 'compare_price': Decimal('7999'), 'stock': 55,
             'description': 'Space-saving adjustable dumbbells, quickly change weight from 2.5kg to 20kg.',
             'short_description': 'Adjustable 2.5-20kg. Space-saving.',
             'is_bestseller': True, 'status': 'active', 'tags': 'dumbbell,gym,fitness'},
            {'name': 'Nike Resistance Bands Set', 'category': 'Sports & Fitness', 'brand': 'Nike',
             'price': Decimal('999'), 'compare_price': Decimal('1499'), 'stock': 200,
             'description': 'Set of 5 resistance bands with varying tension levels for full-body workouts.',
             'short_description': '5 bands. Varying tension. Full-body.',
             'is_new_arrival': True, 'status': 'active', 'tags': 'nike,resistance band,fitness'},
            {'name': 'Puma Football', 'category': 'Sports & Fitness', 'brand': 'Puma',
             'price': Decimal('1499'), 'compare_price': Decimal('1999'), 'stock': 90,
             'description': 'FIFA quality match football with thermally bonded outer shell.',
             'short_description': 'FIFA quality. Thermally bonded shell.',
             'status': 'active', 'tags': 'puma,football,sports'},
            {'name': 'boAt Fitness Smartwatch', 'category': 'Sports & Fitness', 'brand': 'boAt',
             'price': Decimal('2499'), 'compare_price': Decimal('3999'), 'stock': 120,
             'description': 'Track heart rate, SpO2, sleep and 100+ sports modes with 7-day battery.',
             'short_description': 'Heart rate. SpO2. 100+ sports modes.',
             'is_bestseller': True, 'status': 'active', 'tags': 'boat,smartwatch,fitness'},
            {'name': 'Adidas Gym Bag', 'category': 'Sports & Fitness', 'brand': 'Adidas',
             'price': Decimal('1799'), 'compare_price': Decimal('2299'), 'stock': 100,
             'description': 'Spacious gym duffel bag with separate shoe compartment and water bottle pocket.',
             'short_description': 'Spacious. Shoe compartment. Durable.',
             'status': 'active', 'tags': 'adidas,gym bag,sports'},

            # ── Books (6) ───────────────────────────────────────────────
            {'name': 'Atomic Habits by James Clear', 'category': 'Books', 'brand': 'Penguin Books',
             'price': Decimal('499'), 'compare_price': Decimal('699'), 'stock': 500,
             'description': 'The definitive guide to building good habits and breaking bad ones.',
             'short_description': '#1 New York Times bestseller.',
             'is_bestseller': True, 'is_new_arrival': True, 'status': 'active', 'tags': 'books,self-help,habits'},
            {'name': 'Rich Dad Poor Dad', 'category': 'Books', 'brand': 'Penguin Books',
             'price': Decimal('399'), 'compare_price': Decimal('599'), 'stock': 350,
             'description': "What the rich teach their kids about money that the poor and middle class do not.",
             'short_description': 'Personal finance classic. 40M+ copies sold.',
             'is_bestseller': True, 'status': 'active', 'tags': 'books,finance,bestseller'},
            {'name': 'The Psychology of Money', 'category': 'Books', 'brand': 'Penguin Books',
             'price': Decimal('349'), 'compare_price': Decimal('499'), 'stock': 300,
             'description': 'Timeless lessons on wealth, greed, and happiness by Morgan Housel.',
             'short_description': 'Timeless lessons on wealth & happiness.',
             'is_new_arrival': True, 'status': 'active', 'tags': 'books,finance,psychology'},
            {'name': 'Sapiens by Yuval Noah Harari', 'category': 'Books', 'brand': 'Penguin Books',
             'price': Decimal('599'), 'compare_price': Decimal('799'), 'stock': 250,
             'description': 'A brief history of humankind, exploring how Homo sapiens came to dominate.',
             'short_description': 'Brief history of humankind.',
             'is_bestseller': True, 'status': 'active', 'tags': 'books,history,nonfiction'},
            {'name': "Harry Potter Boxset (1-7)", 'category': 'Books', 'brand': 'Penguin Books',
             'price': Decimal('2999'), 'compare_price': Decimal('3999'), 'stock': 80,
             'description': 'Complete 7-book collection of the beloved Harry Potter series.',
             'short_description': 'Complete 7-book collector set.',
             'is_featured': True, 'status': 'active', 'tags': 'books,fiction,harry potter'},
            {'name': 'Ikigai: The Japanese Secret', 'category': 'Books', 'brand': 'Penguin Books',
             'price': Decimal('349'), 'compare_price': Decimal('450'), 'stock': 220,
             'description': 'Discover your reason for being — the Japanese secret to a long and happy life.',
             'short_description': 'The Japanese secret to a long, happy life.',
             'status': 'active', 'tags': 'books,self-help,lifestyle'},

            # ── Beauty & Personal Care (6) ─────────────────────────────
            {'name': 'The Ordinary Niacinamide 10% Serum', 'category': 'Beauty & Personal Care', 'brand': "L'Oreal",
             'price': Decimal('1499'), 'compare_price': Decimal('1999'), 'stock': 300,
             'description': 'High-strength vitamin and mineral blemish formula. Reduces blemishes and pores.',
             'short_description': '10% Niacinamide + 1% Zinc.',
             'is_featured': True, 'is_new_arrival': True, 'status': 'active', 'tags': 'skincare,serum,niacinamide'},
            {'name': 'Mamaearth Vitamin C Face Wash', 'category': 'Beauty & Personal Care', 'brand': 'Mamaearth',
             'price': Decimal('299'), 'compare_price': Decimal('399'), 'stock': 400,
             'description': 'Brightening face wash with vitamin C and turmeric for glowing skin.',
             'short_description': 'Vitamin C + Turmeric. Glowing skin.',
             'is_bestseller': True, 'status': 'active', 'tags': 'mamaearth,facewash,skincare'},
            {'name': "L'Oreal Paris Shampoo 650ml", 'category': 'Beauty & Personal Care', 'brand': "L'Oreal",
             'price': Decimal('599'), 'compare_price': Decimal('799'), 'stock': 280,
             'description': 'Total repair shampoo for damaged hair with keratin and ceramide.',
             'short_description': 'Total repair. Keratin & ceramide.',
             'status': 'active', 'tags': 'loreal,shampoo,haircare'},
            {'name': 'Mamaearth Onion Hair Oil', 'category': 'Beauty & Personal Care', 'brand': 'Mamaearth',
             'price': Decimal('399'), 'compare_price': Decimal('549'), 'stock': 320,
             'description': 'Reduces hair fall with onion and redensyl, promotes hair growth naturally.',
             'short_description': 'Reduces hair fall. Onion + redensyl.',
             'is_bestseller': True, 'status': 'active', 'tags': 'mamaearth,hair oil,haircare'},
            {'name': "L'Oreal Revitalift Cream", 'category': 'Beauty & Personal Care', 'brand': "L'Oreal",
             'price': Decimal('899'), 'compare_price': Decimal('1199'), 'stock': 180,
             'description': 'Anti-aging face cream with hyaluronic acid for plump, youthful skin.',
             'short_description': 'Anti-aging. Hyaluronic acid.',
             'is_new_arrival': True, 'status': 'active', 'tags': 'loreal,cream,skincare'},
            {'name': 'Mamaearth Sunscreen SPF 50', 'category': 'Beauty & Personal Care', 'brand': 'Mamaearth',
             'price': Decimal('349'), 'compare_price': Decimal('499'), 'stock': 350,
             'description': 'Broad spectrum SPF 50 sunscreen, lightweight, non-greasy formula.',
             'short_description': 'SPF 50. Lightweight. Non-greasy.',
             'is_bestseller': True, 'status': 'active', 'tags': 'mamaearth,sunscreen,skincare'},

            # ── Toys & Kids (4) ─────────────────────────────────────────
            {'name': 'Hot Wheels 20-Car Gift Pack', 'category': 'Toys & Kids', 'brand': 'Hot Wheels',
             'price': Decimal('1499'), 'compare_price': Decimal('1999'), 'stock': 140,
             'description': 'Collection of 20 die-cast Hot Wheels cars, perfect gift for kids who love cars.',
             'short_description': '20 die-cast cars. Collector pack.',
             'is_bestseller': True, 'status': 'active', 'tags': 'hotwheels,toys,cars'},
            {'name': 'Building Blocks Set (500pc)', 'category': 'Toys & Kids', 'brand': 'Hot Wheels',
             'price': Decimal('1999'), 'compare_price': Decimal('2799'), 'stock': 100,
             'description': '500-piece creative building blocks set, compatible with major brands.',
             'short_description': '500 pieces. Creative building.',
             'is_new_arrival': True, 'status': 'active', 'tags': 'blocks,toys,kids'},
            {'name': 'Remote Control Racing Car', 'category': 'Toys & Kids', 'brand': 'Hot Wheels',
             'price': Decimal('2499'), 'compare_price': Decimal('3499'), 'stock': 70,
             'description': 'High-speed RC car with rechargeable battery and full directional control.',
             'short_description': 'High-speed. Rechargeable. Full control.',
             'status': 'active', 'tags': 'rc car,toys,remote control'},
            {'name': 'Soft Plush Teddy Bear (3ft)', 'category': 'Toys & Kids', 'brand': 'Hot Wheels',
             'price': Decimal('1299'), 'compare_price': Decimal('1799'), 'stock': 110,
             'description': 'Extra-large soft plush teddy bear, perfect cuddly companion for kids.',
             'short_description': '3 feet tall. Extra soft. Huggable.',
             'is_bestseller': True, 'status': 'active', 'tags': 'teddy,plush,toys'},

            # ── Grocery (4) ─────────────────────────────────────────────
            {'name': 'Organic Basmati Rice (5kg)', 'category': 'Grocery', 'brand': 'Prestige',
             'price': Decimal('599'), 'compare_price': Decimal('749'), 'stock': 300,
             'description': 'Premium long-grain organic basmati rice, aged for authentic aroma and taste.',
             'short_description': 'Premium long-grain. Organic. 5kg pack.',
             'status': 'active', 'tags': 'rice,organic,grocery'},
            {'name': 'Cold-Pressed Coconut Oil (1L)', 'category': 'Grocery', 'brand': 'Mamaearth',
             'price': Decimal('449'), 'compare_price': Decimal('599'), 'stock': 250,
             'description': '100% pure cold-pressed coconut oil for cooking and skincare.',
             'short_description': '100% pure. Cold-pressed. 1L bottle.',
             'is_bestseller': True, 'status': 'active', 'tags': 'coconut oil,organic,grocery'},
            {'name': 'Mixed Dry Fruits Pack (1kg)', 'category': 'Grocery', 'brand': 'Prestige',
             'price': Decimal('899'), 'compare_price': Decimal('1199'), 'stock': 180,
             'description': 'Premium mix of almonds, cashews, raisins and pistachios.',
             'short_description': 'Premium mix. Almonds, cashews & more.',
             'is_new_arrival': True, 'status': 'active', 'tags': 'dry fruits,healthy,grocery'},
            {'name': 'Organic Honey (500g)', 'category': 'Grocery', 'brand': 'Mamaearth',
             'price': Decimal('349'), 'compare_price': Decimal('449'), 'stock': 220,
             'description': 'Pure raw organic honey, unprocessed and naturally sourced.',
             'short_description': 'Pure raw honey. Unprocessed. 500g.',
             'status': 'active', 'tags': 'honey,organic,grocery'},
        ]

        created_count = 0
        existing_count = 0
        for i, data in enumerate(products_data):
            category_name = data.pop('category')
            brand_name = data.pop('brand', None)
            cat = self.categories.get(category_name)
            brand = self.brands.get(brand_name) if brand_name else None

            product, created = Product.objects.get_or_create(
                name=data['name'],
                defaults={**data, 'category': cat, 'brand': brand}
            )

            if created:
                created_count += 1
                self.stdout.write(f'  ✅ Product: {product.name}')
            else:
                existing_count += 1

            # Attach a generated image if the product has none yet
            if not product.images.exists():
                img_content = generate_product_image(product.name, category_name, seed_variant=i)
                filename = f'{slugify(product.name)}.jpg'
                product_image = ProductImage(product=product, is_primary=True, alt_text=product.name)
                product_image.image.save(filename, img_content, save=True)

        self.stdout.write(self.style.SUCCESS(
            f'\n  📦 Products: {created_count} created, {existing_count} already existed, '
            f'{len(products_data)} total'
        ))

    def create_coupons(self):
        from products.models import Coupon
        coupons_data = [
            {
                'code': 'WELCOME10',
                'discount_type': 'percentage',
                'discount_value': Decimal('10'),
                'minimum_order_amount': Decimal('500'),
                'valid_from': timezone.now(),
                'valid_until': timezone.now() + timezone.timedelta(days=365),
            },
            {
                'code': 'SAVE200',
                'discount_type': 'fixed',
                'discount_value': Decimal('200'),
                'minimum_order_amount': Decimal('1500'),
                'valid_from': timezone.now(),
                'valid_until': timezone.now() + timezone.timedelta(days=180),
            },
            {
                'code': 'FREESHIP',
                'discount_type': 'free_shipping',
                'discount_value': Decimal('0'),
                'minimum_order_amount': Decimal('300'),
                'valid_from': timezone.now(),
                'valid_until': timezone.now() + timezone.timedelta(days=90),
            },
        ]
        for data in coupons_data:
            coupon, created = Coupon.objects.get_or_create(
                code=data['code'], defaults=data
            )
            if created:
                self.stdout.write(f'  ✅ Coupon: {coupon.code}')
