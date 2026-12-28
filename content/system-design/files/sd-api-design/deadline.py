# 6.1 API design: REST, GraphQL, gRPC and webhooks
# Program "deadline.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Three real gRPC services in a row. The caller gives a deadline, and it travels with the call.
import os
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import grpc

folder = tempfile.mkdtemp()
open(os.path.join(folder, "shop.proto"), "w").write("""
syntax = "proto3";
package shop;
message StockRequest { int32 product = 1; }
message StockReply   { int32 pieces = 1; }
service Stock { rpc Check (StockRequest) returns (StockReply); }
""")
sys.path.append(folder)
shop, rpc = grpc.protos_and_services("shop.proto")             # the contract becomes Python classes
PORT = int(os.environ.get("SD_HTTP_PORT", "8601"))
log, lock, begin = [], threading.Lock(), 0.0


def say(who, text):
    with lock:
        log.append(f"{who:9s} {text}")


def about(seconds):
    return f"about {round(seconds, 1)} s"


class Warehouse(rpc.StockServicer):                            # the last one: slow work in five pieces
    def Check(self, request, context):
        say("warehouse", f"has {about(context.time_remaining())} left" if context.time_remaining() < 1e6 else "has no deadline at all")
        for piece in range(1, 6):
            if not context.is_active():                        # nobody waits any more
                say("warehouse", f"stops before piece {piece} of 5, the caller is gone")
                return shop.StockReply()
            time.sleep(0.2)
        say("warehouse", "did all 5 pieces")
        return shop.StockReply(pieces=7)


class Middle(rpc.StockServicer):                               # calls the warehouse, passes the deadline on or forgets it
    def __init__(self, stub, passes_on):
        self.stub, self.passes_on = stub, passes_on

    def Check(self, request, context):
        time.sleep(0.2)                                        # its own work
        left = context.time_remaining()
        say("middle", f"has {about(left)} left")
        try:
            return self.stub.Check(request, timeout=left if self.passes_on else None)
        except grpc.RpcError as e:
            context.abort(e.code(), "the warehouse was too slow")


def serve(servicer, port):
    server = grpc.server(ThreadPoolExecutor(4))
    rpc.add_StockServicer_to_server(servicer, server)
    server.add_insecure_port(f"127.0.0.1:{port}")
    server.start()
    return server, rpc.StockStub(grpc.insecure_channel(f"127.0.0.1:{port}"))


warehouse, to_warehouse = serve(Warehouse(), PORT)
polite, to_polite = serve(Middle(to_warehouse, True), PORT + 1)
careless, to_careless = serve(Middle(to_warehouse, False), PORT + 2)

for name, stub, seconds in (("deadline 2 s, passed on", to_polite, 2.0), ("deadline 0.7 s, passed on", to_polite, 0.7),
                            ("deadline 0.7 s, forgotten on the way", to_careless, 0.7)):
    log.clear()
    print(name)
    start = time.perf_counter()
    try:
        say("client", f"gets {stub.Check(shop.StockRequest(product=5), timeout=seconds).pieces} pieces")
    except grpc.RpcError as e:
        say("client", f"gets {e.code().name} after {about(time.perf_counter() - start)}")
    time.sleep(1.2)                                            # let the servers finish what they do
    print("  " + "\n  ".join(log))

wire = shop.StockRequest(product=5).SerializeToString()
print("the request on the wire:", wire.hex(" "), f"({len(wire)} bytes), as JSON", '{"product":5}', "(13 bytes)")
for s in (warehouse, polite, careless):
    s.stop(None)
