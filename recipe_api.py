import aiohttp
from typing import List, Dict, Optional
import json

class RecipeAPIClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.spoonacular.com"
    
    async def find_recipes_by_ingredients(self, ingredients: List[str], 
                                         number: int = 10,
                                         ranking: int = 2,
                                         ignore_pantry: bool = True) -> List[Dict]:
        """
        Find recipes based on available ingredients
        ranking: 1 = maximize used ingredients, 2 = minimize missing ingredients
        """
        url = f"{self.base_url}/recipes/findByIngredients"
        
        params = {
            "apiKey": self.api_key,
            "ingredients": ",".join(ingredients),
            "number": str(number),
            "ranking": str(ranking),
            "ignorePantry": "true" if ignore_pantry else "false"
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    error_text = await response.text()
                    raise Exception(f"API Error {response.status}: {error_text}")
    
    async def get_recipe_information(self, recipe_id: int) -> Dict:
        """Get detailed information about a specific recipe"""
        url = f"{self.base_url}/recipes/{recipe_id}/information"
        
        params = {
            "apiKey": self.api_key,
            "includeNutrition": True
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    error_text = await response.text()
                    raise Exception(f"API Error {response.status}: {error_text}")
    
    async def search_recipes(self, query: str, 
                            cuisine: Optional[str] = None,
                            diet: Optional[str] = None,
                            intolerances: Optional[str] = None,
                            number: int = 10) -> Dict:
        """
        Search recipes with filters
        cuisine: african, asian, american, british, caribbean, chinese, french, german, 
                 greek, indian, italian, japanese, korean, mexican, middle eastern, etc.
        diet: gluten free, ketogenic, vegetarian, vegan, pescetarian, paleo, etc.
        intolerances: dairy, egg, gluten, grain, peanut, seafood, sesame, shellfish, soy, etc.
        """
        url = f"{self.base_url}/recipes/complexSearch"
        
        params = {
            "apiKey": self.api_key,
            "query": query,
            "number": number,
            "addRecipeInformation": True,
            "fillIngredients": True
        }
        
        if cuisine:
            params["cuisine"] = cuisine
        if diet:
            params["diet"] = diet
        if intolerances:
            params["intolerances"] = intolerances
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    error_text = await response.text()
                    raise Exception(f"API Error {response.status}: {error_text}")
    
    async def get_random_recipes(self, tags: Optional[str] = None, number: int = 1) -> Dict:
        """Get random recipes, optionally filtered by tags"""
        url = f"{self.base_url}/recipes/random"
        
        params = {
            "apiKey": self.api_key,
            "number": number
        }
        
        if tags:
            params["tags"] = tags
        
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    error_text = await response.text()
                    raise Exception(f"API Error {response.status}: {error_text}")
    
    def format_recipe_summary(self, recipe_data: Dict) -> str:
        """Format recipe data into a readable summary"""
        if "title" not in recipe_data:
            return "No recipe data available"
        
        summary = f"**{recipe_data['title']}**\n\n"
        
        if "image" in recipe_data:
            summary += f"Image: {recipe_data['image']}\n\n"
        
        if "readyInMinutes" in recipe_data:
            summary += f"Ready in: {recipe_data['readyInMinutes']} minutes\n"
        
        if "servings" in recipe_data:
            summary += f"Servings: {recipe_data['servings']}\n\n"
        
        if "usedIngredients" in recipe_data:
            summary += "**Ingredients you have:**\n"
            for ing in recipe_data["usedIngredients"]:
                summary += f"  - {ing['original']}\n"
            summary += "\n"
        
        if "missedIngredients" in recipe_data:
            summary += "🛒 **Ingredients you need:**\n"
            for ing in recipe_data["missedIngredients"]:
                summary += f"  - {ing['original']}\n"
            summary += "\n"
        
        if "instructions" in recipe_data and recipe_data["instructions"]:
            summary += f"**Instructions:**\n{recipe_data['instructions']}\n\n"
        elif "analyzedInstructions" in recipe_data and recipe_data["analyzedInstructions"]:
            summary += "**Instructions:**\n"
            for instruction_set in recipe_data["analyzedInstructions"]:
                for step in instruction_set.get("steps", []):
                    summary += f"{step['number']}. {step['step']}\n"
            summary += "\n"
        
        if "sourceUrl" in recipe_data:
            summary += f"Full recipe: {recipe_data['sourceUrl']}\n"
        
        return summary