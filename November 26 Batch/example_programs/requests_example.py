# pip3 install requests
import json

import requests

url = "https://jsonplaceholder.typicode.com/posts"
# method = get

response = requests.get(url)

response.raise_for_status() # any error, it will raise the error

print(response.status_code)
data = response.json()

with open("response1.json", "w") as file:
    file.write(json.dumps(data, indent=4))


##### post

url = "https://jsonplaceholder.typicode.com/posts"
# method = post

headers = {
    'accept': 'application/json, text/plain, */*',
    'api-key': 'seghfdiukehwbsiDUKJFWIUSDY84WEDJ',
}

body = {
    "prompt": "hello, how are you?",
    "model": "gemini"
}

response = requests.post(url, headers=headers, json=body)

response.raise_for_status() # any error, it will raise the error

print(response.status_code)
data = response.json()

with open("response2.json", "w") as file:
    file.write(json.dumps(data, indent=4))