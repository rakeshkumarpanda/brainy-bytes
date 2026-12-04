package main

import (
	"context"
	"fmt"
	"io"
	"log"
	"net"
	"time"

	"example.com/greeter/greet"
	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/status"
)

type server struct {
	greet.UnimplementedGreeterServer
}

func (s *server) SayHello(ctx context.Context, in *greet.HelloRequest) (*greet.HelloReply, error) {
	if in.GetName() == "" {
		return nil, status.Error(codes.InvalidArgument, "name is required")
	}
	return &greet.HelloReply{Message: "Namaste, " + in.GetName()}, nil
}

func (s *server) Countdown(in *greet.CountRequest, stream grpc.ServerStreamingServer[greet.CountReply]) error {
	for n := in.GetFrom(); n >= 0; n-- {
		if err := stream.Send(&greet.CountReply{N: n}); err != nil {
			return err
		}
	}
	return nil
}

func main() {
	lis, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		log.Fatal(err)
	}
	srv := grpc.NewServer()
	greet.RegisterGreeterServer(srv, &server{})
	go srv.Serve(lis)
	defer srv.GracefulStop()

	conn, err := grpc.NewClient(lis.Addr().String(), grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		log.Fatal(err)
	}
	defer conn.Close()
	client := greet.NewGreeterClient(conn)

	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	reply, err := client.SayHello(ctx, &greet.HelloRequest{Name: "Asha"})
	fmt.Println(reply.GetMessage(), err)

	_, err = client.SayHello(ctx, &greet.HelloRequest{})
	fmt.Println(status.Code(err), status.Convert(err).Message())

	stream, err := client.Countdown(ctx, &greet.CountRequest{From: 3})
	if err != nil {
		log.Fatal(err)
	}
	for {
		r, err := stream.Recv()
		if err == io.EOF {
			break
		}
		if err != nil {
			log.Fatal(err)
		}
		fmt.Print(r.GetN(), " ")
	}
	fmt.Println("liftoff")
}
