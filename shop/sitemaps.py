from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Product


class StaticViewSitemap(Sitemap):
    changefreq = 'monthly'

    def items(self):
        return [
            'shop:home',
            'shop:product_list',
            'shop:how_to_order',
            'shop:delivery',
            'shop:payment',
            'shop:contacts',
            'shop:about',
        ]

    def location(self, item):
        return reverse(item)

    def priority(self, item):
        if item == 'shop:home':
            return 1.0
        if item == 'shop:product_list':
            return 0.9
        return 0.6


class ProductSitemap(Sitemap):
    changefreq = 'weekly'
    priority = 0.8

    def items(self):
        return (
            Product.objects
            .filter(available=True)
            .exclude(availability_type=Product.AVAILABILITY_HIDDEN)
            .order_by('-updated_at')
        )

    def lastmod(self, product):
        return product.updated_at


sitemaps = {
    'pages': StaticViewSitemap,
    'products': ProductSitemap,
}
