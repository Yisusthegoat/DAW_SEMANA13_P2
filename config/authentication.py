from datetime import timedelta
from django.conf import settings
from django.utils import timezone
from django.db import transaction
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.serializers import AuthTokenSerializer
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers


class ExpiringTokenAuthentication(TokenAuthentication):
    def authenticate_credentials(self, key):
        user, token = super().authenticate_credentials(key)
        if token.created + timedelta(seconds=settings.TOKEN_TTL_SECONDS) <= timezone.now():
            raise AuthenticationFailed('Token expirado. Solicite uno nuevo con sus credenciales.')
        return user, token


class TokenSchema(OpenApiAuthenticationExtension):
    target_class = 'config.authentication.ExpiringTokenAuthentication'
    name = 'tokenAuth'

    def get_security_definition(self, auto_schema):
        return {'type': 'apiKey', 'in': 'header', 'name': 'Authorization',
                'description': 'Ingrese: Token <token>. Expira en 24 horas por defecto.'}


