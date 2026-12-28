//== starter
function line(tickets: number, basket: number, share: number, number: number, perMinute: number): [boolean, number] {
  // your code here
  return [true, 0];
}
//== solution
function line(tickets: number, basket: number, share: number, number: number, perMinute: number): [boolean, number] {
  const last = tickets / basket / share;
  if (number > last) return [false, 0];
  return [true, Math.ceil(number / perMinute)];
}
//== tests
line(60000, 2.5, 0.6, 5120, 3000)
line(60000, 2.5, 0.6, 40001, 3000)
line(100, 1, 0.5, 200, 50)
line(100, 1, 0.5, 201, 50)
