from django.urls import path
from . import views

urlpatterns = [
    # ---------------- INICIO ----------------
    path("", views.inicio, name="inicio"),

    # ---------------- USUARIO ----------------
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("registro/", views.registro_view, name="registro"),

    # ---------------- PRODUCTOS / CARRITO ----------------
    path("productos/", views.productos_view, name="productos_view"),
    path("carrito/agregar/<str:producto_id>/", views.agregar_al_carrito, name="agregar_al_carrito"),
    path("carrito/confirmar/", views.confirmar_compra, name="confirmar_compra"),
path("eliminar/<str:producto_id>/", views.eliminar_del_carrito, name="eliminar_del_carrito"),

    # ---------------- ADMIN ----------------
    path("admin/login/", views.login_admin_view, name="login_admin_view"),
    path("admin/logout/", views.logout_admin_view, name="logout_admin_view"),
    path("admin/", views.admin_view, name="admin_view"),

    # CRUD PRODUCTOS ADMIN
    path("admin/producto/agregar/", views.agregar_producto, name="agregar_producto"),
    path("admin/producto/editar/<str:producto_id>/", views.editar_producto, name="editar_producto"),
    path("admin/producto/eliminar/<str:producto_id>/", views.eliminar_producto, name="eliminar_producto"),
    path("admin/producto/guardar/", views.guardar_producto, name="guardar_producto"),

    # Cuentas (Usuarios)
path("cuentas/", views.cuentas_view, name="cuentas_view"),
path("editar_cuenta/<str:usuario_id>/", views.editar_cuenta, name="editar_cuenta"),
path("eliminar_cuenta/<str:usuario_id>/", views.eliminar_cuenta, name="eliminar_cuenta"),

path("ventas/", views.ventas_view, name="ventas_view"),
path("calificacion/", views.enviar_calificacion, name="calificacion"),
path("calificaciones/", views.mostrar_calificaciones, name="calificaciones"),

# ---------------- NUEVA PÁGINA ----------------
path("nosotros/", views.nosotros_view, name="nosotros"),

path("ofertas/", views.ofertas_view, name="ofertas"),
#correo
path('api/enviar-ticket/', views.enviar_ticket, name='enviar_ticket'),

]
