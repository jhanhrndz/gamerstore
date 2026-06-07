from django import forms
from .models import Producto, Categoria, MovimientoStock, Proveedor

class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ["nombre", "descripcion", "icono"]
        widgets = {
            "nombre": forms.TextInput(attrs={"class": "form-control", "placeholder": "Nombre de la categoría"}),
            "descripcion": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Descripción..."}),
            "icono": forms.HiddenInput(attrs={"id": "icono-hidden"}),
        }


class ProductoForm(forms.ModelForm):
    categoria = forms.ModelChoiceField(
        queryset=Categoria.objects.all(),
        empty_label="------",
        widget=forms.Select(attrs={"class": "form-select"})
    )
    
    class Meta:
        model = Producto
        fields = ["nombre", "categoria", "precio", "stock", "stock_minimo", "descripcion"]
        widgets = {
            "nombre": forms.TextInput(attrs={"class": "form-control", "placeholder": "Ej. Teclado Mecánico RGB"}),
            "precio": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "placeholder": "0.00"}),
            "stock": forms.NumberInput(attrs={"class": "form-control", "placeholder": "0"}),
            "stock_minimo": forms.NumberInput(attrs={"class": "form-control", "placeholder": "5"}),
            "descripcion": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Detalles del hardware o juego..."}),
        }


class MovimientoStockForm(forms.ModelForm):
    class Meta:
        model = MovimientoStock
        fields = ["producto", "tipo", "cantidad", "motivo"]
        widgets = {
            "producto": forms.Select(attrs={"class": "form-select", "id": "producto-select"}),
            "tipo": forms.Select(attrs={"class": "form-select"}),
            "cantidad": forms.NumberInput(attrs={"class": "form-control", "min": "1", "placeholder": "Cantidad de artículos"}),
            "motivo": forms.TextInput(attrs={"class": "form-control", "placeholder": "Ej. Lote de proveedor, Ajuste manual, Venta"}),
        }

    def clean(self):
        cleaned_data = super().clean()
        producto = cleaned_data.get("producto")
        tipo = cleaned_data.get("tipo")
        cantidad = cleaned_data.get("cantidad")

        if producto and tipo == "SALIDA" and cantidad:
            if producto.stock < cantidad:
                raise forms.ValidationError(
                    f"Stock insuficiente para esta salida. Stock actual: {producto.stock} unidades."
                )
        return cleaned_data


class ProductoProveedorWidget(forms.CheckboxSelectMultiple):
    """CheckboxSelectMultiple enriquecido con data-categoria-* en cada option.

    Permite que el JavaScript agrupe los productos por categoría y los
    filtre en vivo sin necesidad de hacer una segunda consulta al servidor.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._productos_cache = {
            p.pk: p for p in Producto.objects.select_related("categoria").all()
        }

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex, attrs)
        try:
            pid = int(str(value))
        except (TypeError, ValueError):
            return option
        producto = self._productos_cache.get(pid)
        if producto:
            option["attrs"]["data-categoria-id"] = producto.categoria_id
            option["attrs"]["data-categoria-nombre"] = producto.categoria.nombre
            option["attrs"]["data-producto-nombre"] = producto.nombre.lower()
        return option


class ProveedorForm(forms.ModelForm):
    class Meta:
        model = Proveedor
        fields = ["nombre", "contacto", "email", "telefono", "direccion", "activo", "productos"]
        widgets = {
            "nombre": forms.TextInput(attrs={"class": "form-control", "placeholder": "Ej. Sony Colombia"}),
            "contacto": forms.TextInput(attrs={"class": "form-control", "placeholder": "Nombre del contacto"}),
            "email": forms.EmailInput(attrs={"class": "form-control", "placeholder": "contacto@proveedor.com"}),
            "telefono": forms.TextInput(attrs={"class": "form-control", "placeholder": "+57 300 123 4567"}),
            "direccion": forms.Textarea(attrs={"class": "form-control", "rows": 2, "placeholder": "Dirección del proveedor..."}),
            "activo": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "productos": ProductoProveedorWidget(),
        }
