from django.contrib.auth import get_user_model
from rest_framework import serializers
from .models import Autor, Categoria, Libro, Perfil, Prestamo, Reserva, SolicitudAdquisicion
from .services import crear_prestamo


class AutorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Autor
        fields = ['id', 'nombre', 'nacionalidad', 'biografia']


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ['id', 'nombre', 'slug']


class LibroSerializer(serializers.ModelSerializer):
    url = serializers.HyperlinkedIdentityField(view_name='biblioteca:libro-detail')
    autor = AutorSerializer(read_only=True)
    autor_id = serializers.PrimaryKeyRelatedField(queryset=Autor.objects.all(), source='autor', write_only=True)
    categoria = CategoriaSerializer(read_only=True)
    categoria_id = serializers.PrimaryKeyRelatedField(queryset=Categoria.objects.all(), source='categoria', write_only=True)
    disponible = serializers.BooleanField(read_only=True)

    class Meta:
        model = Libro
        fields = ['id', 'url', 'isbn', 'titulo', 'autor', 'autor_id', 'editorial', 'anio', 'categoria',
                  'categoria_id', 'stock', 'estante', 'piso', 'disponible']

    def validate_isbn(self, value):
        if len(value) not in [10, 13] or not value.isdigit():
            raise serializers.ValidationError('Use ISBN de 10 o 13 dígitos.')
        return value


class PrestamoSerializer(serializers.ModelSerializer):
    estado = serializers.CharField(read_only=True)
    dias_restantes = serializers.IntegerField(read_only=True)
    multa = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = Prestamo
        fields = ['id', 'usuario', 'libro', 'fecha_prestamo', 'fecha_devolucion', 'devuelto_el', 'estado', 'dias_restantes', 'multa']
        read_only_fields = ['devuelto_el']

    def create(self, validated_data):
        return crear_prestamo(**validated_data)


class PublicPerfilSerializer(serializers.ModelSerializer):
    nombre = serializers.CharField(source='usuario.get_full_name', read_only=True)

    class Meta:
        model = Perfil
        fields = ['nombre', 'tipo', 'carrera']


class PrivatePerfilSerializer(PublicPerfilSerializer):
    id = serializers.IntegerField(source='usuario_id', read_only=True)
    email = serializers.EmailField(source='usuario.email', read_only=True)
    historial = PrestamoSerializer(source='usuario.prestamos', many=True, read_only=True)
    prestamos_activos = serializers.SerializerMethodField()

    def get_prestamos_activos(self, obj) -> int:
        return sum(p.devuelto_el is None for p in obj.usuario.prestamos.all())

    class Meta(PublicPerfilSerializer.Meta):
        fields = ['id', 'nombre', 'tipo', 'carrera', 'email', 'telefono', 'historial', 'prestamos_activos']


class ReservaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reserva
        fields = ['id', 'usuario', 'libro', 'fecha']
        read_only_fields = ['usuario', 'fecha']
        validators = []

    def validate_libro(self, value):
        if Reserva.objects.filter(usuario=self.context['request'].user, libro=value).exists():
            raise serializers.ValidationError('Ya reservó este libro.')
        return value


class SolicitudSerializer(serializers.ModelSerializer):
    class Meta:
        model = SolicitudAdquisicion
        fields = ['id', 'usuario', 'titulo', 'justificacion', 'fecha']
        read_only_fields = ['usuario', 'fecha']
