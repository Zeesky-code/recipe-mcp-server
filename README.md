# Recipe Assistant MCP Server

A Model Context Protocol (MCP) server that helps you decide what to cook based on what's in your fridge. No UI needed—just natural conversation with AI.

Built with Python, SQLite, and the Spoonacular API. Works with both Gemini CLI and Claude Desktop.

## Features

- **Fridge Inventory Management** - Track what ingredients you have
- **Smart Recipe Suggestions** - Get recipes based on available ingredients
- **Preference Tracking** - Remember dietary restrictions, allergies, and favorite cuisines
- **Cooking History** - Log recipes you've made with ratings and notes
- **Shopping List** - Auto-generate lists for missing ingredients
- **Recipe API Integration** - Access thousands of recipes via Spoonacular
- **Conversational Interface** - Natural language interaction through AI

## Why MCP?
Traditional recipe apps require constant context switching and manual input. With MCP:

- No UI needed - Just chat naturally: "What can I make tonight?"
- Persistent memory - The AI remembers your inventory and preferences
- Model agnostic - Same server works with Claude, Gemini, and any MCP-compatible AI
- Extensible - SQLite backend ready for mobile apps, dashboards, or analytics

## Quick Start

### Prerequisites

- Python 3.10+
- UV (recommended) or pip
- Spoonacular API key (free tier available)
- Gemini CLI or Claude Desktop

### Installation

1. Clone the repository
```bash
git clone https://github.com/Zeesky-code/recipe-mcp-server.git
cd recipe-mcp-server
```

2. Install dependencies
```bash
# With UV (recommended):
uv add mcp aiohttp aiosqlite python-dotenv

# Or with pip:
pip install mcp aiohttp aiosqlite python-dotenv
```

3. Set up environment variables
```bash
echo 'SPOONACULAR_API_KEY=your_api_key_here' > .env
```
Get your free API key at [Spoonacular](https://spoonacular.com/food-api)

4. Test the server
```bash
uv run recipe_mcp_server/server.py
# or
python recipe_mcp_server/server.py
```

## Configuration

### For Gemini CLI
Create or edit `.gemini/settings.json`:
```json
{
  "mcpServers": {
    "recipe-assistant": {
      "command": "uv",
      "args": [
        "--directory",
        "/absolute/path/to/recipe-mcp-server",
        "run",
        "recipe_mcp_server/server.py"
      ],
      "env": {
        "SPOONACULAR_API_KEY": "your_key_here"
      },
      "timeout": 30000,
      "trust": true
    }
  }
}
```
**Important**: Use absolute path, not relative paths like `./` or `~/`

### For Claude Desktop
Edit your Claude config file:
- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "recipe-assistant": {
      "command": "uv",
      "args": [
        "--directory",
        "/absolute/path/to/recipe-mcp-server",
        "run",
        "recipe_mcp_server/server.py"
      ],
      "env": {
        "SPOONACULAR_API_KEY": "your_key_here"
      }
    }
  }
}
```
Restart Claude Desktop after configuration.

## Usage Examples

Once configured, you can have natural conversations:

### Managing Inventory
```
You: I just bought chicken, rice, tomatoes, and onions

AI: Added chicken to fridge.
    Added rice to fridge.
    Added tomatoes to fridge.
    Added onions to fridge.
    
    Want me to suggest some recipes?
```

### Finding Recipes
```
You: What can I make for dinner?

AI: Found 5 recipes:

    1. Jollof Rice (ID: 12345)
       ✓ Uses 3 of your ingredients
       ✗ Missing 2 ingredients
       You have: rice, tomatoes, onions
       You need: bell peppers, tomato paste
    
    2. Chicken Stir Fry (ID: 12346)
       ✓ Uses 4 of your ingredients
       ...
```

### Setting Preferences
```
You: I'm vegetarian and allergic to peanuts

AI: Saved diet preference: vegetarian
    Saved allergy preference: peanuts
    
    I'll filter recipes accordingly!
```

### Shopping Lists
```
You: Add bell peppers and tomato paste to my shopping list

AI: Added bell peppers to shopping list.
    Added tomato paste to shopping list.
```

## Tools

The MCP server exposes 15 tools:

### Fridge Management
- `add_to_fridge` - Add or update ingredients
- `remove_from_fridge` - Remove ingredients
- `get_fridge_contents` - View all ingredients
- `clear_fridge` - Clear all ingredients

### Preferences
- `set_preference` - Set dietary restrictions, allergies, favorite cuisines
- `get_preferences` - View all preferences
- `remove_preference` - Remove a preference

### Recipe Discovery
- `find_recipes_by_ingredients` - Find recipes with available ingredients
- `search_recipes` - Search with filters (cuisine, diet, intolerances)
- `get_recipe_details` - Get full recipe instructions and nutrition

### History & Lists
- `add_to_history` - Log recipes you've cooked
- `get_history` - View cooking history
- `add_to_shopping_list` - Add items to shopping list
- `get_shopping_list` - View shopping list
- `clear_shopping_list` - Clear purchased items

## Project Structure
```
recipe-mcp-server/
├── recipe_mcp_server/
│   ├── __init__.py
│   ├── server.py          # MCP server implementation
│   ├── database.py        # SQLite operations
│   └── recipe_api.py      # Spoonacular API client
├── .env                   # API keys (create this)
├── .gemini/
│   └── settings.json      # Gemini CLI config (create this)
├── pyproject.toml         # Project dependencies
├── README.md
└── LICENSE
```

## Database Schema
The server uses SQLite with four main tables:

- `fridge_inventory` - Ingredients with quantities and expiration dates
- `user_preferences` - Dietary restrictions, allergies, favorite cuisines
- `recipe_history` - Recipes you've cooked with ratings
- `shopping_list` - Items to buy

Data persists in `recipe_assistant.db` in the project directory.

## 🧪 Testing the Server

### Check MCP Connection

**Gemini CLI:**
```bash
gemini chat
> /mcp

# Should show:
# ✅ recipe-assistant - Ready (15 tools)
```

**Claude Desktop:**
Look for the icon in the interface indicating MCP servers are connected.

### Test Tool Execution
Try these commands:
- Add chicken and rice to my fridge
- What's in my fridge?
- I love Nigerian cuisine
- What can I cook tonight?

## Troubleshooting

### Server Won't Connect
Check absolute paths:
```bash
pwd  # Get your current directory
# Use this full path in settings.json
```

Verify API key:
```bash
cat .env
# Should show: SPOONACULAR_API_KEY=your_key
```

Test server directly:
```bash
cd recipe-mcp-server
uv run recipe_mcp_server/server.py
# Should start without errors
```

### API Rate Limits
Spoonacular free tier: 150 requests/day
If you hit limits:
- Responses will include rate limit errors
- Wait 24 hours or upgrade to paid tier
- Consider caching recipe data

### Database Issues
If you get database errors, try resetting:
```bash
rm recipe_assistant.db
# Database will be recreated on next run
```

## 📚 Resources
- [Model Context Protocol Documentation](https://github.com/anthropics/anthropic-cookbook/tree/main/mcp)
- [Gemini CLI MCP Guide](https://github.com/gemini-ai/gemini-cli)
- [Spoonacular API Documentation](https://spoonacular.com/food-api/docs)
- [UV Documentation](https://github.com/astral-sh/uv)

## 📝 License
This project is licensed under the MIT License

## 👨‍💻 Author
Zainab Lawal
- Twitter: [@YourTwitter](https://twitter.com/Zeeskylaw)
- GitHub: [@YourGitHub](https://github.com/Zeesky-code)