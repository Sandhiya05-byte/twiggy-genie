import json
from pathlib import Path

from sqlalchemy import func, select

from .database import Base, SessionLocal, engine
from .models import Dish, Restaurant

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "source" / "twiggy_genie_v1"


def seed_database() -> dict[str, int]:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        restaurant_count = db.scalar(select(func.count()).select_from(Restaurant)) or 0
        dish_count = db.scalar(select(func.count()).select_from(Dish)) or 0
        if restaurant_count and dish_count:
            return {"restaurants": restaurant_count, "dishes": dish_count, "seeded": 0}
        restaurants_path = DATA_DIR / "restaurants.json"
        dishes_path = DATA_DIR / "dishes.json"
        if not restaurants_path.is_file() or not dishes_path.is_file():
            raise FileNotFoundError(f"Official dataset files not found in {DATA_DIR}")
        restaurants = json.loads(restaurants_path.read_text(encoding="utf-8"))
        dishes = json.loads(dishes_path.read_text(encoding="utf-8"))
        if len(restaurants) != 120 or len(dishes) != 3000:
            raise ValueError(f"Unexpected official dataset size: {len(restaurants)} restaurants, {len(dishes)} dishes")
        db.add_all([
            Restaurant(
                id=item["id"],
                name=item["name"],
                city=item["city"],
                cuisine=item["cuisine"],
                description=item["description"],
                latitude=item["lat"],
                longitude=item["lng"],
                rating=item["rating"],
                open_hours=item["open_hours"],
                is_open=item["is_open"],
                price_band=item["price_band"],
            )
            for item in restaurants
        ])
        db.flush()
        db.add_all([
            Dish(
                id=item["id"],
                restaurant_id=item["restaurant_id"],
                name=item["name"],
                veg_type=item["veg_type"],
                jain_friendly=item["jain_friendly"],
                spice_level=item["spice_level"],
                allergens_json=json.dumps(item["allergens"]) if item["allergens"] is not None else None,
                price=item["price"],
                prep_minutes=item["prep_minutes"],
                rating=item["rating"],
            )
            for item in dishes
        ])
        db.commit()
        return {"restaurants": len(restaurants), "dishes": len(dishes), "seeded": len(restaurants) + len(dishes)}

