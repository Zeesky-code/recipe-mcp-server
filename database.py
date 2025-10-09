import asyncpg
from datetime import datetime
from typing import List, Dict, Optional
import os

class RecipeDatabase:
    def __init__(self, connection_string: str = None):
        """
        Initialize database connection
        connection_string format: postgresql://user:password@localhost:5432/recipe_db
        """
        self.connection_string = connection_string or os.getenv(
            "DATABASE_URL",
            "postgresql://localhost:5432/postgres"
        )
        self.pool = None
    
    async def initialize(self):
        """Create connection pool and database tables if they don't exist"""
        # Create connection pool
        self.pool = await asyncpg.create_pool(
            self.connection_string,
            min_size=1,
            max_size=10
        )
        
        async with self.pool.acquire() as conn:
            # Fridge inventory table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS fridge_inventory (
                    id SERIAL PRIMARY KEY,
                    item_name TEXT NOT NULL UNIQUE,
                    quantity TEXT,
                    unit TEXT,
                    expiry_date DATE,
                    added_date TIMESTAMP NOT NULL DEFAULT NOW()
                )
            """)
            
            # User preferences table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS user_preferences (
                    id SERIAL PRIMARY KEY,
                    preference_type TEXT NOT NULL,
                    preference_value TEXT NOT NULL,
                    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
                    UNIQUE(preference_type, preference_value)
                )
            """)
            
            # Recipe history table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS recipe_history (
                    id SERIAL PRIMARY KEY,
                    recipe_id INTEGER NOT NULL,
                    recipe_title TEXT NOT NULL,
                    cooked_date TIMESTAMP NOT NULL DEFAULT NOW(),
                    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
                    notes TEXT
                )
            """)
            
            # Shopping list table
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS shopping_list (
                    id SERIAL PRIMARY KEY,
                    item_name TEXT NOT NULL,
                    quantity TEXT,
                    unit TEXT,
                    added_date TIMESTAMP NOT NULL DEFAULT NOW(),
                    purchased BOOLEAN DEFAULT FALSE
                )
            """)
            
            # Create indexes for better performance
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_fridge_item_name 
                ON fridge_inventory(item_name)
            """)
            
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_recipe_history_date 
                ON recipe_history(cooked_date DESC)
            """)
            
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_shopping_list_purchased 
                ON shopping_list(purchased)
            """)
    
    async def close(self):
        """Close the connection pool"""
        if self.pool:
            await self.pool.close()
    
    # === FRIDGE INVENTORY OPERATIONS ===
    
    async def add_to_fridge(self, item_name: str, quantity: str = None, 
                           unit: str = None, expiry_date: str = None) -> Dict:
        """Add or update item in fridge"""
        async with self.pool.acquire() as conn:
            # Use UPSERT (INSERT ... ON CONFLICT)
            await conn.execute("""
                INSERT INTO fridge_inventory (item_name, quantity, unit, expiry_date, added_date)
                VALUES ($1, $2, $3, $4, NOW())
                ON CONFLICT (item_name) 
                DO UPDATE SET
                    quantity = EXCLUDED.quantity,
                    unit = EXCLUDED.unit,
                    expiry_date = EXCLUDED.expiry_date,
                    added_date = EXCLUDED.added_date
            """, item_name.lower(), quantity, unit, expiry_date)
            
            return {"success": True, "item": item_name, "action": "added/updated"}
    
    async def remove_from_fridge(self, item_name: str) -> Dict:
        """Remove item from fridge"""
        async with self.pool.acquire() as conn:
            result = await conn.execute(
                "DELETE FROM fridge_inventory WHERE item_name = $1",
                item_name.lower()
            )
            return {"success": True, "item": item_name, "action": "removed"}
    
    async def get_fridge_contents(self) -> List[Dict]:
        """Get all items in fridge"""
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT * FROM fridge_inventory ORDER BY added_date DESC"
            )
            return [dict(row) for row in rows]
    
    async def clear_fridge(self) -> Dict:
        """Clear all items from fridge"""
        async with self.pool.acquire() as conn:
            await conn.execute("DELETE FROM fridge_inventory")
            return {"success": True, "action": "cleared"}
    
    async def get_expiring_soon(self, days: int = 3) -> List[Dict]:
        """Get items expiring within specified days"""
        async with self.pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT * FROM fridge_inventory 
                WHERE expiry_date IS NOT NULL 
                AND expiry_date <= CURRENT_DATE + $1
                ORDER BY expiry_date ASC
            """, days)
            return [dict(row) for row in rows]
    
    # === USER PREFERENCES ===
    
    async def set_preference(self, preference_type: str, preference_value: str) -> Dict:
        """Set user preference (diet, allergies, cuisine, etc.)"""
        async with self.pool.acquire() as conn:
            # Use INSERT ... ON CONFLICT DO NOTHING to avoid duplicates
            await conn.execute("""
                INSERT INTO user_preferences (preference_type, preference_value)
                VALUES ($1, $2)
                ON CONFLICT (preference_type, preference_value) DO NOTHING
            """, preference_type, preference_value)
            
            return {"success": True, "preference_type": preference_type, "value": preference_value}
    
    async def get_preferences(self, preference_type: str = None) -> List[Dict]:
        """Get user preferences"""
        async with self.pool.acquire() as conn:
            if preference_type:
                rows = await conn.fetch(
                    "SELECT * FROM user_preferences WHERE preference_type = $1",
                    preference_type
                )
            else:
                rows = await conn.fetch("SELECT * FROM user_preferences")
            
            return [dict(row) for row in rows]
    
    async def remove_preference(self, preference_type: str, preference_value: str) -> Dict:
        """Remove a preference"""
        async with self.pool.acquire() as conn:
            await conn.execute(
                "DELETE FROM user_preferences WHERE preference_type = $1 AND preference_value = $2",
                preference_type, preference_value
            )
            return {"success": True, "removed": preference_value}
    
    # === RECIPE HISTORY ===
    
    async def add_to_history(self, recipe_id: int, recipe_title: str, 
                            rating: int = None, notes: str = None) -> Dict:
        """Record a cooked recipe"""
        async with self.pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO recipe_history (recipe_id, recipe_title, cooked_date, rating, notes)
                VALUES ($1, $2, NOW(), $3, $4)
            """, recipe_id, recipe_title, rating, notes)
            
            return {"success": True, "recipe": recipe_title}
    
    async def get_history(self, limit: int = 20) -> List[Dict]:
        """Get cooking history"""
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT * FROM recipe_history ORDER BY cooked_date DESC LIMIT $1",
                limit
            )
            return [dict(row) for row in rows]
    
    async def get_recipe_stats(self) -> Dict:
        """Get cooking statistics"""
        async with self.pool.acquire() as conn:
            stats = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_recipes,
                    AVG(rating) as avg_rating,
                    COUNT(DISTINCT DATE(cooked_date)) as days_cooked
                FROM recipe_history
                WHERE rating IS NOT NULL
            """)
            return dict(stats) if stats else {}
    
    # === SHOPPING LIST ===
    
    async def add_to_shopping_list(self, item_name: str, quantity: str = None, unit: str = None) -> Dict:
        """Add item to shopping list"""
        async with self.pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO shopping_list (item_name, quantity, unit, added_date)
                VALUES ($1, $2, $3, NOW())
            """, item_name.lower(), quantity, unit)
            
            return {"success": True, "item": item_name}
    
    async def get_shopping_list(self) -> List[Dict]:
        """Get shopping list (unpurchased items)"""
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT * FROM shopping_list WHERE purchased = FALSE ORDER BY added_date"
            )
            return [dict(row) for row in rows]
    
    async def mark_purchased(self, item_id: int) -> Dict:
        """Mark item as purchased"""
        async with self.pool.acquire() as conn:
            await conn.execute(
                "UPDATE shopping_list SET purchased = TRUE WHERE id = $1",
                item_id
            )
            return {"success": True, "item_id": item_id}
    
    async def clear_shopping_list(self) -> Dict:
        """Clear purchased items from shopping list"""
        async with self.pool.acquire() as conn:
            await conn.execute("DELETE FROM shopping_list WHERE purchased = TRUE")
            return {"success": True, "action": "cleared_purchased"}
    
    async def add_missing_ingredients_to_shopping_list(self, ingredients: List[str]) -> Dict:
        """Add multiple ingredients to shopping list at once"""
        async with self.pool.acquire() as conn:
            # Use executemany for batch insert
            await conn.executemany("""
                INSERT INTO shopping_list (item_name, added_date)
                VALUES ($1, NOW())
            """, [(ingredient.lower(),) for ingredient in ingredients])
            
            return {"success": True, "added": len(ingredients)}