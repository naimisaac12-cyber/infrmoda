# insertar_usuarios.py
from pymongo import MongoClient

# Conexión (ajusta la URI si usas autenticación o puerto distinto)
client = MongoClient("mongodb://localhost:27017/")
db = client["tienda_ropa"]
usuarios = db["usuarios"]

# Lista de usuarios de ejemplo (con contraseña en texto plano)
usuarios_a_insertar = [
    {
        "usuario": "isaac123",
        "nombre": "Isaac",
        "apellido_paterno": "Fontes",
        "apellido_materno": "Romero",
        "correo": "naimisaac12@gmail.com",
        "contrasena": "contrasena1"
    },
    {
        "usuario": "maria456",
        "nombre": "María",
        "apellido_paterno": "González",
        "apellido_materno": "López",
        "correo": "maria@gmail.com",
        "contrasena": "maria"
    },
    {
        "usuario": "juan789",
        "nombre": "Juan",
        "apellido_paterno": "Pérez",
        "apellido_materno": "Ramírez",
        "correo": "juan@gmail.com",
        "contrasena": "juan"
    }
]

inserted_ids = []
for u in usuarios_a_insertar:
    result = usuarios.insert_one(u)
    # Añadir campo "id" con el string del ObjectId insertado
    str_id = str(result.inserted_id)
    usuarios.update_one({"_id": result.inserted_id}, {"$set": {"id": str_id}})
    inserted_ids.append(str_id)

print("Insertados con éxito. IDs asignadas:")
for _id in inserted_ids:
    print(_id)
