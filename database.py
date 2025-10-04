import aiosqlite
import json
from datetime import datetime
from typing import List, Dict, Optional

class RecipeDatabase:
    def __init__(self, db_path: str = "recipe_assistant.db"):
        self.db_path = db_path
    
    async def initialize(self):
        """Create database tables if they don't exist"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS fridge_inventory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    item_name TEXT NOT NULL UNIQUE,
                    quantity TEXT,
                    unit TEXT,
                    expiry_date TEXT,
                    added_date TEXT NOT NULL
                )
            """)
            
            await db.execute("""
                CREATE TABLE IF NOT EXISTS user_preferences (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    preference_type TEXT NOT NULL,
                    preference_value TEXT NOT NULL
                )
            """)
            
            await db.execute("""
                CREATE TABLE IF NOT EXISTS recipe_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    recipe_id INTEGER NOT NULL,
                    recipe_title TEXT NOT NULL,
                    cooked_date TEXT NOT NULL,
                    rating INTEGER,
                    notes TEXT
                )
            """)
            
            # Shopping list table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS shopping_list (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    item_name TEXT NOT NULL,
                    quantity TEXT,
                    unit TEXT,
                    added_date TEXT NOT NULL,
                    purchased INTEGER DEFAULT 0
                )
            """)
            
            await db.commit()
    
    # === FRIDGE INVENTORY OPERATIONS ===
    
    async def add_to_fridge(self, item_name: str, quantity: str = None, 
                           unit: str = None, expiry_date: str = None) -> Dict:
        """Add or update item in fridge"""
        async with aiosqlite.connect(self.db_path) as db:
            added_date = datetime.now().isoformat()
            
            cursor = await db.execute(
                "SELECT id FROM fridge_inventory WHERE item_name = ?",
                (item_name.lower(),)
            )
            existing = await cursor.fetchone()
            
            if existing:
                await db.execute("""
                    UPDATE fridge_inventory 
                    SET quantity = ?, unit = ?, expiry_date = ?, added_date = ?
                    WHERE item_name = ?
                """, (quantity, unit, expiry_date, added_date, item_name.lower()))
            else:
                await db.execute("""
                    INSERT INTO fridge_inventory (item_name, quantity, unit, expiry_date, added_date)
                    VALUES (?, ?, ?, ?, ?)
                """, (item_name.lower(), quantity, unit, expiry_date, added_date))
            
            await db.commit()
            return {"success": True, "item": item_name, "action": "updated" if existing else "added"}
    
    async def remove_from_fridge(self, item_name: str) -> Dict:
        """Remove item from fridge"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "DELETE FROM fridge_inventory WHERE item_name = ?",
                (item_name.lower(),)
            )
            await db.commit()
            return {"success": True, "item": item_name, "action": "removed"}
    
    async def get_fridge_contents(self) -> List[Dict]:
        """Get all items in fridge"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM fridge_inventory ORDER BY added_date DESC"
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def clear_fridge(self) -> Dict:
        """Clear all items from fridge"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM fridge_inventory")
            await db.commit()
            return {"success": True, "action": "cleared"}
    
    # === USER PREFERENCES ===
    
    async def set_preference(self, preference_type: str, preference_value: str) -> Dict:
        """Set user preference (diet, allergies, cuisine, etc.)"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT id FROM user_preferences WHERE preference_type = ? AND preference_value = ?",
                (preference_type, preference_value)
            )
            existing = await cursor.fetchone()
            
            if not existing:
                await db.execute(
                    "INSERT INTO user_preferences (preference_type, preference_value) VALUES (?, ?)",
                    (preference_type, preference_value)
                )
                await db.commit()
            
            return {"success": True, "preference_type": preference_type, "value": preference_value}
    
    async def get_preferences(self, preference_type: str = None) -> List[Dict]:
        """Get user preferences"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            
            if preference_type:
                cursor = await db.execute(
                    "SELECT * FROM user_preferences WHERE preference_type = ?",
                    (preference_type,)
                )
            else:
                cursor = await db.execute("SELECT * FROM user_preferences")
            
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def remove_preference(self, preference_type: str, preference_value: str) -> Dict:
        """Remove a preference"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "DELETE FROM user_preferences WHERE preference_type = ? AND preference_value = ?",
                (preference_type, preference_value)
            )
            await db.commit()
            return {"success": True, "removed": preference_value}
    
    # === RECIPE HISTORY ===
    
    async def add_to_history(self, recipe_id: int, recipe_title: str, 
                            rating: int = None, notes: str = None) -> Dict:
        """Record a cooked recipe"""
        async with aiosqlite.connect(self.db_path) as db:
            cooked_date = datetime.now().isoformat()
            await db.execute("""
                INSERT INTO recipe_history (recipe_id, recipe_title, cooked_date, rating, notes)
                VALUES (?, ?, ?, ?, ?)
            """, (recipe_id, recipe_title, cooked_date, rating, notes))
            await db.commit()
            return {"success": True, "recipe": recipe_title}
    
    async def get_history(self, limit: int = 20) -> List[Dict]:
        """Get cooking history"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM recipe_history ORDER BY cooked_date DESC LIMIT ?",
                (limit,)
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    # === SHOPPING LIST ===
    
    async def add_to_shopping_list(self, item_name: str, quantity: str = None, unit: str = None) -> Dict:
        """Add item to shopping list"""
        async with aiosqlite.connect(self.db_path) as db:
            added_date = datetime.now().isoformat()
            await db.execute("""
                INSERT INTO shopping_list (item_name, quantity, unit, added_date)
                VALUES (?, ?, ?, ?)
            """, (item_name.lower(), quantity, unit, added_date))
            await db.commit()
            return {"success": True, "item": item_name}
    
    async def get_shopping_list(self) -> List[Dict]:
        """Get shopping list"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM shopping_list WHERE purchased = 0 ORDER BY added_date"
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def mark_purchased(self, item_id: int) -> Dict:
        """Mark item as purchased"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE shopping_list SET purchased = 1 WHERE id = ?",
                (item_id,)
            )
            await db.commit()
            return {"success": True, "item_id": item_id}
    
    async def clear_shopping_list(self) -> Dict:
        """Clear shopping list"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("DELETE FROM shopping_list WHERE purchased = 1")
            await db.commit()
            return {"success": True, "action": "cleared_purchased"}