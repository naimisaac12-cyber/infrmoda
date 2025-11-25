from pymongo import MongoClient

client = MongoClient("mongodb://localhost:27017/")
db = client["tienda_ropa"]
productos_collection = db["productos"]
# Colección de registro de compra
registro_compra_collection = db["registro_compra"]