//@note In a real project the tool protoc writes the Java classes from the contract. This program describes the method by hand, and its message is the ready made Int32Value, which is one whole number in field 1 and looks the same on the wire. grpc-java keeps the deadline in the Context of the running call, and every call that starts inside it gets the rest of the time by itself. A copy made with fork does not have the deadline any more.
// Three real gRPC services in a row. The caller gives a deadline, and it travels with the call.
import com.google.protobuf.Int32Value;
import io.grpc.CallOptions;
import io.grpc.Context;
import io.grpc.Deadline;
import io.grpc.Grpc;
import io.grpc.InsecureChannelCredentials;
import io.grpc.InsecureServerCredentials;
import io.grpc.ManagedChannel;
import io.grpc.MethodDescriptor;
import io.grpc.MethodDescriptor.MethodType;
import io.grpc.Server;
import io.grpc.ServerServiceDefinition;
import io.grpc.StatusRuntimeException;
import io.grpc.protobuf.ProtoUtils;
import io.grpc.stub.ClientCalls;
import io.grpc.stub.ServerCalls;
import io.grpc.stub.StreamObserver;
import java.io.IOException;
import java.util.HexFormat;
import java.util.List;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

public class Main {
    //@ The contract: service Stock { rpc Check (StockRequest) returns (StockReply); } in the package shop.
    static final MethodDescriptor<Int32Value, Int32Value> CHECK = MethodDescriptor.<Int32Value, Int32Value>newBuilder()
            .setType(MethodType.UNARY).setFullMethodName("shop.Stock/Check")
            .setRequestMarshaller(ProtoUtils.marshaller(Int32Value.getDefaultInstance()))
            .setResponseMarshaller(ProtoUtils.marshaller(Int32Value.getDefaultInstance())).build();
    static final int PORT = Integer.parseInt(System.getenv().getOrDefault("SD_HTTP_PORT", "8601"));
    static final ConcurrentLinkedQueue<String> log = new ConcurrentLinkedQueue<>();

    interface Stock {
        Int32Value check(Int32Value product) throws Exception;
    }

    record Service(Server server, ManagedChannel channel) {
        Int32Value call(Int32Value product, CallOptions options) {
            return ClientCalls.blockingUnaryCall(channel, CHECK, options, product);
        }

        void stop() {
            channel.shutdownNow();
            server.shutdownNow();
        }
    }

    static void say(String who, String text) {
        log.add("  %-9s %s".formatted(who, text));
    }

    static String about(double seconds) {
        return "about %.1f s".formatted(seconds);
    }

    static String left(Deadline deadline) {
        //@ Without a deadline the Context gives null.
        return deadline == null ? "has no deadline at all" : "has " + about(deadline.timeRemaining(TimeUnit.MILLISECONDS) / 1000.0) + " left";
    }

    static Int32Value warehouse(Int32Value product) throws InterruptedException {       // the last one: slow work in five pieces
        say("warehouse", left(Context.current().getDeadline()));
        for (int piece = 1; piece <= 5; piece++) {
            //@ The server asks before each piece whether anybody is still waiting.
            if (Context.current().isCancelled()) {                                      // nobody waits any more
                say("warehouse", "stops before piece " + piece + " of 5, the caller is gone");
                return Int32Value.of(0);
            }
            Thread.sleep(200);
        }
        say("warehouse", "did all 5 pieces");
        return Int32Value.of(7);
    }

    static Stock middle(Service warehouse, boolean passesOn) {                          // calls the warehouse, passes the deadline on or forgets it
        return product -> {
            Thread.sleep(200);                                                          // its own work
            //@ gRPC has already subtracted the time that is gone.
            say("middle", left(Context.current().getDeadline()));
            //@ Pass on the rest, or forget it.
            Context context = passesOn ? Context.current() : Context.current().fork();
            return context.call(() -> warehouse.call(product, CallOptions.DEFAULT));
        };
    }

    static void answer(Stock stock, Int32Value request, StreamObserver<Int32Value> caller) {
        try {
            caller.onNext(stock.check(request));
            caller.onCompleted();
        } catch (Exception e) {
            caller.onError(e);
        }
    }

    static Service serve(Stock stock, int port) throws IOException {
        var service = ServerServiceDefinition.builder("shop.Stock")
                .addMethod(CHECK, ServerCalls.asyncUnaryCall((request, caller) -> answer(stock, request, caller))).build();
        Server server = Grpc.newServerBuilderForPort(port, InsecureServerCredentials.create())
                .executor(Executors.newVirtualThreadPerTaskExecutor()).addService(service).build().start();
        return new Service(server, Grpc.newChannelBuilder("127.0.0.1:" + port, InsecureChannelCredentials.create()).build());
    }

    static void journey(String name, Service service, long ms) throws InterruptedException {
        System.out.println(name);
        long start = System.nanoTime();
        try {
            //@ The deadline of the whole journey.
            var reply = service.call(Int32Value.of(5), CallOptions.DEFAULT.withDeadlineAfter(ms, TimeUnit.MILLISECONDS));
            say("client", "gets " + reply.getValue() + " pieces");
        } catch (StatusRuntimeException e) {
            say("client", "gets " + e.getStatus().getCode() + " after " + about((System.nanoTime() - start) / 1e9));
        }
        Thread.sleep(1200);                                                             // let the servers finish what they do
        System.out.println(String.join("\n", log));
        log.clear();
    }

    public static void main(String[] args) throws IOException, InterruptedException {
        Service warehouse = serve(Main::warehouse, PORT);
        Service polite = serve(middle(warehouse, true), PORT + 1);
        Service careless = serve(middle(warehouse, false), PORT + 2);
        warehouse.call(Int32Value.of(5), CallOptions.DEFAULT);                          // warm up: the first call opens the connection
        log.clear();

        journey("deadline 2 s, passed on", polite, 2000);
        journey("deadline 0.7 s, passed on", polite, 700);
        journey("deadline 0.7 s, forgotten on the way", careless, 700);

        byte[] wire = Int32Value.of(5).toByteArray();
        String json = "{\"product\":5}";
        System.out.println("the request on the wire: " + HexFormat.ofDelimiter(" ").formatHex(wire) + " (" + wire.length + " bytes), as JSON " + json + " (" + json.length() + " bytes)");
        for (Service service : List.of(warehouse, polite, careless)) service.stop();
    }
}
