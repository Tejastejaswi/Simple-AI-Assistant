import os
import json
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

CHAT_FOLDER = os.getenv("CHAT_FOLDER")

def save_chat(path, messages):
    os.makedirs(CHAT_FOLDER, exist_ok=True)
    if path is None:
        fileName = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        path = os.path.join(CHAT_FOLDER, f"{fileName}.json")

    data = {
        "title": messages[0]["content"][:40] if messages else "Untitled",
        "updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "messages": messages
    }

    temp_path = path + ".tmp"

    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    os.replace(temp_path, path)

    return path;


    

def load_chat(file_path):
    """
    Load chat history from a JSON file.
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data
    except Exception as e:
        print(f"Error loading chat from {file_path}: {e}")
        return None


def list_chats():
    """
    List all chat history files in the chat history folder.
    """
    if not os.path.exists(CHAT_FOLDER):
        return []
    chats=[]
    for chat_file_name in os.listdir(CHAT_FOLDER):
        if not chat_file_name.endswith(".json"):
            continue
        path = os.path.join(CHAT_FOLDER, chat_file_name)
        data=load_chat(path)
        if data is None:
            print(f"Failed to load chat from {path}. Skipping.")
            continue
        chats.append({
            "path": path,
            "title": data.get("title", "Untitled"),
            "updated": data.get("updated", "Unknown"),
            "count":len(data["messages"])
        })

    chats.sort(key=lambda x: x["updated"], reverse=True)
    return chats