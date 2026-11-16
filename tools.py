from datetime import datetime
import requests
import json
from Utilities.utilities import log
from rag import search

def get_current_time():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def get_city_weather(city):
    # Placeholder implementation for getting city weather
    response = requests.get(f"https://wttr.in/{city}?format=3",timeout=10);
    response.raise_for_status()  # Raise an exception for HTTP errors
    return response.text;

def get_current_location():
    # Placeholder implementation for getting current location
    return "New York, USA"

def search_knowledge_base(query):
    result = search(query,top_k=3)
    log(f"knowledge_search:{query}")

    for r in result:
        log(f"   {r['score']:.2f} - {r['source']} - {r['size']} characters)")


    blocks=[]

    for r in result:
        sourcefileName=r['source']
        chunkId=r['chunk_id']
        chunkText=r['text']

        header = f"[{sourcefileName} #{chunkId}]"
        block = f"{header}\n{chunkText}"
        blocks.append(block)

    return "\n\n".join(blocks)




TOOLS = [
            {
            "type" : "function",
            "function" : {
                    "name" : "get_current_time",
                    "description" : "Returns the current date and time as a formatted string.",
                    "parameters" : {"type" : "object", "properties" : {}},
                }
            } 
              ,
            {
            "type" : "function",
            "function" : {
                    "name" : "get_city_weather",
                    "description" : "Returns the live weather information for a given city.",
                    "parameters" : {"type" : "object", "properties" : {"city" : {"type" : "string", "description" : "The name of the city for which to get weather information."}}},
                    "required" : ["city"]
                }
            }
             ,
             {
            "type" : "function",
            "function" : {
                    "name" : "get_current_location",
                    "description" : "Returns the current location of the user.",
                    "parameters" : {"type" : "object", "properties" : {}},
                }
             },
             {
        "type": "function",
        "function": {
            "name": "search_knowledge_base",
            "description" : "Searches the Zorvex Technologies company knowledge base: leave, medical, HR, hiring, tech, incident "
                            "reports and travel expense policies. Use it for any question about company policies or documents. "
                            "Returns the most relevant passages with their source.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The user's question, rewritten as a short, self-contained search query.",
                    }
                },
                "required": ["query"],
            },
        },
    },
]

FUNCTION_NAME_TO_FUNCTION_MAP={
    "get_current_time" : get_current_time,
    "get_city_weather" : get_city_weather,
    "get_current_location" : get_current_location,
    "search_knowledge_base" : search_knowledge_base
}


def run_tool_call(tool_call):
    func_name = tool_call.function.name
    func_args = {}
    try:
        func_args = json.loads(tool_call.function.arguments or "{}")
        log(f"   {func_name} ({func_args})")
        fn = FUNCTION_NAME_TO_FUNCTION_MAP[func_name]
        result = fn(**func_args)
    except Exception as e:
        result=f"Error executing function '{func_name}': {str(e)}"

    log(f"   Result: {result}")
    return result