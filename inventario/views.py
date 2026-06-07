from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import transaction, models
from django.db.models import Sum, F, Count
from .models import Producto, Categoria, MovimientoStock, Proveedor
from .forms import ProductoForm, CategoriaForm, MovimientoStockForm, ProveedorForm

def dashboard(request):
    total_productos = Producto.objects.count()
    total_categorias = Categoria.objects.count()
    
    # Calcular el valor total del inventario (precio * stock) usando agregación
    total_valor = Producto.objects.aggregate(
        valor_total=Sum(models.F("precio") * models.F("stock"), output_field=models.DecimalField())
    ).get("valor_total") or 0
    
    # Productos con stock actual <= stock_minimo
    productos_bajo_stock = Producto.objects.filter(stock__lte=models.F("stock_minimo")).select_related("categoria")
    total_bajo_stock = productos_bajo_stock.count()
    
    # Últimos 8 movimientos de stock
    movimientos_recientes = MovimientoStock.objects.select_related("producto__categoria")[:8]
    
    # Desglose de productos por categoría
    categorias_breakdown = Categoria.objects.annotate(
        num_productos=Count("productos"),
        stock_total=Sum("productos__stock")
    ).order_by("-num_productos")
    
    # Calcular sugerencias de reposición usando un bucle While
    # (estructura de control While para cumplir con el requerimiento)
    sugerencias_reposicion = []
    productos_bajo_stock_list = list(productos_bajo_stock)
    indice = 0
    
    # Uso de While para procesar productos con bajo stock
    while indice < len(productos_bajo_stock_list) and indice < 5:
        producto = productos_bajo_stock_list[indice]
        cantidad_sugerida = (producto.stock_minimo * 2) - producto.stock
        if cantidad_sugerida > 0:
            sugerencias_reposicion.append({
                'producto': producto,
                'cantidad_sugerida': cantidad_sugerida
            })
        indice += 1

    context = {
        "total_productos": total_productos,
        "total_categorias": total_categorias,
        "total_valor": total_valor,
        "total_bajo_stock": total_bajo_stock,
        "productos_bajo_stock": productos_bajo_stock,
        "movimientos_recientes": movimientos_recientes,
        "categorias_breakdown": categorias_breakdown,
        "sugerencias_reposicion": sugerencias_reposicion,
    }
    
    return render(request, "inventario/dashboard.html", context)


def lista_productos(request):
    productos = Producto.objects.select_related("categoria").all()
    categorias = Categoria.objects.all()

    buscar = request.GET.get("buscar")
    categoria_id = request.GET.get("categoria")

    if buscar:
        productos = productos.filter(nombre__icontains=buscar)
    
    if categoria_id:
        productos = productos.filter(categoria_id=categoria_id)

    context = {
        "productos": productos,
        "categorias": categorias,
    }
    return render(request, "inventario/lista_productos.html", context)


def crear_producto(request):
    if request.method == "POST":
        form = ProductoForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    producto = form.save()
                    # Si tiene un stock inicial mayor que cero, registrar la entrada
                    if producto.stock > 0:
                        MovimientoStock.objects.create(
                            producto=producto,
                            tipo="ENTRADA",
                            cantidad=producto.stock,
                            motivo="Registro inicial del producto"
                        )
                messages.success(request, f'Producto "{producto.nombre}" agregado correctamente.')
                return redirect("lista_productos")
            except Exception as e:
                messages.error(request, f"Error al guardar el producto: {str(e)}")
    else:
        form = ProductoForm()

    context = {"form": form, "titulo": "Agregar Producto"}
    return render(request, "inventario/crear_producto.html", context)


def editar_producto(request, id):
    producto = get_object_or_404(Producto, id=id)
    
    if request.method == "POST":
        old_stock = producto.stock
        form = ProductoForm(request.POST, instance=producto)
        if form.is_valid():
            try:
                with transaction.atomic():
                    producto = form.save()
                    new_stock = producto.stock
                    
                    # Generar movimiento si el stock cambió al editar
                    if new_stock != old_stock:
                        tipo = "ENTRADA" if new_stock > old_stock else "SALIDA"
                        cantidad = abs(new_stock - old_stock)
                        MovimientoStock.objects.create(
                            producto=producto,
                            tipo=tipo,
                            cantidad=cantidad,
                            motivo="Ajuste manual en edición de producto"
                        )
                messages.success(request, f'Producto "{producto.nombre}" actualizado correctamente.')
                return redirect("lista_productos")
            except Exception as e:
                messages.error(request, f"Error al actualizar el producto: {str(e)}")
    else:
        form = ProductoForm(instance=producto)

    context = {"form": form, "producto": producto, "titulo": "Editar Producto"}
    return render(request, "inventario/editar_producto.html", context)


def eliminar_producto(request, id):
    producto = get_object_or_404(Producto, id=id)

    if request.method == "POST":
        nombre = producto.nombre
        producto.delete()
        messages.success(request, f'Producto "{nombre}" eliminado correctamente.')
        return redirect("lista_productos")

    context = {"producto": producto}
    return render(request, "inventario/eliminar_producto.html", context)


# --- VISTAS DE CATEGORÍAS ---

def lista_categorias(request):
    categorias = Categoria.objects.annotate(num_productos=Count("productos")).all()
    context = {"categorias": categorias}
    return render(request, "inventario/lista_categorias.html", context)


def crear_categoria(request):
    if request.method == "POST":
        form = CategoriaForm(request.POST)
        if form.is_valid():
            categoria = form.save()
            messages.success(request, f'Categoría "{categoria.nombre}" creada correctamente.')
            return redirect("lista_categorias")
    else:
        form = CategoriaForm()

    context = {"form": form, "titulo": "Crear Categoría"}
    return render(request, "inventario/crear_categoria.html", context)


def editar_categoria(request, id):
    categoria = get_object_or_404(Categoria, id=id)

    if request.method == "POST":
        form = CategoriaForm(request.POST, instance=categoria)
        if form.is_valid():
            categoria = form.save()
            messages.success(request, f'Categoría "{categoria.nombre}" actualizada correctamente.')
            return redirect("lista_categorias")
    else:
        form = CategoriaForm(instance=categoria)

    context = {"form": form, "categoria": categoria, "titulo": "Editar Categoría"}
    return render(request, "inventario/editar_categoria.html", context)


def eliminar_categoria(request, id):
    categoria = get_object_or_404(Categoria, id=id)

    if request.method == "POST":
        nombre = categoria.nombre
        try:
            categoria.delete()
            messages.success(request, f'Categoría "{nombre}" eliminada correctamente.')
        except models.ProtectedError:
            messages.error(
                request, 
                f'No se puede eliminar la categoría "{nombre}" porque tiene productos vinculados.'
            )
        return redirect("lista_categorias")

    context = {"categoria": categoria}
    return render(request, "inventario/eliminar_categoria.html", context)


# --- VISTAS DE MOVIMIENTOS ---

def lista_movimientos(request):
    movimientos = MovimientoStock.objects.select_related("producto__categoria").all()
    context = {"movimientos": movimientos}
    return render(request, "inventario/lista_movimientos.html", context)


def registrar_movimiento(request):
    if request.method == "POST":
        form = MovimientoStockForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    movimiento = form.save(commit=False)
                    producto = movimiento.producto
                    
                    # Ajustar el stock real del producto
                    if movimiento.tipo == "ENTRADA":
                        producto.stock += movimiento.cantidad
                    elif movimiento.tipo == "SALIDA":
                        producto.stock -= movimiento.cantidad
                    
                    producto.save()
                    movimiento.save()
                    
                messages.success(
                    request, 
                    f'Movimiento registrado: se ajustó el stock de "{producto.nombre}".'
                )
                return redirect("lista_movimientos")
            except Exception as e:
                messages.error(request, f"Error al procesar el movimiento: {str(e)}")
    else:
        form = MovimientoStockForm()

    context = {"form": form}
    return render(request, "inventario/registrar_movimiento.html", context)


def editar_movimiento(request, id):
    movimiento = get_object_or_404(MovimientoStock, id=id)
    producto = movimiento.producto
    old_tipo = movimiento.tipo
    old_cantidad = movimiento.cantidad

    if request.method == "POST":
        form = MovimientoStockForm(request.POST, instance=movimiento)
        if form.is_valid():
            try:
                with transaction.atomic():
                    # Revertir el efecto del movimiento original sobre el stock
                    if old_tipo == "ENTRADA":
                        producto.stock -= old_cantidad
                    elif old_tipo == "SALIDA":
                        producto.stock += old_cantidad

                    movimiento_actualizado = form.save()
                    nuevo_tipo = movimiento_actualizado.tipo
                    nueva_cantidad = movimiento_actualizado.cantidad

                    # Aplicar el nuevo efecto del movimiento sobre el stock
                    if nuevo_tipo == "ENTRADA":
                        producto.stock += nueva_cantidad
                    elif nuevo_tipo == "SALIDA":
                        producto.stock -= nueva_cantidad

                    producto.save()
                messages.success(
                    request,
                    f'Movimiento #{movimiento.id} actualizado y stock reajustado.'
                )
                return redirect("lista_movimientos")
            except Exception as e:
                messages.error(request, f"Error al actualizar el movimiento: {str(e)}")
    else:
        form = MovimientoStockForm(instance=movimiento)

    context = {"form": form, "movimiento": movimiento, "producto": producto, "titulo": "Editar Movimiento"}
    return render(request, "inventario/editar_movimiento.html", context)


def eliminar_movimiento(request, id):
    movimiento = get_object_or_404(MovimientoStock, id=id)
    producto = movimiento.producto

    if request.method == "POST":
        try:
            with transaction.atomic():
                # Revertir el efecto del movimiento sobre el stock antes de eliminar
                if movimiento.tipo == "ENTRADA":
                    producto.stock -= movimiento.cantidad
                elif movimiento.tipo == "SALIDA":
                    producto.stock += movimiento.cantidad

                if producto.stock < 0:
                    producto.stock = 0
                producto.save()

                movimiento_id = movimiento.id
                movimiento.delete()
            messages.success(
                request,
                f'Movimiento #{movimiento_id} eliminado y stock de "{producto.nombre}" revertido.'
            )
        except Exception as e:
            messages.error(request, f"Error al eliminar el movimiento: {str(e)}")
        return redirect("lista_movimientos")

    context = {"movimiento": movimiento, "producto": producto}
    return render(request, "inventario/eliminar_movimiento.html", context)


# --- VISTAS DE PROVEEDORES ---

def lista_proveedores(request):
    proveedores = Proveedor.objects.annotate(
        num_productos=Count("productos")
    ).all()
    context = {"proveedores": proveedores}
    return render(request, "inventario/lista_proveedores.html", context)


def crear_proveedor(request):
    if request.method == "POST":
        form = ProveedorForm(request.POST)
        if form.is_valid():
            proveedor = form.save()
            messages.success(request, f'Proveedor "{proveedor.nombre}" creado correctamente.')
            return redirect("lista_proveedores")
    else:
        form = ProveedorForm()

    context = {"form": form, "titulo": "Crear Proveedor"}
    return render(request, "inventario/crear_proveedor.html", context)


def editar_proveedor(request, id):
    proveedor = get_object_or_404(Proveedor, id=id)

    if request.method == "POST":
        form = ProveedorForm(request.POST, instance=proveedor)
        if form.is_valid():
            proveedor = form.save()
            messages.success(request, f'Proveedor "{proveedor.nombre}" actualizado correctamente.')
            return redirect("lista_proveedores")
    else:
        form = ProveedorForm(instance=proveedor)

    context = {"form": form, "proveedor": proveedor, "titulo": "Editar Proveedor"}
    return render(request, "inventario/editar_proveedor.html", context)


def eliminar_proveedor(request, id):
    proveedor = get_object_or_404(Proveedor, id=id)

    if request.method == "POST":
        nombre = proveedor.nombre
        proveedor.delete()
        messages.success(request, f'Proveedor "{nombre}" eliminado correctamente.')
        return redirect("lista_proveedores")

    context = {"proveedor": proveedor}
    return render(request, "inventario/eliminar_proveedor.html", context)