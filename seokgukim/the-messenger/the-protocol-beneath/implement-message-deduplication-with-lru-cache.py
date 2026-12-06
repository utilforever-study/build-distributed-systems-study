#!/usr/bin/env python3
import sys
import json
from collections import OrderedDict

class LRUCache:
    def __init__(self, capacity=1000):
        self.capacity = capacity
        self.cache = OrderedDict()

    def contains(self, key):
        # TODO: Check if key exists (and move to end for LRU)
        pass
        if key not in self.cache:
            return False
        self.cache.move_to_end(key)
        return True

    def add(self, key):
        # TODO: Add key to cache, evicting oldest if at capacity
        pass
        self.cache[key] = None
        self.cache.move_to_end(key)
        if len(self.cache) > self.capacity:
            self.cache.popitem(last=False)

    def size(self):
        return len(self.cache)

class Node:
    def __init__(self):
        self.node_id = None
        self.node_ids = []
        self.next_msg_id = 0
        self.seen = LRUCache(capacity=1000)
        self.total_messages = 0
        self.duplicate_count = 0

    def send(self, dest, body):
        body["msg_id"] = self.next_msg_id
        self.next_msg_id += 1
        message = {"src": self.node_id, "dest": dest, "body": body}
        print(json.dumps(message), flush=True)

    def reply(self, request, body):
        body["in_reply_to"] = request["body"]["msg_id"]
        self.send(request["src"], body)

    def is_duplicate(self, src, msg_id):
        # TODO: Check if (src, msg_id) has been seen before
        # If not seen, mark it as seen and return False
        # If seen, return True
        pass
        key = (src, msg_id)
        if self.seen.contains(key):
            return True
        self.seen.add(key)
        return False

def main():
    node = Node()

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        message = json.loads(line)
        body = message["body"]
        msg_type = body["type"]

        if msg_type == "init":
            node.node_id = body["node_id"]
            node.node_ids = body["node_ids"]
            node.reply(message, {"type": "init_ok"})
        elif msg_type == "echo":
            node.reply(message, {"type": "echo_ok", "echo": body["echo"]})
        elif msg_type == "dedup_echo":
            # The request body has: echo.
            # Reply with "dedup_echo_ok": echo, was_duplicate.
            # TODO: Echo with deduplication
            pass
            duplicate = node.is_duplicate(message["src"], body["msg_id"])
            node.total_messages += 1
            if duplicate:
                node.duplicate_count += 1
            node.reply(message, {"type": "dedup_echo_ok", "echo": body["echo"],
                                 "was_duplicate": duplicate})
        elif msg_type == "dedup_stats":
            # Reply with "dedup_stats_ok": total, duplicates, cache_size.
            # TODO: Return dedup statistics
            pass
            node.reply(message, {"type": "dedup_stats_ok", "total": node.total_messages,
                                 "duplicates": node.duplicate_count, "cache_size": node.seen.size()})

if __name__ == "__main__":
    main()
