"""REST API-админка на базе django-api-admin.

Этот модуль создаёт отдельный APIAdminSite для управления моделями
через REST API. Стандартная Django-админка (/admin/) продолжает
работать параллельно.
"""

from multiprocessing import AuthenticationError

from django_api_admin.sites import APIAdminSite


class MintAPIAdminSite(APIAdminSite):
    """Кастомный API-сайт админки МЯТА."""

    name = 'mint_api_admin'
    site_header = 'МЯТА API'
    site_title = 'МЯТА API Admin'



class AdminSite(APIAdminSite):
    def get_authentication_classes(self):
        from allauth.headless.contrib.rest_framework.authentication import XSessionTokenAuthentication

        return [XSessionTokenAuthentication, AuthenticationError.SessionAuthentication]
    
api_site = MintAPIAdminSite(name='api_admin')

api_site = AdminSite()


# Создаём экземпляр сайта


# Регистрируем модели для прототипа
# api_site.register(Category)
