#!/usr/bin/env python3
import sys
import json
import time
import random
import threading

class Node:
    def __init__(self):
        self.lock = threading.Lock()
        self.node_id = None
        self.node_ids = []
        self.next_msg_id = 0
        self.pending = {}
        self.replies = {}

    def send(self, dest, body):
        body["msg_id"] = self.next_msg_id
        msg_id = self.next_msg_id
        self.next_msg_id += 1
        message = {"src": self.node_id, "dest": dest, "body": body}
        print(json.dumps(message), flush=True)
        return msg_id

    def reply(self, request, body):
        body["in_reply_to"] = request["body"]["msg_id"]
        self.send(request["src"], body)

    def compute_backoff_delay(self, attempt, base_delay=0.1, max_delay=2.0):
        return min(base_delay * (2 ** attempt) * random.uniform(1, 1.1) ,max_delay)

    def get_delay_schedule(self, max_retries=5, base_delay=0.1, max_delay=2.0):
        schedules = []

        for attempt in range(max_retries):
            schedules.append(self.compute_backoff_delay(attempt, base_delay, max_delay))

        return schedules

    def send_rpc(self, dest, body):
        event = threading.Event()
        with self.lock:
            msg_id = self.next_msg_id
            self.next_msg_id += 1
            self.pending[msg_id] = event
            body = dict(body, msg_id=msg_id)
            print(json.dumps({"src": self.node_id, "dest": dest, "body": body}), flush=True)
        return msg_id

    def wait_reply(self, msg_id, timeout=0.5):
        with self.lock:
            event = self.pending[msg_id]
        event.wait(timeout=timeout)
        with self.lock:
            self.pending.pop(msg_id, None)
            return self.replies.pop(msg_id, None)  
    
    def rpc_with_retry(self, dest, body):
        max_retries = body["max_retries"]
        delay_ms = 0

        schedules = self.get_delay_schedule(max_retries, body['base_delay'])

        for attempt in range(max_retries):
            msg_id = self.send_rpc(body["target"], body["payload"])

            result = self.wait_reply(msg_id, schedules[attempt])
            delay_ms += int(schedules[attempt] * 1000)

            if result is None: continue
            
            result = {
                "type": "backoff_relay_ok",
                "attempts": attempt + 1,
                "total_delay_ms": delay_ms
            }

            break
        else:
            result = {
                "type": "error",
                "code": 0,
                "text": f"RPC failed after {max_retries} attempts"
                }

        self.reply(dest, result)

    def handle_reply(self, body):
        reply_to = body.get("in_reply_to")
        with self.lock:
            if reply_to is not None and reply_to in self.pending:
                self.replies[reply_to] = body
                self.pending[reply_to].set()      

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
        elif msg_type == "compute_backoff":
            max_retries = body["max_retries"]
            base_delay = body["base_delay"]

            schedules = [ int(ms * 1000) for ms in node.get_delay_schedule(max_retries, base_delay) ]
            node.reply(message, {
                "type": "compute_backoff_ok",
                "schedule_ms": schedules,
                "total_ms": sum(schedules),
                "retries": max_retries
            })
        elif msg_type == "backoff_relay":      
            threading.Thread(target=node.rpc_with_retry, args=(message, body)).start()
        else:
            node.handle_reply(body)

if __name__ == "__main__":
    main()

# TODO: Write a comment explaining why exponential backoff helps under high load
# (at least 100 words)
