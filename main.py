import os, json
from dotenv import load_dotenv
from openai import OpenAI

from tools.math_tools import add
from tools.weather_tools import get_weather

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

SYSTEM_PROMPT = (
    "You are a helpful assistant. "
    "Use tools when needed. "
    "If the user asks about math addition, call add. "
    "If the user asks for weather in a city, call get_weather. "
    "Otherwise, answer normally."
)

# Tool specs (JSON schema) for Chat Completions API
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "add",
            "description": "Add two numbers and return their sum.",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number", "description": "First number"},
                    "b": {"type": "number", "description": "Second number"},
                },
                "required": ["a", "b"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get the current weather for a given city name.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "City name, e.g., Lahore"},
                },
                "required": ["city"],
                "additionalProperties": False,
            },
        },
    },
]

def call_tool(name: str, args: dict) -> str:
    """Dispatch to the correct Python function and return stringified result."""
    try:
        if name == "add":
            return str(add(**args))
        if name == "get_weather":
            return str(get_weather(**args))
        return f"Unknown tool: {name}"
    except Exception as e:
        return f"Tool error: {e}"

def chat_once(user_text: str) -> str:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_text},
    ]

    # 1) Ask the model; let it decide tool usage
    first = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        tools=TOOLS,
        tool_choice="auto",
    )
    msg = first.choices[0].message

    # 2) If it wants to call tools, execute them and send results back
    if msg.tool_calls:
        for tc in msg.tool_calls:
            fn = tc.function
            args = json.loads(fn.arguments or "{}")
            result = call_tool(fn.name, args)

            messages.append(
                {
                    "role": "assistant",
                    "content": msg.content or "",
                    "tool_calls": [tc],
                }
            )
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "name": fn.name,
                    "content": result,
                }
            )

        # 3) Final answer after tool outputs
        final = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
        )
        return final.choices[0].message.content or ""
    else:
        # No tool needed
        return msg.content or ""

if __name__ == "__main__":
    print("🤖 Multi-Tool Agent ready! (type 'exit' to quit)")
    while True:
        q = input("You: ").strip()
        if q.lower() in {"exit", "quit"}:
            print("Agent: Bye!")
            break
        print("Agent:", chat_once(q))
