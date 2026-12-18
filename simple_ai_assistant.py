
import json
from types import SimpleNamespace

from openai import OpenAI
from dotenv import load_dotenv
import os

from code_snippet.memory import load_chat , list_chats, save_chat 
from tools import TOOLS , FUNCTION_NAME_TO_FUNCTION_MAP ,run_tool_call


from Utilities.utilities import log

 

load_dotenv()

client  = OpenAI(
        base_url=os.getenv("BASE_URL"),
        api_key=os.getenv("API_KEY")
    )



SYSTEM_MESSAGE =  {
        "role": "system",
        "content": (
            "You are a helpful, humble assistant for Zorvex Technologies employees. "
            "Answer general questions (programming, science, advice) from your own knowledge. "
            "Use get_current_time, get_city_weather and get_user_city only for the current time, the weather, or the user's city. "
            "For ANY question about Zorvex policies, benefits, leave, medical cover, HR, hiring, tech processes, incident reports or travel expenses, "
            "you MUST first call search_knowledge_base. "
            "Answer company questions ONLY from the text that search_knowledge_base returns. Do not use outside knowledge for company facts. "
            "After the answer, cite the source like (leave_policy.txt #3). "
            "If the returned text does not contain the answer, say exactly: I could not find this in the knowledge base. "
            "Keep answers under 100 words."
        ),
    }

messages = [
    #This is the system message that sets the behavior of the assistant. You can modify it to change how the assistant responds.
    SYSTEM_MESSAGE
]
MAX_STEPS = 5  # Maximum number of steps the assistant can take to respond to a user query.

payload = []

#print the saves chats in a numbered list with their titles and message counts. The user can select a chat to continue or start a new one.
def show_chat(chats):
    """
    Display a list of previous chat sessions with their titles and message counts.
    """
    print("Previous Chats:")
    for i, chat in enumerate(chats):
        print(f"{i + 1}. {chat['title']} ({chat['count']} messages) - {chat['path']}")


def stream_chat(history):
    """
    Stream chat completions from the model, handling tool calls as they come in.
    """
    stream = client.chat.completions.create(
        model=os.getenv("MODEL"),
        messages=history,
        tools=TOOLS,
        stream=True
    )

    full_response = ""
    calls = {}
    label_printed = False

    try:
        for chunk in stream:
            if not chunk.choices:
                continue;
            delta = chunk.choices[0].delta
            #Content Streaming
            if delta.content:
                if not label_printed:
                    print("Assistant: ", end="", flush=True)
                    label_printed = True
                print(delta.content, end="", flush=True)
                full_response += delta.content

            #Tool Call Streaming
            for tc in (delta.tool_calls or []):
                obj = calls.setdefault(
                    tc.index ,
                    SimpleNamespace(
                        id=None,
                        function=SimpleNamespace(
                        name="",
                        arguments=""
                        )
                    )
            )
                
                if tc.id:
                    obj.id = tc.id
                if tc.function and tc.function.name:
                    obj.function.name += tc.function.name
                if tc.function and tc.function.arguments:
                    obj.function.arguments += tc.function.arguments
    except KeyboardInterrupt:
        print("\nStreaming interrupted by user.\n {STOPPED  BY YOU}")
        calls={}



    if label_printed:
        print(flush=True)
    
    call_list=[];

    for key in sorted(calls):
        call_list.append(calls[key])

    return full_response , call_list

# Print the saved chats as a numbered list
def show_chats(chats):
    chat_number = 1
    for chat in chats:
        title = chat["title"]
        count = chat["count"]
        updated = chat["updated"]

        print(f"{chat_number}. {title} - {count} messages (Last updated: {updated})")
        chat_number += 1
def build_tool_calls_payload(tool_calls):
    """
    Converts our collected tool calls into the dict format
    that the API expects inside an assistant message.
    """

    payload = []

    for tool_call in tool_calls:
        tool_call_dict = {
            "id": tool_call.id,
            "type": "function",
            "function": {
                "name": tool_call.function.name,
                "arguments": tool_call.function.arguments,
            },
        }
        payload.append(tool_call_dict)

    return payload
    
    
"""Before starting the chat loop, we can optionally load previous chat history from a file.
This allows the assistant to remember past conversations and provide more contextually relevant responses.

"""
chat_file_path = None
existing_chats = list_chats()

if existing_chats:
    last_chat = existing_chats[0]
    answer = input(f"Continue your last chat \"{last_chat['title']}\"? (y/n): ")

    if answer == "y":
        data = load_chat(last_chat["path"])
    if data is not None:
        messages.extend(data["messages"])
        chat_file_path = last_chat["path"]
        print(f"Resumed: {last_chat['title']} ({len(data['messages'])} messages)")



while True:
    user_input = input("enter your prompt: ")

    if user_input.lower() in ["exit" , "quit" , "bye"] :
        break;

    command = user_input.strip().lower()

    if command == "/new":
        messages = [SYSTEM_MESSAGE]
        chat_file_path = None
        print("Started a new chat session. Older messages have been saved.")
        continue

    if command == "/chats":
        chats = list_chats()
        if not chats:
            print("No previous chats found.")
        else:
            show_chats(chats)
        continue

    if command == "/resume":
        chats = list_chats()
        if not chats:
            print("No previous chats found.")
            continue

        show_chats(chats)
        choice = input("Enter the number of the chat to resume: ")
        choice = choice.strip()
        if not choice:
            print("No selection made. Continuing with the current chat.")
            continue
        try:
            choice_index = int(choice) - 1
            if 0 <= choice_index < len(chats) or not choice.isdigit():
                picked_chat = chats[choice_index]
                data = load_chat(picked_chat["path"])
                if data is not None:
                    messages.extend(data["messages"])
                    chat_file_path = picked_chat["path"]
                    print(f"Resumed: {picked_chat['title']} ({len(data['messages'])} messages)")
                else:
                    print(f"Failed to load chat from {picked_chat['path']}.")
            else:
                print("Invalid selection.")
        except ValueError:
            print("Please enter a valid number.")
        continue



    messages.append({
        "role": "user",
        "content": user_input
    })


    for step in range(MAX_STEPS):
        full_response , tool_calls = stream_chat(messages) 
        # msg=response.choices[0].delta

        if not tool_calls:
            messages.append({
                "role": "assistant",
                "content": full_response
            });
            break
        log(f"Step {step+1} : model requested {len(tool_calls)} tool calls.")

        messages.append({
            "role": "assistant",
            "content": full_response,
            "tool_calls":build_tool_calls_payload(tool_calls)
        })


       
        for tool_call in tool_calls:
            result = run_tool_call(tool_call)
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": str(result)
            })
    else:
       fallback="Sorry I couldn't finisg this within the allowed steps."
       messages.append({
            "role": "assistant",
            "content": fallback
       })
       print("Assistant: " + fallback)
       chat_file_path = save_chat(chat_file_path, messages[1:])
       continue

    chat_file_path = save_chat(chat_file_path, messages[1:])

   


        

