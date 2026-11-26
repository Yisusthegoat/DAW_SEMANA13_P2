"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView
from .views import home, api_root
from .token_views import TokenView

urlpatterns = [
    path('', home, name='home'),
    path('biblioteca/', home, {'caso': 'biblioteca'}, name='panel-biblioteca'),
    path('ecommerce/', home, {'caso': 'ecommerce'}, name='panel-ecommerce'),
    path('admin/', admin.site.urls),
    path('api/', api_root, name='api-root'),
    path('api/token/', TokenView.as_view(), name='token'),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
    path('api/', include('biblioteca.urls')),
    path('api/', include('ecommerce.urls')),
    path('api-auth/', include('rest_framework.urls')),
]

admin.site.site_header = 'UNCP · Práctica Grupal Semana 13'
admin.site.site_title = 'Biblioteca y TecnoMarket'
admin.site.index_title = 'Administración de ambos casos'
