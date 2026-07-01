"""REST API-админка на базе django-api-admin.

Этот модуль создаёт отдельный APIAdminSite для управления моделями
через REST API. Стандартная Django-админка (/admin/) продолжает
работать параллельно.
"""

from django_api_admin.sites import APIAdminSite

from .models import Category


class MintAPIAdminSite(APIAdminSite):
    """Кастомный API-сайт админки МЯТА."""

    name = 'mint_api_admin'
    site_header = 'МЯТА API'
    site_title = 'МЯТА API Admin'


# Создаём экземпляр сайта
api_site = MintAPIAdminSite(name='api_admin')

# Регистрируем модели для прототипа
api_site.register(Category)
