from django.contrib import admin
from .models import Categoria, Producto, MovimientoStock, Proveedor

@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("nombre", "descripcion", "icono")
    search_fields = ("nombre",)

@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "categoria", "precio", "stock", "stock_minimo", "bajo_stock")
    list_filter = ("categoria",)
    search_fields = ("nombre", "descripcion")

@admin.register(MovimientoStock)
class MovimientoStockAdmin(admin.ModelAdmin):
    list_display = ("producto", "tipo", "cantidad", "motivo", "fecha")
    list_filter = ("tipo", "fecha")
    search_fields = ("producto__nombre", "motivo")

@admin.register(Proveedor)
class ProveedorAdmin(admin.ModelAdmin):
    list_display = ("nombre", "contacto", "email", "telefono", "activo", "fecha_registro")
    list_filter = ("activo",)
    search_fields = ("nombre", "contacto", "email")
    filter_horizontal = ("productos",)