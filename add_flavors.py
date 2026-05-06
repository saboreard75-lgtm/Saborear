import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

async def add_flavors_to_products():
    mongo_url = os.environ['MONGO_URL']
    client = AsyncIOMotorClient(mongo_url)
    db = client[os.environ['DB_NAME']]
    
    # Produtos com sabores
    products_with_flavors = [
        {
            "name": "Pastel 13 cm",
            "flavors": ["Frango", "Carne", "Queijo", "Misto", "Romeu e Julieta", "Banana com queijo"]
        },
        {
            "name": "Pastel 21 cm",
            "flavors": ["Frango", "Carne", "Queijo", "Misto", "Calabresa", "Romeu e Julieta", "Banana com queijo"]
        },
        {
            "name": "Enroladinho",
            "flavors": ["Misto", "Queijo", "Salsicha com queijo"]
        },
        {
            "name": "Coxinha Super 160g",
            "flavors": ["Frango com cheddar", "Frango com catupiry", "Misto"]
        },
        {
            "name": "Coxinha Carne de Sol 160g",
            "flavors": ["Com catupiry", "Sem catupiry"]
        },
        {
            "name": "Risole",
            "flavors": ["Frango", "Carne", "Queijo", "Misto"]
        },
        {
            "name": "Flau Gourmet",
            "flavors": ["Maracujá", "Morango", "Amendoim", "Coco", "Açaí", "Chocolate"]
        },
        {
            "name": "Trufas",
            "flavors": ["Chocolate", "Ninho", "Beijinho"]
        },
        {
            "name": "Cones Trufados",
            "flavors": ["Chocolate", "Ninho", "Dois amores", "Ferrero rocher"]
        }
    ]
    
    for product_data in products_with_flavors:
        result = await db.products.update_one(
            {"name": product_data["name"]},
            {"$set": {"flavors": product_data["flavors"]}}
        )
        print(f"Updated {product_data['name']}: {result.modified_count} document(s)")
    
    client.close()
    print("Flavors added successfully!")

if __name__ == "__main__":
    asyncio.run(add_flavors_to_products())
