"""Optional direct API adapters; credentials supplied only at runtime."""
import json
import os
from urllib.request import Request, urlopen
from urllib.parse import urlencode, quote

def request(url, headers=None, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    req = Request(url, data=data, headers=headers or {})
    with urlopen(req, timeout=20) as response:
        raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError("Response too large")
        return json.loads(raw)

def trello_board(board_id):
    key = os.environ["TRELLO_API_KEY"]
    token = os.environ["TRELLO_API_TOKEN"]
    return request("https://api.trello.com/1/boards/" + quote(board_id, safe="") +
                   "?" + urlencode({"fields":"id,name,url,closed"}),
                   {"Authorization": 'OAuth oauth_consumer_key="' + key + '", oauth_token="' + token + '"'})

def monday_boards():
    result = request("https://api.monday.com/v2",
                     {"Authorization":os.environ["MONDAY_API_TOKEN"],"Content-Type":"application/json"},
                     {"query":"query { boards(limit: 25) { id name } }"})
    if result.get("errors"):
        raise RuntimeError("Monday API returned errors")
    return result["data"]["boards"]
