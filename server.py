from fastapi import FastAPI, APIRouter, HTTPException, status
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from bson import ObjectId

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")

# Helper function to convert ObjectId to string
def product_helper(product) -> dict:
    return {
        "id": str(product["_id"]),
        "name": product["name"],
        "description": product.get("description", ""),
        "price": product["price"],
        "category": product["category"],
        "image": product.get("image", ""),
        "available": product.get("available", True),
        "additions": product.get("additions", []),
        "flavors": product.get("flavors", [])
    }

# Helper function to convert order ObjectId and datetime to string
def order_helper(order) -> dict:
    return {
        "id": str(order["_id"]),
        "customer_name": order["customer_name"],
        "phone": order["phone"],
        "address": order.get("address", ""),
        "zone": order.get("zone", ""),
        "delivery_fee": order["delivery_fee"],
        "items": order["items"],
        "subtotal": order["subtotal"],
        "total": order["total"],
        "payment_method": order["payment_method"],
        "notes": order.get("notes", ""),
        "is_pickup": order.get("is_pickup", False),
        "created_at": order["created_at"].isoformat() if order.get("created_at") else None
    }

# Models
class Product(BaseModel):
    name: str
    description: Optional[str] = ""
    price: float
    category: str
    image: Optional[str] = ""
    available: bool = True
    additions: Optional[List[dict]] = []

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    category: Optional[str] = None
    image: Optional[str] = None
    available: Optional[bool] = None
    additions: Optional[List[dict]] = None

class DeliveryZone(BaseModel):
    zone_name: str
    fee: float

class AdminLogin(BaseModel):
    password: str

class OperatingHour(BaseModel):
    day: str
    hours: str
    open: bool

class Order(BaseModel):
    customer_name: str
    phone: str
    address: Optional[str] = ""
    zone: Optional[str] = ""
    delivery_fee: float
    items: List[dict]
    subtotal: float
    total: float
    payment_method: str
    notes: Optional[str] = ""
    is_pickup: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)

# Routes
@api_router.get("/")
async def root():
    return {"message": "SABOREAR API - Online"}

# Products endpoints
@api_router.get("/products")
async def get_products(category: Optional[str] = None):
    try:
        query = {}
        if category:
            query["category"] = category
        products = await db.products.find(query).to_list(1000)
        return [product_helper(product) for product in products]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/products/{product_id}")
async def get_product(product_id: str):
    try:
        product = await db.products.find_one({"_id": ObjectId(product_id)})
        if product:
            return product_helper(product)
        raise HTTPException(status_code=404, detail="Product not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/products")
async def create_product(product: Product):
    try:
        product_dict = product.dict()
        result = await db.products.insert_one(product_dict)
        new_product = await db.products.find_one({"_id": result.inserted_id})
        return product_helper(new_product)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.put("/products/{product_id}")
