ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt)
defer stop()
if err := process(ctx, files); errors.Is(err, context.Canceled) {
	fmt.Fprintln(os.Stderr, "stopped by user")
	os.Exit(130)
}
