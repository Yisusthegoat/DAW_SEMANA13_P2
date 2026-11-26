from datetime import timedelta
from decimal import Decimal
from rest_framework import serializers
from .models import Categoria, Producto, ImagenProducto, Vendedor, Carrito, ItemCarrito, Orden, DetalleOrden, Resena, Cupon
from drf_spectacular.utils import extend_schema_serializer


@extend_schema_serializer(component_name='CategoriaProducto')
class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ['id', 'nombre', 'slug', 'descripcion', 'imagen']


class VendedorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vendedor
        fields = ['id', 'nombre', 'activo']


class ImagenSerializer(serializers.ModelSerializer):
    class Meta:
        model = ImagenProducto
        fields = ['url', 'descripcion']


class ProductoSerializer(serializers.ModelSerializer):
    url = serializers.HyperlinkedIdentityField(view_name='ecommerce:producto-detail')
    categoria = CategoriaSerializer(read_only=True)
    categoria_id = serializers.PrimaryKeyRelatedField(queryset=Categoria.objects.all(), source='categoria', write_only=True)
    vendedor = serializers.HyperlinkedRelatedField(view_name='ecommerce:vendedor-detail', read_only=True)
    vendedor_id = serializers.PrimaryKeyRelatedField(queryset=Vendedor.objects.filter(activo=True), source='vendedor',
                                                       write_only=True, required=False)
    resenas = serializers.HyperlinkedRelatedField(view_name='ecommerce:resena-detail', read_only=True, many=True)
    imagenes = ImagenSerializer(many=True, required=False)
    precio_con_descuento = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    rating_promedio = serializers.DecimalField(max_digits=4, decimal_places=2, read_only=True, default=Decimal(0))
    disponible = serializers.BooleanField(read_only=True)

    class Meta:
        model = Producto
        fields = ['id', 'url', 'sku', 'nombre', 'descripcion', 'marca', 'categoria', 'categoria_id', 'precio',
            'stock', 'imagenes', 'especificaciones', 'descuento', 'fecha_creacion', 'vendedor', 'vendedor_id',
            'resenas', 'precio_con_descuento', 'rating_promedio', 'disponible']
        read_only_fields = ['fecha_creacion']

    def validate(self, attrs):
        user = self.context['request'].user
        if user.is_staff:
            if not self.instance and 'vendedor' not in attrs:
                raise serializers.ValidationError({'vendedor_id': 'Seleccione un vendedor.'})
        else:
            vendor = Vendedor.objects.filter(usuario=user, activo=True).first()
            if not vendor or ('vendedor' in attrs and attrs['vendedor'] != vendor):
                raise serializers.ValidationError({'vendedor_id': 'Solo puede asignarse sus propios productos.'})
            attrs['vendedor'] = vendor
        if 'especificaciones' in attrs and not isinstance(attrs['especificaciones'], dict):
            raise serializers.ValidationError({'especificaciones': 'Debe ser un objeto JSON.'})
        return attrs

    def create(self, validated_data):
        images = validated_data.pop('imagenes', [])
        product = super().create(validated_data)
        ImagenProducto.objects.bulk_create([ImagenProducto(producto=product, **i) for i in images])
        return product

    def update(self, instance, validated_data):
        images = validated_data.pop('imagenes', None)
        product = super().update(instance, validated_data)
        if images is not None:
            product.imagenes.all().delete()
            ImagenProducto.objects.bulk_create([ImagenProducto(producto=product, **i) for i in images])
        return product


class ItemSerializer(serializers.ModelSerializer):
    nombre = serializers.CharField(source='producto.nombre', read_only=True)
    precio_unitario = serializers.DecimalField(source='producto.precio_con_descuento', max_digits=12, decimal_places=2, read_only=True)
    class Meta:
        model = ItemCarrito
        fields = ['producto', 'nombre', 'cantidad', 'precio_unitario']


class CarritoSerializer(serializers.ModelSerializer):
    items = ItemSerializer(many=True, read_only=True)
    subtotal = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    impuestos = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    total = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    total_con_descuento = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    cantidad_items = serializers.IntegerField(read_only=True)
    class Meta:
        model = Carrito
        fields = ['id', 'usuario', 'items', 'cupon', 'subtotal', 'impuestos', 'total', 'total_con_descuento', 'cantidad_items']
        read_only_fields = fields


class CartInputSerializer(serializers.Serializer):
    producto = serializers.PrimaryKeyRelatedField(queryset=Producto.objects.all())
    cantidad = serializers.IntegerField(min_value=1, default=1)


class CouponInputSerializer(serializers.Serializer):
    codigo = serializers.SlugRelatedField(queryset=Cupon.objects.all(), slug_field='codigo')

    def validate_codigo(self, value):
        if not value.valido:
            raise serializers.ValidationError('Cupón vencido o inactivo.')
        return value


class CheckoutSerializer(serializers.Serializer):
    direccion_envio = serializers.CharField(max_length=300)
    metodo_pago = serializers.ChoiceField(choices=['simulado', 'transferencia'])
    idempotency_key = serializers.CharField(max_length=80, help_text='UUID único por intento de compra. Reutilizarlo en reintentos idénticos.')


class DetalleSerializer(serializers.ModelSerializer):
    class Meta:
        model = DetalleOrden
        fields = ['producto', 'vendedor', 'nombre', 'sku', 'precio_unitario', 'cantidad']


class OrdenSerializer(serializers.ModelSerializer):
    items = DetalleSerializer(many=True, read_only=True)
    tiempo_estimado_entrega = serializers.SerializerMethodField()

    def get_tiempo_estimado_entrega(self, obj) -> dict:
        return {'desde': (obj.fecha_creacion + timedelta(days=3)).date(),
                'hasta': (obj.fecha_creacion + timedelta(days=5)).date()}

    class Meta:
        model = Orden
        fields = ['id', 'usuario', 'items', 'direccion_envio', 'metodo_pago', 'estado', 'subtotal', 'impuestos',
                  'descuento_cupon', 'total', 'fecha_creacion', 'numero_seguimiento', 'tiempo_estimado_entrega']
        read_only_fields = fields


class EstadoSerializer(serializers.Serializer):
    estado = serializers.ChoiceField(choices=['pagada', 'enviada', 'entregada'])


class ResenaSerializer(serializers.ModelSerializer):
    es_compra_verificada = serializers.BooleanField(read_only=True)

    class Meta:
        model = Resena
        fields = ['id', 'usuario', 'producto', 'calificacion', 'titulo', 'comentario', 'fecha_creacion', 'es_compra_verificada']
        read_only_fields = ['usuario', 'fecha_creacion']
        validators = []

    def validate(self, attrs):
        user = self.context['request'].user
        if Resena.objects.filter(usuario=user, producto=attrs['producto']).exists():
            raise serializers.ValidationError('Ya reseñó este producto.')
        if not DetalleOrden.objects.filter(orden__usuario=user, producto=attrs['producto'],
            orden__estado__in=['pagada', 'enviada', 'entregada']).exists():
            raise serializers.ValidationError('Debe haber comprado el producto.')
        return attrs
