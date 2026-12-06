#!/usr/bin/env python3
import sys
import json
import time
from math import ceil

class Node:
    def __init__(self):
        self.node_id = None
        self.node_ids = []
        self.next_msg_id = 0
        self.start_time = None
        self.message_count = 0
        self.latencies = []  # microseconds

    def send(self, dest, body):
        body["msg_id"] = self.next_msg_id
        self.next_msg_id += 1
        message = {"src": self.node_id, "dest": dest, "body": body}
        print(json.dumps(message), flush=True)

    def reply(self, request, body):
        body["in_reply_to"] = request["body"]["msg_id"]
        self.send(request["src"], body)

    def record_latency(self, start_us):
        # TODO: Compute and store latency in microseconds
        pass
        latency_us = int(time.monotonic() * 1_000_000 - start_us)
        self.latencies.append(latency_us)
        self.message_count += 1
        return latency_us

    def get_percentile(self, percentile):
        # TODO: Compute the given percentile from self.latencies
        # e.g., p99 = 99th percentile
        pass
        if not self.latencies:
            return 0
        rank = max(1, ceil(len(self.latencies) * percentile / 100))
        return sorted(self.latencies)[rank - 1]

def main():
    node = Node()

    for line in sys.stdin:
        recv_time = time.monotonic()
        line = line.strip()
        if not line:
            continue
        message = json.loads(line)
        body = message["body"]
        msg_type = body["type"]

        if node.start_time is None:
            node.start_time = recv_time

        if msg_type == "init":
            node.node_id = body["node_id"]
            node.node_ids = body["node_ids"]
            node.reply(message, {"type": "init_ok"})
        elif msg_type == "echo":
            node.reply(message, {"type": "echo_ok", "echo": body["echo"]})
        elif msg_type == "bench_echo":
            # The request body has: echo.
            # Reply with "bench_echo_ok": echo, latency_us.
            # TODO: Echo with latency measurement
            pass
            reply = {"type": "bench_echo_ok", "echo": body["echo"]}
            reply["latency_us"] = node.record_latency(recv_time * 1000000)
            node.reply(message, reply)
        elif msg_type == "bench_stats":
            # Reply with "bench_stats_ok": total_messages, elapsed_ms,
            #     throughput_per_sec, avg_latency_us, p99_latency_us.
            # TODO: Return benchmark statistics
            pass
            elapsed_ms = int((recv_time - node.start_time) * 1000)
            count = node.message_count
            node.reply(message, {
                "type": "bench_stats_ok", "total_messages": count, "elapsed_ms": elapsed_ms,
                "throughput_per_sec": count * 1000 / elapsed_ms if elapsed_ms else 0,
                "avg_latency_us": sum(node.latencies) // count if count else 0,
                "p99_latency_us": node.get_percentile(99),
            })

if __name__ == "__main__":
    main()
