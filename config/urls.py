# from django.conf import settings
# from django.conf.urls.static import static
# from django.contrib import admin
# from django.urls import include, path

# from django_api_admin.sites import site

# urlpatterns = [
#     # path('admin/', admin.site.urls),
#     # path('api_admin/', api_site.urls),
#     path('site_admin/', site.urls),
#     path('', include('shop.urls')),
#     path("_allauth/", include("allauth.headless.urls")),
# ]


# if getattr(settings, 'USE_API_ADMIN', False):
#     from django_api_admin.sites import site
#     urlpatterns.append(path('admin/', site.urls))
# else:
#     urlpatterns.append(path('admin/', admin.site.urls))

# if settings.DEBUG:
#     urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)


from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from shop.sitemaps import sitemaps

urlpatterns = [
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='sitemap'),
    path('', include('shop.urls')),
    path("_allauth/", include("allauth.headless.urls")),
    path('admin/', admin.site.urls),   # стандартная админка
]
if getattr(settings, 'USE_API_ADMIN', False):
    from django_api_admin.sites import site
    urlpatterns.append(path('api-admin/', site.urls))

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
