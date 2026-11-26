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
from rest_framework.views import APIView
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers


class LoginThrottle(AnonRateThrottle):
    scope = 'login'


class TokenView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [LoginThrottle]

    @extend_schema(tags=['Autenticación'], request=AuthTokenSerializer,
        responses=inline_serializer('TokenResponse', fields={
            'token': serializers.CharField(), 'expires_at': serializers.DateTimeField()}))
    @transaction.atomic
    def post(self, request):
        serializer = AuthTokenSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        type(user).objects.select_for_update().get(pk=user.pk)
        token, _ = Token.objects.get_or_create(user=user)
        if token.created + timedelta(seconds=settings.TOKEN_TTL_SECONDS) <= timezone.now():
            token.delete()
            token = Token.objects.create(user=user)
        return Response({'token': token.key,
                         'expires_at': token.created + timedelta(seconds=settings.TOKEN_TTL_SECONDS)})
