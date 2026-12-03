package tax

const ratePercent = 18

func On(amount int) int {
	return amount * ratePercent / 100
}
