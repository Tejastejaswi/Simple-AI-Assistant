import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client=OpenAI(
     base_url=os.getenv("BASE_URL"),
     api_key=os.getenv("API_KEY"),
    
      )


stream = client.chat.completions.create(
    model=os.getenv("MODEL"),
    messages=[{
        "role": "user",
        "content": "what is an API . explain it in 100 words ",
    }]  ,
    stream=True
)   

for chunk in stream:
    peice = chunk.choices[0].delta.content
    if peice:
        print(peice , end="" , flush=True)
    
       