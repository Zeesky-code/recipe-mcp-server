#!/usr/bin/env python3
import asyncio
import os
from typing import Any
from mcp.server import Server
from mcp.types import Tool, TextContent
from dotenv import load_dotenv
import json

from database import RecipeDatabase
from recipe_api import RecipeAPIClient

# Load environment variables
load_dotenv()

# Initialize components
db = RecipeDatabase()
api_client = RecipeAPIClient(os.getenv("SPOONACULAR_API_KEY"))

# Create MCP server
app = Server("recipe-assistant")

@app.list_tools()
async def list_tools() -> list[Tool]:
    """List available tools"""
    return [
        Tool(
            name="add_to_fridge",
            description="Add or update an item in the fridge inventory. Use this when user mentions they have ingredients or bought groceries.",
            inputSchema={
                "type": "object",
                "properties": {
                    "item_name": {
                        "type": "string",
                        "description": "Name of the ingredient/item"
                    },
                    "quantity": {
                        "type": "string",
                        "description": "Quantity (optional, e.g., '2', '500')"
                    },
                    "unit": {
                        "type": "string",
                        "description": "Unit of measurement (optional, e.g., 'pieces', 'grams', 'cups')"
                    },
                    "expiry_date": {
                        "type": "string",
                        "description": "Expiry date in YYYY-MM-DD format (optional)"
                    }
                },
                "required": ["item_name"]
            }
        ),
        Tool(
            name="remove_from_fridge",
            description="Remove an item from the fridge inventory. Use when user says they used up or discarded an ingredient.",
            inputSchema={
                "type": "object",
                "properties": {
                    "item_name": {
                        "type": "string",
                        "description": "Name of the ingredient/item to remove"
                    }
                },
                "required": ["item_name"]
            }
        ),
        Tool(
            name="get_fridge_contents",
            description="Get all items currently in the fridge. Use this to see what ingredients the user has available.",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        ),
        Tool(
            name="clear_fridge",
            description="Clear all items from the fridge inventory. Use with caution.",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        ),
        Tool(
            name="set_preference",
            description="Set a user preference such as dietary restrictions, allergies, favorite cuisines, or dislikes.",
            inputSchema={
                "type": "object",
                "properties": {
                    "preference_type": {
                        "type": "string",
                        "description": "Type of preference: 'diet' (vegetarian, vegan, etc.), 'allergy', 'cuisine' (Nigerian, Italian, etc.), 'dislike'",
                        "enum": ["diet", "allergy", "cuisine", "dislike"]
                    },
                    "preference_value": {
                        "type": "string",
                        "description": "The preference value (e.g., 'vegetarian', 'peanuts', 'Nigerian', 'mushrooms')"
                    }
                },
                "required": ["preference_type", "preference_value"]
            }
        ),
        Tool(
            name="get_preferences",
            description="Get user preferences (dietary restrictions, allergies, favorite cuisines, dislikes).",
            inputSchema={
                "type": "object",
                "properties": {
                    "preference_type": {
                        "type": "string",
                        "description": "Filter by preference type (optional): 'diet', 'allergy', 'cuisine', 'dislike'"
                    }
                }
            }
        ),
        Tool(
            name="remove_preference",
            description="Remove a user preference.",
            inputSchema={
                "type": "object",
                "properties": {
                    "preference_type": {
                        "type": "string",
                        "description": "Type of preference to remove"
                    },
                    "preference_value": {
                        "type": "string",
                        "description": "The preference value to remove"
                    }
                },
                "required": ["preference_type", "preference_value"]
            }
        ),
        Tool(
            name="find_recipes_by_ingredients",
            description="Find recipes based on ingredients currently in the fridge. This is the main tool for suggesting what to cook!",
            inputSchema={
                "type": "object",
                "properties": {
                    "ingredients": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of ingredients to use (usually from fridge)"
                    },
                    "number": {
                        "type": "integer",
                        "description": "Number of recipes to return (default: 5)"
                    }
                },
                "required": ["ingredients"]
            }
        ),
        Tool(
            name="get_recipe_details",
            description="Get detailed information about a specific recipe including full instructions, nutrition, etc.",
            inputSchema={
                "type": "object",
                "properties": {
                    "recipe_id": {
                        "type": "integer",
                        "description": "The recipe ID from previous search results"
                    }
                },
                "required": ["recipe_id"]
            }
        ),
        Tool(
            name="search_recipes",
            description="Search for recipes with specific criteria (cuisine type, diet, etc.). Use when user wants specific types of dishes.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query (e.g., 'pasta', 'chicken soup', 'jollof rice')"
                    },
                    "cuisine": {
                        "type": "string",
                        "description": "Cuisine type: african, nigerian, asian, indian, italian, mexican, etc."
                    },
                    "diet": {
                        "type": "string",
                        "description": "Diet type: vegetarian, vegan, gluten free, ketogenic, etc."
                    },
                    "intolerances": {
                        "type": "string",
                        "description": "Food intolerances: dairy, egg, gluten, peanut, soy, etc."
                    },
                    "number": {
                        "type": "integer",
                        "description": "Number of recipes to return (default: 5)"
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="add_to_history",
            description="Record that user cooked a recipe. Use this when they mention they made something.",
            inputSchema={
                "type": "object",
                "properties": {
                    "recipe_id": {
                        "type": "integer",
                        "description": "Recipe ID"
                    },
                    "recipe_title": {
                        "type": "string",
                        "description": "Recipe title/name"
                    },
                    "rating": {
                        "type": "integer",
                        "description": "Rating out of 5 (optional)",
                        "minimum": 1,
                        "maximum": 5
                    },
                    "notes": {
                        "type": "string",
                        "description": "Any notes about the recipe (optional)"
                    }
                },
                "required": ["recipe_id", "recipe_title"]
            }
        ),
        Tool(
            name="get_history",
            description="Get user's cooking history - what they've made before and ratings.",
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of recent recipes to return (default: 20)"
                    }
                }
            }
        ),
        Tool(
            name="add_to_shopping_list",
            description="Add item to shopping list. Use when user needs to buy missing ingredients.",
            inputSchema={
                "type": "object",
                "properties": {
                    "item_name": {
                        "type": "string",
                        "description": "Item to add to shopping list"
                    },
                    "quantity": {
                        "type": "string",
                        "description": "Quantity (optional)"
                    },
                    "unit": {
                        "type": "string",
                        "description": "Unit (optional)"
                    }
                },
                "required": ["item_name"]
            }
        ),
        Tool(
            name="get_shopping_list",
            description="Get current shopping list.",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        ),
        Tool(
            name="clear_shopping_list",
            description="Clear purchased items from shopping list.",
            inputSchema={
                "type": "object",
                "properties": {}
            }
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """Handle tool calls"""
    try:
        # Fridge operations
        if name == "add_to_fridge":
            result = await db.add_to_fridge(**arguments)
            return [TextContent(type="text", text=json.dumps(result, indent=2))]
        
        elif name == "remove_from_fridge":
            result = await db.remove_from_fridge(**arguments)
            return [TextContent(type="text", text=json.dumps(result, indent=2))]
        
        elif name == "get_fridge_contents":
            result = await db.get_fridge_contents()
            return [TextContent(type="text", text=json.dumps(result, indent=2))]
        
        elif name == "clear_fridge":
            result = await db.clear_fridge()
            return [TextContent(type="text", text=json.dumps(result, indent=2))]
        
        # Preferences
        elif name == "set_preference":
            result = await db.set_preference(**arguments)
            pref_type = arguments['preference_type']
            pref_value = arguments['preference_value']
            return [TextContent(type="text", text=f"Saved {pref_type} preference: {pref_value}")]
        
        elif name == "get_preferences":
            result = await db.get_preferences(arguments.get("preference_type"))
            if not result:
                return [TextContent(type="text", text="No preferences set.")]
            
            prefs_by_type = {}
            for pref in result:
                ptype = pref['preference_type']
                if ptype not in prefs_by_type:
                    prefs_by_type[ptype] = []
                prefs_by_type[ptype].append(pref['preference_value'])
            
            msg_parts = ["Your preferences:"]
            for ptype, values in prefs_by_type.items():
                msg_parts.append(f"{ptype.title()}: {', '.join(values)}")
            
            return [TextContent(type="text", text="\n".join(msg_parts))]
        
        elif name == "remove_preference":
            result = await db.remove_preference(**arguments)
            return [TextContent(type="text", text=f"Removed {arguments['preference_value']} from {arguments['preference_type']} preferences.")]
        
        # Recipe API operations
        elif name == "find_recipes_by_ingredients":
            if not arguments:
                fridge_contents = await db.get_fridge_contents()
                if not fridge_contents:
                    return [TextContent(type="text", text="Your fridge is empty! Please add some ingredients first.")]
                ingredients = [item["item_name"] for item in fridge_contents]
            else:
                ingredients = arguments.get("ingredients", [])
            
            # Handle various input formats
            if isinstance(ingredients, str):
                ingredients = [ingredients]
            elif isinstance(ingredients, bool):
                return [TextContent(type="text", text="Please specify ingredients or add some to your fridge first.")]
            elif not ingredients:
                fridge_contents = await db.get_fridge_contents()
                if not fridge_contents:
                    return [TextContent(type="text", text="Your fridge is empty! Please add some ingredients first.")]
                ingredients = [item["item_name"] for item in fridge_contents]
            
            # Ensure all ingredients are strings
            ingredients = [str(ing).strip() for ing in ingredients if ing]
            
            if not ingredients:
                return [TextContent(type="text", text="No valid ingredients provided. Please specify some ingredients.")]
            
            print(f"Searching recipes with ingredients: {ingredients}")
            
            recipes = await api_client.find_recipes_by_ingredients(
                ingredients=ingredients,
                number=int(arguments.get("number", 5))
            )
            # Format the response
            if not recipes:
                return [TextContent(type="text", text="No recipes found with those ingredients.")]
                
            msg_parts = [f"Found {len(recipes)} recipes:\n"]
            for i, recipe in enumerate(recipes, 1):
                msg_parts.append(f"\n{i}. **{recipe['title']}** (ID: {recipe['id']})")
                msg_parts.append(f"   ✓ Uses {recipe.get('usedIngredientCount', 0)} of your ingredients")
                msg_parts.append(f"   ✗ Missing {recipe.get('missedIngredientCount', 0)} ingredients")
                
                used_ingredients = [ing["original"] for ing in recipe.get("usedIngredients", [])]
                if used_ingredients:
                    msg_parts.append(f"   You have: {', '.join(used_ingredients)}")
                
                missed_ingredients = [ing["original"] for ing in recipe.get("missedIngredients", [])]
                if missed_ingredients:
                    msg_parts.append(f"   You need: {', '.join(missed_ingredients)}")
            
            msg_parts.append("\nTo get the full recipe details and instructions, just ask me about any of these recipes!")
            return [TextContent(type="text", text="\n".join(msg_parts))]
        
        elif name == "get_recipe_details":
            recipe = await api_client.get_recipe_information(arguments["recipe_id"])
            summary = api_client.format_recipe_summary(recipe)
            return [TextContent(type="text", text=summary)]
        
        elif name == "search_recipes":
            result = await api_client.search_recipes(
                query=arguments["query"],
                cuisine=arguments.get("cuisine"),
                diet=arguments.get("diet"),
                intolerances=arguments.get("intolerances"),
                number=arguments.get("number", 5)
            )
            # Format the response
            recipes = result.get("results", [])
            if not recipes:
                return [TextContent(type="text", text=f"No recipes found for '{arguments['query']}'.")]
            
            msg_parts = [f"Found {len(recipes)} recipes for '{arguments['query']}':\n"]
            for i, recipe in enumerate(recipes, 1):
                msg_parts.append(f"\n{i}. **{recipe['title']}** (ID: {recipe['id']})")
                
                details = []
                if recipe.get('readyInMinutes'):
                    details.append(f"{recipe['readyInMinutes']} min")
                if recipe.get('servings'):
                    details.append(f"{recipe['servings']} servings")
                
                if details:
                    msg_parts.append(f"   {' • '.join(details)}")
                
                if recipe.get('sourceUrl'):
                    msg_parts.append(f"   🔗 {recipe['sourceUrl']}")
            
            msg_parts.append("\nTo get the full recipe details and instructions, just ask me about any of these recipes!")
            return [TextContent(type="text", text="\n".join(msg_parts))]
        
        # History
        elif name == "add_to_history":
            result = await db.add_to_history(**arguments)
            return [TextContent(type="text", text=json.dumps(result, indent=2))]
        
        elif name == "get_history":
            result = await db.get_history(arguments.get("limit", 20))
            return [TextContent(type="text", text=json.dumps(result, indent=2))]
        
        # Shopping list
        elif name == "add_to_shopping_list":
            result = await db.add_to_shopping_list(**arguments)
            return [TextContent(type="text", text=json.dumps(result, indent=2))]
        
        elif name == "get_shopping_list":
            result = await db.get_shopping_list()
            return [TextContent(type="text", text=json.dumps(result, indent=2))]
        
        elif name == "clear_shopping_list":
            result = await db.clear_shopping_list()
            return [TextContent(type="text", text=json.dumps(result, indent=2))]
        
        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]
    
    except Exception as e:
        return [TextContent(type="text", text=f"Error: {str(e)}")]

async def main():
    """Main entry point"""
    await db.initialize()
    
    try:
        # Run the server
        from mcp.server.stdio import stdio_server
        async with stdio_server() as (read_stream, write_stream):
            await app.run(
                read_stream,
                write_stream,
                app.create_initialization_options()
            )
    finally:
        # Clean up connection pool
        await db.close()

if __name__ == "__main__":
    asyncio.run(main())