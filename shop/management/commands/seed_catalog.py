from decimal import Decimal

from django.core.management.base import BaseCommand

from shop.models import Category, Collection, Product


class Command(BaseCommand):
    help = 'Создаёт тестовые данные каталога для магазина МЯТА.'

    def handle(self, *args, **options):
        self.stdout.write('Создание тестовых данных каталога...')

        bouquets, _ = Category.objects.update_or_create(
            slug='bukety',
            defaults={
                'name': 'Букеты',
                'description': 'Готовые букеты для подарков, свиданий и праздников.',
                'is_active': True,
                'sort_order': 1,
                'seo_title': 'Букеты цветов — МЯТА',
                'seo_description': 'Купить букеты цветов с доставкой в магазине МЯТА.',
            }
        )

        single_flowers, _ = Category.objects.update_or_create(
            slug='tsvety-poshtuchno',
            defaults={
                'name': 'Цветы поштучно',
                'description': 'Розы, пионы, тюльпаны и другие цветы поштучно.',
                'is_active': True,
                'sort_order': 2,
                'seo_title': 'Цветы поштучно — МЯТА',
                'seo_description': 'Купить цветы поштучно в магазине МЯТА.',
            }
        )

        compositions, _ = Category.objects.update_or_create(
            slug='kompozitsii',
            defaults={
                'name': 'Композиции',
                'description': 'Цветочные композиции в коробках, корзинах и вазах.',
                'is_active': True,
                'sort_order': 3,
                'seo_title': 'Цветочные композиции — МЯТА',
                'seo_description': 'Купить цветочные композиции с доставкой.',
            }
        )

        gifts, _ = Category.objects.update_or_create(
            slug='podarki',
            defaults={
                'name': 'Подарки',
                'description': 'Дополнительные подарки к букетам.',
                'is_active': True,
                'sort_order': 4,
                'seo_title': 'Подарки к букетам — МЯТА',
                'seo_description': 'Открытки, подарки и дополнения к букетам.',
            }
        )

        classic, _ = Collection.objects.update_or_create(
            slug='myatya-classic',
            defaults={
                'name': 'МЯТА Classic',
                'description': 'Классическая линейка букетов магазина МЯТА.',
                'is_active': True,
                'sort_order': 1,
            }
        )

        premium, _ = Collection.objects.update_or_create(
            slug='premium',
            defaults={
                'name': 'Premium',
                'description': 'Премиальные букеты и композиции.',
                'is_active': True,
                'sort_order': 2,
            }
        )

        seasonal, _ = Collection.objects.update_or_create(
            slug='seasonal',
            defaults={
                'name': 'Сезонная коллекция',
                'description': 'Сезонные цветы и временные предложения.',
                'is_active': True,
                'sort_order': 3,
            }
        )

        products = [
            {
                'name': 'Букет Нежность',
                'slug': 'buket-nezhnost',
                'sku': 'MNT-BQT-001',
                'description': 'Нежный букет в светлых оттенках для подарка.',
                'price': Decimal('3500.00'),
                'old_price': Decimal('3900.00'),
                'category': bouquets,
                'collection': classic,
                'product_type': Product.PRODUCT_TYPE_BOUQUET,
                'availability_type': Product.AVAILABILITY_IN_STOCK,
                'is_permanent': True,
                'stock': 5,
                'low_stock_threshold': 3,
                'lead_time_days': None,
            },
            {
                'name': 'Букет Premium Love',
                'slug': 'buket-premium-love',
                'sku': 'MNT-BQT-002',
                'description': 'Премиальный букет для особого случая.',
                'price': Decimal('7200.00'),
                'old_price': None,
                'category': bouquets,
                'collection': premium,
                'product_type': Product.PRODUCT_TYPE_BOUQUET,
                'availability_type': Product.AVAILABILITY_IN_STOCK,
                'is_permanent': True,
                'stock': 2,
                'low_stock_threshold': 2,
                'lead_time_days': None,
            },
            {
                'name': 'Роза красная 60 см',
                'slug': 'roza-krasnaya-60',
                'sku': 'MNT-FLR-001',
                'description': 'Классическая красная роза высотой 60 см.',
                'price': Decimal('250.00'),
                'old_price': None,
                'category': single_flowers,
                'collection': classic,
                'product_type': Product.PRODUCT_TYPE_SINGLE_FLOWER,
                'availability_type': Product.AVAILABILITY_IN_STOCK,
                'is_permanent': True,
                'stock': 120,
                'low_stock_threshold': 20,
                'lead_time_days': None,
            },
            {
                'name': 'Композиция МЯТА Box',
                'slug': 'kompozitsiya-myatya-box',
                'sku': 'MNT-CMP-001',
                'description': 'Цветочная композиция в фирменной коробке.',
                'price': Decimal('4800.00'),
                'old_price': None,
                'category': compositions,
                'collection': premium,
                'product_type': Product.PRODUCT_TYPE_COMPOSITION,
                'availability_type': Product.AVAILABILITY_PREORDER,
                'is_permanent': True,
                'stock': 0,
                'low_stock_threshold': 1,
                'lead_time_days': 1,
            },
            {
                'name': 'Весенний сезонный букет',
                'slug': 'vesenniy-sezonnyy-buket',
                'sku': 'MNT-SEA-001',
                'description': 'Сезонный букет из весенних цветов.',
                'price': Decimal('4200.00'),
                'old_price': None,
                'category': bouquets,
                'collection': seasonal,
                'product_type': Product.PRODUCT_TYPE_BOUQUET,
                'availability_type': Product.AVAILABILITY_SEASONAL,
                'is_permanent': False,
                'stock': 8,
                'low_stock_threshold': 3,
                'lead_time_days': None,
            },
            {
                'name': 'Открытка к букету',
                'slug': 'otkrytka-k-buketu',
                'sku': 'MNT-GFT-001',
                'description': 'Мини-открытка с текстом поздравления.',
                'price': Decimal('150.00'),
                'old_price': None,
                'category': gifts,
                'collection': None,
                'product_type': Product.PRODUCT_TYPE_GIFT,
                'availability_type': Product.AVAILABILITY_IN_STOCK,
                'is_permanent': True,
                'stock': 50,
                'low_stock_threshold': 10,
                'lead_time_days': None,
            },
        ]

        for item in products:
            product, created = Product.objects.update_or_create(
                slug=item['slug'],
                defaults={
                    **item,
                    'available': True,
                    'seo_title': f'{item["name"]} — купить в МЯТА',
                    'seo_description': (
                        f'{item["description"].rstrip(".")}. '
                        f'Цена {item["price"]:.2f} ₽, доставка по Белореченску '
                        f'и фото букета перед отправкой.'
                    ),
                }
            )

            status = 'создан' if created else 'обновлён'
            self.stdout.write(f'Товар "{product.name}" {status}.')

        self.stdout.write(self.style.SUCCESS('Тестовые данные успешно добавлены.'))