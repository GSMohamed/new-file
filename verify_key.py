
import os
from openai import OpenAI
import sys

# New Key
new_key = "AIzaSyB4wjylhdbwZw_qTzfTdIjfJVmB7KLbK50"

try:
    client = OpenAI(
        api_key=new_key,
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
    )
    
    response = client.chat.completions.create(
        model="gemini-2.0-flash",
        messages=[
            {"role": "user", "content": "Hello, are you active?"}
        ]
    )
    print(f"Success: {response.choices[0].message.content}")
except Exception as e:
    print(f"Failed: {e}")
