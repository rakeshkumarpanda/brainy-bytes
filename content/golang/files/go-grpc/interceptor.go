func logging(ctx context.Context, req any, info *grpc.UnaryServerInfo, next grpc.UnaryHandler) (any, error) {
	start := time.Now()
	res, err := next(ctx, req)
	log.Printf("%s %s %v", info.FullMethod, status.Code(err), time.Since(start))
	return res, err
}

srv := grpc.NewServer(grpc.ChainUnaryInterceptor(logging, recoverPanics, checkToken))