async def update_product(product_id: str, product: ProductUpdate):
    try:
        update_data = {k: v for k, v in product.dict().items() if v is not None}
        if update_data:
            await db.products.update_one(
                {"_id": ObjectId(product_id)},
                {"$set": update_data}
            )
        updated_product = await db.products.find_one({"_id": ObjectId(product_id)})
        if updated_product:
            return product_helper(updated_product)
        raise HTTPException(status_code=404, detail="Product not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.delete("/products/{product_id}")
async def delete_product(product_id: str):
    try:
        result = await db.products.delete_one({"_id": ObjectId(product_id)})
        if result.deleted_count == 1:
            return {"message": "Product deleted successfully"}
        raise HTTPException(status_code=404, detail="Product not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Delivery zones
@api_router.get("/delivery-zones")
async def get_delivery_zones():
    try:
        zones = await db.delivery_zones.find().to_list(100)
        return [{"id": str(zone["_id"]), "zone_name": zone["zone_name"], "fee": zone["fee"]} for zone in zones]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Operating hours
@api_router.get("/operating-hours")
async def get_operating_hours():
    try:
        # Try to get from database first
        hours = await db.operating_hours.find().to_list(100)
        if hours:
            return [{
                "id": str(hour["_id"]),
                "day": hour["day"],
                "hours": hour["hours"],
                "open": hour.get("open", True)
            } for hour in hours]
        
        # Return default if not in DB
        return [
            {"day": "Segunda", "hours": "14:00 às 21:00", "open": True},
            {"day": "Terça", "hours": "14:00 às 21:00", "open": True},
            {"day": "Quarta", "hours": "Fechado", "open": False},
            {"day": "Quinta", "hours": "14:00 às 21:00", "open": True},
            {"day": "Sexta", "hours": "14:00 às 22:00", "open": True},
            {"day": "Sábado", "hours": "17:00 às 22:00", "open": True},
            {"day": "Domingo", "hours": "17:00 às 22:00", "open": True}
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.put("/operating-hours/{hour_id}")
async def update_operating_hour(hour_id: str, hour: OperatingHour):
    try:
        update_data = hour.dict()
        result = await db.operating_hours.update_one(
            {"_id": ObjectId(hour_id)},
            {"$set": update_data}
        )
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Operating hour not found")
        
        updated_hour = await db.operating_hours.find_one({"_id": ObjectId(hour_id)})
        return {
            "id": str(updated_hour["_id"]),
            "day": updated_hour["day"],
            "hours": updated_hour["hours"],
            "open": updated_hour["open"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Admin login
@api_router.post("/admin/login")
async def admin_login(credentials: AdminLogin):
    # Get password from environment variable
    ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD', 'saborear2025')
    if credentials.password == ADMIN_PASSWORD:
        return {"success": True, "message": "Login successful"}
    raise HTTPException(status_code=401, detail="Invalid password")

# Orders
@api_router.post("/orders")
async def create_order(order: Order):
    try:
        order_dict = order.dict()
        result = await db.orders.insert_one(order_dict)
        return {"id": str(result.inserted_id), "message": "Order created successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/orders")
async def get_orders():
    try:
        orders = await db.orders.find().sort("created_at", -1).to_list(100)
        return [order_helper(order) for order in orders]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("startup")
async def startup_db():
    # Initialize delivery zones if not exist
    zones_count = await db.delivery_zones.count_documents({})
    if zones_count == 0:
        delivery_zones = [
            {"zone_name": "Parte baixa", "fee": 5.00},
            {"zone_name": "Parte alta", "fee": 5.00},
            {"zone_name": "Areias / Entrada das Barreiras", "fee": 7.00},
            {"zone_name": "Barreiras", "fee": 12.00},
            {"zone_name": "Pontal", "fee": 15.00},
            {"zone_name": "Lagoa do Pau", "fee": 15.00}
        ]
        await db.delivery_zones.insert_many(delivery_zones)
        logger.info("Delivery zones initialized")
    
    # Initialize operating hours if not exist
    hours_count = await db.operating_hours.count_documents({})
    if hours_count == 0:
        operating_hours = [
            {"day": "Segunda", "hours": "14:00 às 21:00", "open": True},
            {"day": "Terça", "hours": "14:00 às 21:00", "open": True},
            {"day": "Quarta", "hours": "Fechado", "open": False},
            {"day": "Quinta", "hours": "14:00 às 21:00", "open": True},
            {"day": "Sexta", "hours": "14:00 às 22:00", "open": True},
            {"day": "Sábado", "hours": "17:00 às 22:00", "open": True},
            {"day": "Domingo", "hours": "17:00 às 22:00", "open": True}
        ]
        await db.operating_hours.insert_many(operating_hours)
        logger.info("Operating hours initialized")
    
    # Initialize products if not exist
    products_count = await db.products.count_documents({})
    if products_count == 0:
        initial_products = [
            # Hambúrgueres
            {"name": "X-Clássico", "description": "Pão gourmet, hambúrguer, queijo mussarela, presunto, alface, tomate e molho verde", "price": 21.00, "category": "Hambúrguer", "image": "https://images.unsplash.com/photo-1624348755002-8f5c7f497695", "available": True},
            {"name": "X-Bacon", "description": "Pão gourmet, hambúrguer, cheddar, bacon, alface, tomate e molho verde", "price": 23.00, "category": "Hambúrguer", "image": "https://images.unsplash.com/photo-1624348755002-8f5c7f497695", "available": True},
            {"name": "X-Calabresa", "description": "Pão gourmet, hambúrguer, calabresa defumada, presunto, queijo mussarela, alface, tomate e molho verde", "price": 25.00, "category": "Hambúrguer", "image": "https://images.unsplash.com/photo-1624348755002-8f5c7f497695", "available": True},
            {"name": "X-Frango ou Carne", "description": "Pão gourmet, frango em cubos ou tiras de carne, hambúrguer, ovo, presunto, queijo mussarela, molho verde e salada", "price": 29.00, "category": "Hambúrguer", "image": "https://images.unsplash.com/photo-1624348755002-8f5c7f497695", "available": True},
            {"name": "X-Tudo", "description": "Pão gourmet, hambúrguer, ovo, bacon, presunto, queijo cheddar, carne em tiras, frango em cubos, calabresa defumada, salsicha, alface, tomate e molho verde", "price": 40.00, "category": "Hambúrguer", "image": "https://images.unsplash.com/photo-1624348755002-8f5c7f497695", "available": True},
            
            # Pastéis
            {"name": "Pastel 13 cm", "description": "Sabores: frango, carne, queijo, misto, Romeu e Julieta, banana com queijo", "price": 8.00, "category": "Pastéis", "image": "https://images.pexels.com/photos/28902906/pexels-photo-28902906.jpeg", "available": True, "additions": [{"name": "Queijo", "price": 3.50}, {"name": "Presunto", "price": 2.00}, {"name": "Bacon", "price": 3.00}, {"name": "Cheddar", "price": 2.50}, {"name": "Catupiry", "price": 3.50}]},
            {"name": "Pastel 21 cm", "description": "Sabores: frango, carne, queijo, misto, calabresa, Romeu e Julieta, banana com queijo", "price": 15.00, "category": "Pastéis", "image": "https://images.pexels.com/photos/28902906/pexels-photo-28902906.jpeg", "available": True, "additions": [{"name": "Queijo", "price": 3.50}, {"name": "Presunto", "price": 2.00}, {"name": "Bacon", "price": 3.00}, {"name": "Cheddar", "price": 2.50}, {"name": "Catupiry", "price": 3.50}]},
            {"name": "Pastel Carne de Sol 21 cm", "description": "Delicioso pastel recheado com carne de sol", "price": 17.00, "category": "Pastéis", "image": "https://images.pexels.com/photos/28902906/pexels-photo-28902906.jpeg", "available": True},
            
            # Tapiocas
            {"name": "Tapioca Frango", "description": "Tapioca recheada com frango", "price": 14.00, "category": "Tapioca", "image": "https://images.unsplash.com/photo-1624348755002-8f5c7f497695", "available": True},
            {"name": "Tapioca Carne", "description": "Tapioca recheada com carne", "price": 16.00, "category": "Tapioca", "image": "https://images.unsplash.com/photo-1624348755002-8f5c7f497695", "available": True},
            {"name": "Tapioca Mista", "description": "Tapioca recheada mista", "price": 19.00, "category": "Tapioca", "image": "https://images.unsplash.com/photo-1624348755002-8f5c7f497695", "available": True},
            {"name": "Tapioca Frango com Queijo Coalho", "description": "Tapioca com frango e queijo coalho", "price": 21.00, "category": "Tapioca", "image": "https://images.unsplash.com/photo-1624348755002-8f5c7f497695", "available": True},
            {"name": "Tapioca Coco", "description": "Tapioca doce com coco", "price": 14.00, "category": "Tapioca", "image": "https://images.unsplash.com/photo-1624348755002-8f5c7f497695", "available": True},
            {"name": "Tapioca Banana com Queijo Coalho", "description": "Tapioca com banana e queijo coalho", "price": 19.00, "category": "Tapioca", "image": "https://images.unsplash.com/photo-1624348755002-8f5c7f497695", "available": True},
            {"name": "Tapioca Romeu e Julieta", "description": "Tapioca com goiabada e queijo", "price": 18.00, "category": "Tapioca", "image": "https://images.unsplash.com/photo-1624348755002-8f5c7f497695", "available": True},
            
            # Hot Dog
            {"name": "Dogão Misto", "description": "Pão, queijo mussarela e presunto", "price": 15.00, "category": "Hot Dog", "image": "https://images.pexels.com/photos/24870623/pexels-photo-24870623.jpeg", "available": True},
            {"name": "Dogão Clássico", "description": "Pão, salsicha, queijo mussarela, presunto, alface, tomate e molho verde", "price": 17.00, "category": "Hot Dog", "image": "https://images.pexels.com/photos/24870623/pexels-photo-24870623.jpeg", "available": True},
            {"name": "Dogão Frango ou Carne", "description": "Pão, salsicha, iscas de carne ou frango em cubos, queijo mussarela, alface, tomate e molho verde", "price": 27.00, "category": "Hot Dog", "image": "https://images.pexels.com/photos/24870623/pexels-photo-24870623.jpeg", "available": True},
            {"name": "Dogão X-Tudo", "description": "Pão, salsicha, bacon, frango em cubos, carne, queijo coalho, presunto, calabresa, ovos, tomate, alface, milho e ervilha e molho verde", "price": 37.00, "category": "Hot Dog", "image": "https://images.pexels.com/photos/24870623/pexels-photo-24870623.jpeg", "available": True},
            {"name": "Dogão Carne do Sol", "description": "Pão, salsicha, carne de sol, queijo coalho, tomate, alface, molho verde, milho e ervilha", "price": 39.00, "category": "Hot Dog", "image": "https://images.pexels.com/photos/24870623/pexels-photo-24870623.jpeg", "available": True},
            {"name": "Passaporte", "description": "Pão 18cm, carne moída ou frango, vinagrete, milho e ervilha, salsicha, molho de tomate, batata palha, queijo parmesão ralado e ketchup", "price": 17.00, "category": "Hot Dog", "image": "https://images.pexels.com/photos/24870623/pexels-photo-24870623.jpeg", "available": True},
            
            # Salgados
            {"name": "Enroladinho", "description": "Sabores: misto, queijo, salsicha com queijo", "price": 7.00, "category": "Salgados", "image": "https://images.unsplash.com/photo-1734774924912-dcbb467f8599", "available": True},
            {"name": "Enroladinho Tradicional", "description": "Enroladinho tradicional", "price": 5.00, "category": "Salgados", "image": "https://images.unsplash.com/photo-1734774924912-dcbb467f8599", "available": True},
            {"name": "Coxinha Tradicional 80g", "description": "Coxinha de frango tradicional", "price": 3.50, "category": "Salgados", "image": "https://images.unsplash.com/photo-1734774924912-dcbb467f8599", "available": True},
            {"name": "Coxinha Tradicional 160g", "description": "Coxinha de frango tradicional tamanho grande", "price": 9.00, "category": "Salgados", "image": "https://images.unsplash.com/photo-1734774924912-dcbb467f8599", "available": True},
            {"name": "Coxinha Super 160g", "description": "Sabores: frango c/ cheddar, frango com catupiry, misto", "price": 10.00, "category": "Salgados", "image": "https://images.unsplash.com/photo-1734774924912-dcbb467f8599", "available": True},
            {"name": "Coxinha Carne de Sol 160g", "description": "Com ou sem catupiry", "price": 14.00, "category": "Salgados", "image": "https://images.unsplash.com/photo-1734774924912-dcbb467f8599", "available": True},
            {"name": "Risole", "description": "Sabores: frango, carne, queijo, misto", "price": 7.00, "category": "Salgados", "image": "https://images.unsplash.com/photo-1734774924912-dcbb467f8599", "available": True},
            {"name": "Pastel de Forno", "description": "Frango cremoso", "price": 7.00, "category": "Salgados", "image": "https://images.unsplash.com/photo-1734774924912-dcbb467f8599", "available": True},
            
            # Massas
            {"name": "Lasanha Carne", "description": "Lasanha de carne", "price": 25.00, "category": "Massas", "image": "https://images.pexels.com/photos/31779545/pexels-photo-31779545.jpeg", "available": True},
            {"name": "Lasanha Frango", "description": "Lasanha de frango", "price": 25.00, "category": "Massas", "image": "https://images.pexels.com/photos/31779545/pexels-photo-31779545.jpeg", "available": True},
            {"name": "Panqueca Carne", "description": "Panqueca recheada com carne", "price": 10.00, "category": "Massas", "image": "https://images.pexels.com/photos/31779545/pexels-photo-31779545.jpeg", "available": True},
            {"name": "Panqueca Frango", "description": "Panqueca recheada com frango", "price": 10.00, "category": "Massas", "image": "https://images.pexels.com/photos/31779545/pexels-photo-31779545.jpeg", "available": True},
            
            # Porções
            {"name": "Mini Risoles 35g (12 unidades)", "description": "12 mini risoles", "price": 18.00, "category": "Porções", "image": "https://images.unsplash.com/photo-1630384060421-cb20d0e0649d", "available": True},
            {"name": "Bolinha de Queijo 25g (15 unidades)", "description": "15 bolinhas de queijo", "price": 18.00, "category": "Porções", "image": "https://images.unsplash.com/photo-1630384060421-cb20d0e0649d", "available": True},
            {"name": "Mini Coxinha 25g (15 unidades)", "description": "15 mini coxinhas", "price": 18.00, "category": "Porções", "image": "https://images.unsplash.com/photo-1630384060421-cb20d0e0649d", "available": True},
            {"name": "Batata Frita M 500g", "description": "Com ketchup, maionese e queijo ralado", "price": 25.00, "category": "Porções", "image": "https://images.unsplash.com/photo-1630384060421-cb20d0e0649d", "available": True},
            {"name": "Batata Recheada M 500g", "description": "Com calabresa, catupiry, cheddar, ketchup, maionese e queijo ralado", "price": 27.00, "category": "Porções", "image": "https://images.unsplash.com/photo-1630384060421-cb20d0e0649d", "available": True},
            
            # Sobremesas
            {"name": "Tortelete", "description": "Delicioso tortelete", "price": 6.00, "category": "Sobremesas", "image": "https://images.pexels.com/photos/32260669/pexels-photo-32260669.jpeg", "available": True},
            {"name": "Pudim Pequeno", "description": "Pudim tamanho pequeno", "price": 5.00, "category": "Sobremesas", "image": "https://images.pexels.com/photos/32260669/pexels-photo-32260669.jpeg", "available": True},
            {"name": "Pudim Médio", "description": "Pudim tamanho médio", "price": 10.00, "category": "Sobremesas", "image": "https://images.pexels.com/photos/32260669/pexels-photo-32260669.jpeg", "available": True},
            {"name": "Mousse", "description": "Mousse cremoso", "price": 7.00, "category": "Sobremesas", "image": "https://images.pexels.com/photos/32260669/pexels-photo-32260669.jpeg", "available": True},
            {"name": "Flau Gourmet", "description": "Sabores: maracujá, morango, amendoim, coco, açaí, chocolate", "price": 8.00, "category": "Sobremesas", "image": "https://images.pexels.com/photos/32260669/pexels-photo-32260669.jpeg", "available": True},
            {"name": "Bombom Recheado", "description": "Bombom recheado artesanal", "price": 8.00, "category": "Sobremesas", "image": "https://images.pexels.com/photos/32260669/pexels-photo-32260669.jpeg", "available": True},
            {"name": "Brigadeirão 35g", "description": "Brigadeirão cremoso", "price": 3.00, "category": "Sobremesas", "image": "https://images.pexels.com/photos/32260669/pexels-photo-32260669.jpeg", "available": True},
            {"name": "Trufas", "description": "Sabores: chocolate, ninho, beijinho", "price": 2.00, "category": "Sobremesas", "image": "https://images.pexels.com/photos/32260669/pexels-photo-32260669.jpeg", "available": True},
            {"name": "Cones Trufados", "description": "Sabores: chocolate, ninho, dois amores, ferrero rocher", "price": 8.00, "category": "Sobremesas", "image": "https://images.pexels.com/photos/32260669/pexels-photo-32260669.jpeg", "available": True},
            
            # Bebidas
            {"name": "Coca-Cola 2L", "description": "Refrigerante Coca-Cola 2 litros", "price": 18.00, "category": "Bebidas", "image": "https://images.unsplash.com/photo-1527960471264-932f39eb5846", "available": True},
            {"name": "Coca-Cola 1L", "description": "Refrigerante Coca-Cola 1 litro", "price": 14.00, "category": "Bebidas", "image": "https://images.unsplash.com/photo-1527960471264-932f39eb5846", "available": True},
            {"name": "Coca lata/zero", "description": "Coca-Cola lata 350ml", "price": 7.00, "category": "Bebidas", "image": "https://images.unsplash.com/photo-1527960471264-932f39eb5846", "available": True},
            {"name": "Coca 200ml", "description": "Coca-Cola 200ml", "price": 3.50, "category": "Bebidas", "image": "https://images.unsplash.com/photo-1527960471264-932f39eb5846", "available": True},
            {"name": "Pepsi lata", "description": "Pepsi lata 350ml", "price": 5.00, "category": "Bebidas", "image": "https://images.unsplash.com/photo-1527960471264-932f39eb5846", "available": True},
            {"name": "Guaraná 2L", "description": "Guaraná 2 litros", "price": 16.00, "category": "Bebidas", "image": "https://images.unsplash.com/photo-1527960471264-932f39eb5846", "available": True},
            {"name": "Guaraná 1L", "description": "Guaraná 1 litro", "price": 13.00, "category": "Bebidas", "image": "https://images.unsplash.com/photo-1527960471264-932f39eb5846", "available": True},
            {"name": "Guaraná lata", "description": "Guaraná lata 350ml", "price": 5.00, "category": "Bebidas", "image": "https://images.unsplash.com/photo-1527960471264-932f39eb5846", "available": True},
            {"name": "Guaraná 200ml", "description": "Guaraná 200ml", "price": 3.00, "category": "Bebidas", "image": "https://images.unsplash.com/photo-1527960471264-932f39eb5846", "available": True},
            {"name": "Suco acerola 300ml", "description": "Suco natural de acerola", "price": 7.00, "category": "Bebidas", "image": "https://images.unsplash.com/photo-1527960471264-932f39eb5846", "available": True},
            {"name": "Suco laranja 300ml", "description": "Suco natural de laranja", "price": 10.00, "category": "Bebidas", "image": "https://images.unsplash.com/photo-1527960471264-932f39eb5846", "available": True},
            {"name": "Suco maracujá 300ml", "description": "Suco natural de maracujá", "price": 10.00, "category": "Bebidas", "image": "https://images.unsplash.com/photo-1527960471264-932f39eb5846", "available": True},
            {"name": "Suco caju 300ml", "description": "Suco natural de caju", "price": 7.00, "category": "Bebidas", "image": "https://images.unsplash.com/photo-1527960471264-932f39eb5846", "available": True},
            {"name": "H2O 500ml", "description": "H2O 500ml", "price": 8.00, "category": "Bebidas", "image": "https://images.unsplash.com/photo-1527960471264-932f39eb5846", "available": True}
        ]
        await db.products.insert_many(initial_products)
        logger.info(f"Initialized {len(initial_products)} products")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
