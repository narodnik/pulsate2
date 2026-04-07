#!/usr/bin/python
import json
import sys
from datetime import datetime

if len(sys.argv) < 2:
    print("Usage: convo.py <user_name>")
    sys.exit(1)

target_user = sys.argv[1]
messages = []
target_uuids = set()
my_name = None

# First pass: find target user's UUIDs and my name
for line in open("dump.log"):
    inf = json.loads(line)
    if "error" in inf:
        continue
    env = inf["params"]["envelope"]

    if env.get("sourceName") == target_user:
        target_uuids.add(env.get("sourceUuid"))

    if my_name is None and env.get("sourceName") == "Amir Taaki":
        my_name = "Amir Taaki"

if not my_name:
    my_name = "Me"

# Second pass: collect messages
for line in open("dump.log"):
    inf = json.loads(line)
    if "error" in inf:
        continue
    env = inf["params"]["envelope"]

    # Handle incoming messages (dataMessage)
    if "dataMessage" in env:
        symsg = env["dataMessage"]
        if "message" in symsg and (msg := symsg["message"]) is not None:
            sender = env["sourceName"]
            if sender == target_user:
                timestamp = symsg.get("timestamp", env.get("timestamp", 0))
                attachments = symsg.get("attachments", [])
                messages.append({
                    "timestamp": timestamp,
                    "sender": sender,
                    "message": msg,
                    "attachments": attachments,
                })

    # Handle sent messages (syncMessage.sentMessage)
    if "syncMessage" in env:
        sync_msg = env["syncMessage"]
        if "sentMessage" in sync_msg:
            sent = sync_msg["sentMessage"]
            if "message" in sent and (msg := sent["message"]) is not None:
                destination = sent.get("destination")
                # Include messages sent directly to target user OR messages with no destination (e.g., group messages)
                if destination in target_uuids:
                    timestamp = sent.get("timestamp", env.get("timestamp", 0))
                    attachments = sent.get("attachments", [])
                    messages.append({
                        "timestamp": timestamp,
                        "sender": my_name,
                        "message": msg,
                        "attachments": attachments,
                    })

# Sort by timestamp
messages.sort(key=lambda x: x["timestamp"])

# Print conversation
for msg in messages:
    dt = datetime.fromtimestamp(msg["timestamp"] / 1000)
    print(f"[{dt.strftime('%Y-%m-%d %H:%M')}] <{msg['sender']}> {msg['message']}")

    for attachment in msg.get("attachments", []):
        content_type = attachment.get("contentType", "")
        attachment_id = attachment.get("id", "")
        filename = attachment.get("filename", "")

        if attachment_id:
            attachment_path = f"~/.local/share/signal-cli/attachments/{attachment_id}"
            display_name = filename if filename else attachment_id
            print(f"  [Attachment: {display_name}] ({content_type})")
            print(f"    Path: {attachment_path}")
