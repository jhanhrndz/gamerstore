from django.test import TestCase
from django.urls import reverse
from django.db.models import ProtectedError
from django.forms import ValidationError
from .models import Categoria, Producto, MovimientoStock
from .forms import MovimientoStockForm

class CategoriaModelTest(TestCase):
    def setUp(self):
        self.categoria = Categoria.objects.create(
            nombre="Componentes",
            descripcion="Tarjetas gráficas, procesadores, etc.",
            icono="bi-cpu"
        )

    def test_categoria_creation(self):
        self.assertEqual(self.categoria.nombre, "Componentes")
        self.assertEqual(str(self.categoria), "Componentes")


class ProductoModelTest(TestCase):
    def setUp(self):
        self.categoria = Categoria.objects.create(nombre="Periféricos", icono="bi-mouse")
        self.producto = Producto.objects.create(
            nombre="Teclado RGB",
            categoria=self.categoria,
            precio=99.99,
            stock=10,
            stock_minimo=5
        )

    def test_producto_creation(self):
        self.assertEqual(self.producto.nombre, "Teclado RGB")
        self.assertEqual(self.producto.categoria, self.categoria)
        self.assertFalse(self.producto.bajo_stock)

    def test_bajo_stock_property(self):
        self.producto.stock = 3
        self.producto.save()
        self.assertTrue(self.producto.bajo_stock)

        self.producto.stock = 5
        self.producto.save()
        self.assertTrue(self.producto.bajo_stock)  # stock <= stock_minimo

    def test_categoria_protection(self):
        # La categoría no debería poder borrarse si tiene productos asociados
        with self.assertRaises(ProtectedError):
            self.categoria.delete()


class MovimientoStockTrackingTest(TestCase):
    def setUp(self):
        self.categoria = Categoria.objects.create(nombre="Consolas", icono="bi-controller")

    def test_automatic_movement_on_creation(self):
        # Crear un producto con stock inicial mayor que 0 debería generar un movimiento ENTRADA
        prod = Producto.objects.create(
            nombre="Nintendo Switch",
            categoria=self.categoria,
            precio=299.99,
            stock=8,
            stock_minimo=2
        )
        
        # Debemos simular la vista o forzar la lógica en test de vista, pero en base a views.py:
        # La vista crear_producto crea el movimiento, hagamos el post de prueba
        response = self.client.post(reverse("crear_producto"), {
            "nombre": "PS5 Slim",
            "categoria": self.categoria.id,
            "precio": "499.99",
            "stock": "15",
            "stock_minimo": "3",
            "descripcion": "Consola de nueva generación"
        })
        self.assertEqual(response.status_code, 302) # Redirects to list
        
        # Verificar que se creó el producto y el movimiento
        ps5 = Producto.objects.get(nombre="PS5 Slim")
        self.assertEqual(ps5.stock, 15)
        
        movimiento = MovimientoStock.objects.filter(producto=ps5).first()
        self.assertIsNotNone(movimiento)
        self.assertEqual(movimiento.tipo, "ENTRADA")
        self.assertEqual(movimiento.cantidad, 15)
        self.assertEqual(movimiento.motivo, "Registro inicial del producto")

    def test_automatic_movement_on_edit(self):
        prod = Producto.objects.create(
            nombre="Xbox Series X",
            categoria=self.categoria,
            precio=499.99,
            stock=10,
            stock_minimo=2
        )
        
        # Simular edición a través del cliente POST
        response = self.client.post(reverse("editar_producto", args=[prod.id]), {
            "nombre": "Xbox Series X",
            "categoria": self.categoria.id,
            "precio": "499.99",
            "stock": "14", # Aumentó por 4
            "stock_minimo": "2",
            "descripcion": ""
        })
        self.assertEqual(response.status_code, 302)
        
        movimientos = MovimientoStock.objects.filter(producto=prod)
        # Debería haber 1 movimiento por edición (ya que se creó directamente en setUp sin pasar por la vista de creación)
        self.assertEqual(movimientos.count(), 1)
        mov = movimientos.first()
        self.assertEqual(mov.tipo, "ENTRADA")
        self.assertEqual(mov.cantidad, 4)
        self.assertEqual(mov.motivo, "Ajuste manual en edición de producto")


class MovimientoFormValidationTest(TestCase):
    def setUp(self):
        self.categoria = Categoria.objects.create(nombre="Audio", icono="bi-headphones")
        self.producto = Producto.objects.create(
            nombre="Audífonos Pro",
            categoria=self.categoria,
            precio=75.00,
            stock=5,
            stock_minimo=2
        )

    def test_form_validation_prevents_excessive_salida(self):
        # Intentar restar 10 unidades cuando solo hay 5
        form_data = {
            "producto": self.producto.id,
            "tipo": "SALIDA",
            "cantidad": 10,
            "motivo": "Ajuste de pérdida"
        }
        form = MovimientoStockForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("Stock insuficiente para esta salida. Stock actual: 5 unidades.", form.errors["__all__"])

    def test_form_validation_allows_valid_salida(self):
        form_data = {
            "producto": self.producto.id,
            "tipo": "SALIDA",
            "cantidad": 3,
            "motivo": "Venta"
        }
        form = MovimientoStockForm(data=form_data)
        self.assertTrue(form.is_valid())

