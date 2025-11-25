from django.shortcuts import render, redirect
from django.contrib import messages
from django.views.decorators.cache import never_cache
from pymongo import MongoClient
from bson import ObjectId
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.core.mail import send_mail
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
import json

import datetime

# ---------------- Conexión a MongoDB ----------------
client = MongoClient("mongodb://localhost:27017/")
db = client["tienda_ropa"]
usuarios_collection = db["usuarios"]
productos_collection = db["productos"]
registro_compra_collection = db["registro_compra"]
calificaciones_collection = db["calificaciones"]
# ---------------- Config Admin ----------------
ADMIN_USER = "infr"
ADMIN_PASS = "2608"

# ---------------- INICIO ----------------
def inicio(request):
    if request.session.get("usuario"):
        return redirect("productos_view")
    return redirect("login")

# ---------------- LOGIN USUARIO ----------------
def login_view(request):
    if request.method == "POST":
        usuario = request.POST.get("usuario")
        contraseña = request.POST.get("contraseña")

        user = usuarios_collection.find_one({"usuario": usuario, "contraseña": contraseña})
        if user:
            request.session["usuario"] = usuario
            request.session.modified = True
            return redirect("productos_view")
        else:
            messages.error(request, "Usuario o contraseña incorrectos.")
    else:
        if request.GET.get("next") == "login_required":
            messages.warning(request, "Debes iniciar sesión para acceder a esta página.")

    return render(request, "productos/login.html")

# ---------------- LOGOUT USUARIO ----------------
def logout_view(request):
    request.session.flush()
    return redirect("login")

# ---------------- REGISTRO USUARIO ----------------
def registro_view(request):
    if request.method == "POST":
        usuario = request.POST.get("usuario")
        contraseña = request.POST.get("contraseña")
        nombre = request.POST.get("nombre")
        apellido_paterno = request.POST.get("apellido_paterno")
        apellido_materno = request.POST.get("apellido_materno")
        edad = request.POST.get("edad")
        correo = request.POST.get("correo")

        if usuarios_collection.find_one({"usuario": usuario}):
            messages.error(request, "El usuario ya existe.")
            return redirect("registro")

        usuarios_collection.insert_one({
            "usuario": usuario,
            "contraseña": contraseña,
            "nombre": nombre,
            "apellido_paterno": apellido_paterno,
            "apellido_materno": apellido_materno,
            "edad": edad,
            "correo": correo
        })
        messages.success(request, "Cuenta creada exitosamente. Inicia sesión.")
        return redirect("login")

    return render(request, "productos/registro.html")

# ---------------- DECORADOR DE LOGIN ----------------
def login_required_user(func):
    """Decorator para redirigir a login con mensaje si no hay sesión"""
    def wrapper(request, *args, **kwargs):
        if not request.session.get("usuario"):
            return redirect("/login/?next=login_required")
        return func(request, *args, **kwargs)
    return wrapper

# ---------------- PRODUCTOS ----------------
@never_cache
@login_required_user
def productos_view(request):
    productos_cursor = productos_collection.find()
    productos = [{
        "id": str(p["_id"]),
        "nombre": p.get("nombre", "Sin nombre"),
        "precio": p.get("precio", 0),
        "stock": p.get("stock", 0)
    } for p in productos_cursor]

    # Inicializa carrito si no existe
    carrito = request.session.get("carrito", [])
    if "carrito" not in request.session:
        request.session["carrito"] = carrito

    # Traer nombre de usuario, por si no existe usar el username
    nombre_usuario = ""
    if request.session.get("usuario"):
        usuario_data = usuarios_collection.find_one({"usuario": request.session["usuario"]})
        if usuario_data and "nombre" in usuario_data:
            nombre_usuario = usuario_data["nombre"]
        else:
            nombre_usuario = request.session.get("usuario", "")

    # Calcular total del carrito
    total_carrito = sum(item["precio"] for item in carrito)

    context = {
        "productos": productos,
        "carrito": carrito,
        "nombre_usuario": nombre_usuario,
        "total": total_carrito
    }

    return render(request, "productos/index.html", context)
