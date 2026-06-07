from django.db import models

class Categoria(models.Model):
    nombre = models.CharField(max_length=100, unique=True, db_index=True)
    descripcion = models.TextField(blank=True)
    icono = models.CharField(
        max_length=50, 
        blank=True, 
        help_text="Clase de Bootstrap Icons o emoji (ej. bi-controller)"
    )

    class Meta:
        verbose_name = "Categoría"
        verbose_name_plural = "Categorías"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Producto(models.Model):
    nombre = models.CharField(max_length=100, db_index=True)
    categoria = models.ForeignKey(
        Categoria, 
        on_delete=models.PROTECT, 
        related_name="productos",
        default=1
    )
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    stock_minimo = models.PositiveIntegerField(
        default=5, 
        help_text="Nivel mínimo para alertas de bajo inventario"
    )
    descripcion = models.TextField(blank=True)

    class Meta:
        ordering = ["nombre"]
        indexes = [
            models.Index(fields=["nombre"]),
            models.Index(fields=["categoria"]),
        ]

    def __str__(self):
        return self.nombre

    @property
    def bajo_stock(self):
        return self.stock <= self.stock_minimo


class MovimientoStock(models.Model):
    TIPO_CHOICES = [
        ("ENTRADA", "Entrada (Compra/Ajuste Positivo)"),
        ("SALIDA", "Salida (Venta/Ajuste Negativo)"),
    ]

    producto = models.ForeignKey(
        Producto, 
        on_delete=models.CASCADE, 
        related_name="movimientos"
    )
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES)
    cantidad = models.PositiveIntegerField()
    motivo = models.CharField(max_length=255, blank=True)
    fecha = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "Movimiento de Stock"
        verbose_name_plural = "Movimientos de Stock"
        ordering = ["-fecha"]

    def __str__(self):
        return f"{self.tipo} - {self.producto.nombre} ({self.cantidad}) - {self.fecha.strftime('%d/%m/%Y %H:%M')}"


class Proveedor(models.Model):
    nombre = models.CharField(max_length=100, unique=True, db_index=True)
    contacto = models.CharField(max_length=100, blank=True, help_text="Persona de contacto")
    email = models.EmailField(max_length=100, unique=True)
    telefono = models.CharField(max_length=20, blank=True)
    direccion = models.TextField(blank=True)
    activo = models.BooleanField(default=True)
    productos = models.ManyToManyField(
        Producto,
        related_name="proveedores",
        blank=True,
        help_text="Productos suministrados por este proveedor"
    )
    fecha_registro = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "Proveedor"
        verbose_name_plural = "Proveedores"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre