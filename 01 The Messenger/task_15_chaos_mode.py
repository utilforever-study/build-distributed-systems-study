#!/usr/bin/env python3
import sys
import json
import random

class Node:
    def __init__(self):
        self.node_id = None
        self.node_ids = []
        self.next_msg_id = 0
        self.chaos_enabled = False
        self.drop_rate = 0.0
        self.total_sent = 0
        self.total_dropped = 0
        random.seed(42)

    def should_drop(self, body_type):
        # TODO: Decide whether to drop this message
        # Never drop control messages (init_ok, chaos_*_ok)
        # Return True if the message should be dropped
        if not self.chaos_enabled:
            return False
            
        is_drop = False
        if body_type == "echo" or body_type == "echo_ok":
            if random.random() < self.drop_rate:
                is_drop = True
        return is_drop

    def send(self, dest, body):
        body["msg_id"] = self.next_msg_id
        self.next_msg_id += 1
        message = {"src": self.node_id, "dest": dest, "body": body}
        self.total_sent += 1

        # TODO: Check chaos mode and maybe drop the message
        is_drop = self.should_drop(body["type"])
        if is_drop:
            self.total_dropped += 1
            return
        
        print(json.dumps(message), flush=True)

    def reply(self, request, body):
        body["in_reply_to"] = request["body"]["msg_id"]
        self.send(request["src"], body)

    def enable_chaos(self, message):
        drop_rate = message["body"]["drop_rate"]
        
        self.chaos_enabled = True
        self.drop_rate = drop_rate
        self.reply(message, {"type": "chaos_on_ok", "drop_rate": drop_rate})

    def disable_chaos(self, message):
        self.chaos_enabled = False
        self.drop_rate = 0.0
        self.reply(message, {"type": "chaos_off_ok"})

    def chaos_stats(self, message):
        self.reply(message, {"type": "chaos_stats_ok", "enabled": self.chaos_enabled, "drop_rate": self.drop_rate, "total_sent": self.total_sent, "total_dropped": self.total_dropped})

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
        elif msg_type == "chaos_on":
            # The request body has: drop_rate.
            # Reply with "chaos_on_ok": drop_rate.
            # TODO: Enable chaos mode
            node.enable_chaos(message)
            pass
        elif msg_type == "chaos_off":
            # Reply with "chaos_off_ok".
            # TODO: Disable chaos mode
            node.disable_chaos(message)
            pass
        elif msg_type == "chaos_stats":
            # Reply with "chaos_stats_ok": enabled, drop_rate, total_sent,
            #     total_dropped.
            # TODO: Return chaos statistics
            node.chaos_stats(message)
            pass

if __name__ == "__main__":
    main()