@never_cache
@login_required_user
def eliminar_del_carrito(request, producto_id):
    carrito = request.session.get("carrito", [])
    
    # Filtrar los productos que no coincidan con el id a eliminar
    nuevo_carrito = [item for item in carrito if item["id"] != producto_id]
    
    # Guardar nuevamente el carrito actualizado
    request.session["carrito"] = nuevo_carrito
    request.session.modified = True

    return redirect("productos_view")
@never_cache
@login_required_user
def agregar_al_carrito(request, producto_id):
    if "carrito" not in request.session:
        request.session["carrito"] = []

    producto = productos_collection.find_one({"_id": ObjectId(producto_id)})
    if producto:
        precio_original = float(producto.get("precio", 0))
        descuento = int(producto.get("descuento", 0))
        
        # Verificar si viene desde ofertas mediante el referer
        referer = request.META.get('HTTP_REFERER', '')
        desde_ofertas = 'ofertas' in referer
        
        # Si viene desde ofertas Y tiene descuento, aplicar precio con descuento
        if desde_ofertas and descuento > 0:
            precio_final = precio_original - (precio_original * descuento / 100)
            precio_final = round(precio_final, 2)
        else:
            precio_final = precio_original
        
        request.session["carrito"].append({
            "id": str(producto["_id"]),
            "nombre": producto.get("nombre", "Sin nombre"),
            "precio": precio_final,
            "desde_ofertas": desde_ofertas  # Guardar de dónde viene (opcional)
        })
        request.session.modified = True

    # Redirigir de vuelta a la página de origen
    referer = request.META.get('HTTP_REFERER')
    if referer and 'ofertas' in referer:
        return redirect("ofertas")
    return redirect("productos_view")

@never_cache
@login_required_user
def confirmar_compra(request):
    carrito = request.session.get("carrito", [])
    if not carrito:
        return redirect("productos_view")

    total = sum(float(item["precio"]) for item in carrito)
    registro_compra_collection.insert_one({
        "usuario": request.session["usuario"],
        "productos": carrito,
        "total": total,
        "fecha": datetime.datetime.now()
    })

    request.session["carrito"] = []
    request.session.modified = True

    return render(request, "productos/compra_exitosa.html", {
        "carrito": carrito,
        "total": total
    })

# ---------------- ADMIN ----------------
def login_admin_view(request):
    error = None
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        if username == ADMIN_USER and password == ADMIN_PASS:
            request.session['admin_logged'] = True
            return redirect('admin_view')
        else:
            error = "Usuario o contraseña incorrectos"
    return render(request, "productos/login_admin.html", {"error": error})

def logout_admin_view(request):
    request.session.pop('admin_logged', None)
    return redirect('login_admin_view')

@never_cache
def admin_view(request):
    if not request.session.get('admin_logged'):
        return redirect('login_admin_view')

    productos_cursor = productos_collection.find()
    productos = [{
        "id": str(p["_id"]),
        "nombre": p.get("nombre", "Sin nombre"),
        "precio": p.get("precio", 0),
        "stock": p.get("stock", 0),
        "descuento": p.get("descuento", 0)  # Incluir descuento
    } for p in productos_cursor]

    return render(request, "productos/admin.html", {"productos": productos})

# ---------------- CRUD PRODUCTOS ----------------
def agregar_producto(request):
    if not request.session.get('admin_logged'):
        return redirect('login_admin_view')
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        precio = float(request.POST.get('precio', 0))
        stock = int(request.POST.get('stock', 0))
        descuento = int(request.POST.get('descuento', 0))  # Nuevo campo
        
        productos_collection.insert_one({
            "nombre": nombre,
            "precio": precio,
            "stock": stock,
            "descuento": descuento  # Nuevo campo
        })
        return redirect('admin_view')
    return render(request, 'productos/agregar.html')

def editar_producto(request, producto_id):
    if not request.session.get('admin_logged'):
        return redirect('login_admin_view')

    producto = productos_collection.find_one({"_id": ObjectId(producto_id)})
    if not producto:
        return redirect('admin_view')

    producto["id"] = str(producto["_id"])

    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        precio = float(request.POST.get('precio', 0))
        stock = int(request.POST.get('stock', 0))
        descuento = int(request.POST.get('descuento', 0))  # 👈 AGREGADO
        descripcion = request.POST.get('descripcion', '')  # 👈 AGREGADO
        
        productos_collection.update_one(
            {"_id": ObjectId(producto_id)},
            {"$set": {
                "nombre": nombre, 
                "precio": precio, 
                "stock": stock,
                "descuento": descuento,  # 👈 AGREGADO
                "descripcion": descripcion  # 👈 AGREGADO
            }}
        )
        return redirect('admin_view')

    return render(request, 'productos/editar.html', {"producto": producto})

def eliminar_producto(request, producto_id):
    if not request.session.get('admin_logged'):
        return redirect('login_admin_view')
    productos_collection.delete_one({"_id": ObjectId(producto_id)})
    return redirect('admin_view')

def guardar_producto(request):
    if not request.session.get('admin_logged'):
        return redirect('login_admin_view')
    if request.method == "POST":
        nombre = request.POST.get("nombre")
        precio = request.POST.get("precio")
        stock = request.POST.get("stock")
        descuento = request.POST.get("descuento", 0)  # 👈 AGREGADO
        descripcion = request.POST.get("descripcion")
        
        productos_collection.insert_one({
            "nombre": nombre,
            "precio": float(precio),
            "stock": int(stock),
            "descuento": int(descuento),  # 👈 AGREGADO
            "descripcion": descripcion
        })
        return redirect("admin_view")
    return redirect("agregar_producto")

# ---------------- CRUD USUARIOS (ADMIN) ----------------
from bson import ObjectId

def cuentas_view(request):
    """Vista para mostrar todas las cuentas de usuarios"""
    if not request.session.get('admin_logged'):
        return redirect('login_admin_view')

    usuarios_cursor = usuarios_collection.find()
    usuarios = [{
        "id": str(u["_id"]),
        "usuario": u.get("usuario", ""),
        "nombre": u.get("nombre", ""),
        "apellido_paterno": u.get("apellido_paterno", ""),
        "apellido_materno": u.get("apellido_materno", ""),
        "edad": u.get("edad", ""),
        "correo": u.get("correo", "")
    } for u in usuarios_cursor]

    return render(request, "productos/cuentas.html", {"usuarios": usuarios})


def editar_cuenta(request, usuario_id):
    """Editar información de un usuario"""
    if not request.session.get('admin_logged'):
        return redirect('login_admin_view')

    usuario = usuarios_collection.find_one({"_id": ObjectId(usuario_id)})
    if not usuario:
        return redirect('cuentas_view')

    usuario["id"] = str(usuario["_id"])

    if request.method == "POST":
        usuarios_collection.update_one(
            {"_id": ObjectId(usuario_id)},
            {"$set": {
                "usuario": request.POST.get("usuario"),
                "nombre": request.POST.get("nombre"),
                "apellido_paterno": request.POST.get("apellido_paterno"),
                "apellido_materno": request.POST.get("apellido_materno"),
                "edad": request.POST.get("edad"),
                "correo": request.POST.get("correo"),
                "contraseña": request.POST.get("contraseña")
            }}
        )
        return redirect("cuentas_view")

    return render(request, "productos/editar_cuenta.html", {"usuario": usuario})


def eliminar_cuenta(request, usuario_id):
    """Eliminar una cuenta de usuario"""
    if not request.session.get('admin_logged'):
        return redirect('login_admin_view')

    usuarios_collection.delete_one({"_id": ObjectId(usuario_id)})
    return redirect("cuentas_view")
# =======================
# VISTA DE VENTAS (ADMIN)
# =======================
from collections import defaultdict

def ventas_view(request):
    if not request.session.get("usuario"):
        return redirect("login_admin_view")

    fecha_inicio_str = request.GET.get("fecha_inicio")
    fecha_fin_str = request.GET.get("fecha_fin")
    periodo = request.GET.get("periodo", "dia")  # dia | semana | mes

    query = {}
    if fecha_inicio_str and fecha_fin_str:
        try:
            fecha_inicio = datetime.strptime(fecha_inicio_str, "%Y-%m-%d")
            fecha_fin = datetime.strptime(fecha_fin_str, "%Y-%m-%d")
            fecha_fin = fecha_fin.replace(hour=23, minute=59, second=59)
            query["fecha"] = {"$gte": fecha_inicio, "$lte": fecha_fin}
        except:
            pass

    ventas = list(registro_compra_collection.find(query))

    # Preparar tabla
    for venta in ventas:
        venta["id"] = str(venta["_id"])
        venta["fecha_str"] = venta["fecha"].strftime("%d/%m/%Y %H:%M:%S")

    # Agrupar ventas según periodo
    ventas_agrupadas = defaultdict(float)
    for venta in ventas:
        fecha = venta["fecha"]
        if periodo == "dia":
            key = fecha.strftime("%d/%m/%Y")
        elif periodo == "semana":
            # ISO semana: año-semana
            key = f"{fecha.isocalendar()[0]}-W{fecha.isocalendar()[1]}"
        elif periodo == "mes":
            key = fecha.strftime("%Y-%m")
        else:
            key = fecha.strftime("%d/%m/%Y")
        ventas_agrupadas[key] += float(venta["total"])

    fechas = list(ventas_agrupadas.keys())
    totales_dia = list(ventas_agrupadas.values())

    context = {
        "ventas": ventas,
        "fechas": fechas,
        "totales_dia": totales_dia,
        "fecha_inicio": fecha_inicio_str or "",
        "fecha_fin": fecha_fin_str or "",
        "periodo":  periodo.capitalize()
    }

    return render(request, "productos/ventas.html", context)


@csrf_exempt
def enviar_calificacion(request):
    if request.method == "POST":
        estrellas = request.POST.get("estrellas")
        comentario = request.POST.get("comentario")

        # Validar que se haya seleccionado al menos una estrella
        if estrellas:
            nueva_calificacion = {
                "estrellas": int(estrellas),
                "comentario": comentario,
                "fecha": datetime.datetime.now()
            }
            calificaciones_collection.insert_one(nueva_calificacion)

            # Redirige al index después de enviar
            return redirect("productos_view")  # usa el nombre de tu vista index

        else:
            return render(request, "productos/calificacion.html", {
                "mensaje": "Por favor selecciona una cantidad de estrellas."
            })

    return render(request, "productos/calificacion.html")

@never_cache
def mostrar_calificaciones(request):
    calificaciones = list(db["calificaciones"].find())  # 👈 tu colección MongoDB
    return render(request, "productos/calif.html", {"calificaciones": calificaciones})

def nosotros_view(request):
    return render(request, 'productos/nosotros.html')

@never_cache
@login_required_user
def ofertas_view(request):
    # Obtener productos que tengan un campo de descuento
    productos_cursor = productos_collection.find({"descuento": {"$exists": True, "$gt": 0}})
    
    ofertas = []
    for p in productos_cursor:
        precio_original = float(p.get("precio", 0))
        descuento = int(p.get("descuento", 0))
        precio_oferta = precio_original - (precio_original * descuento / 100)
        
        ofertas.append({
            "id": str(p["_id"]),
            "nombre": p.get("nombre", "Sin nombre"),
            "precio_original": precio_original,
            "precio_oferta": round(precio_oferta, 2),
            "descuento": descuento,
            "stock": p.get("stock", 0)
        })
    
    context = {
        "ofertas": ofertas
    }
    
    return render(request, 'productos/ofertas.html', context)
@require_POST
@csrf_exempt  # Temporal para pruebas, luego quítalo
def enviar_ticket(request):
    try:
        data = json.loads(request.body)
        email = data.get('email')
        productos = data.get('productos', [])
        total = data.get('total')
        fecha = data.get('fecha')
        
        # Crear el contenido del email
        mensaje = f"""
¡Gracias por tu compra!

Fecha: {fecha}

Productos:
{chr(10).join(['- ' + p for p in productos])}

{total}

¡Esperamos verte pronto!
        """
        
        # Enviar email
        send_mail(
            subject='Tu ticket de compra',
            message=mensaje,
            from_email='tu_email@gmail.com',  # Cambia esto
            recipient_list=[email],
            fail_silently=False,
        )
        
        return JsonResponse({'success': True, 'message': 'Ticket enviado'})
        
    except Exception as e:
        print(f"Error al enviar email: {str(e)}")  # Para ver el error
        return JsonResponse({'success': False, 'error': str(e)}, status=500)