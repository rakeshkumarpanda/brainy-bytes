// 8.13 Object oriented design and patterns
// Program "loose" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node loose.ts (Node.js 22.18 or newer).

// A lunch card as open data. Three places in the program change it, and each one looks right on its own.
type Card = { owner: string; cents: number };
const card: Card = { owner: "Mira", cents: 1200 };

function canteen(card: Card): void {                    // file canteen.ts
  if (card.cents > 0) card.cents -= 650;
}

function kiosk(card: Card): void {                      // file kiosk.ts
  if (card.cents >= 250) card.cents -= 250;
}

function correction(card: Card, cents: number): void {  // file office.ts
  card.cents += cents;
}

canteen(card);
console.log("after lunch:       ", card.cents);
canteen(card);
console.log("after second lunch:", card.cents);
correction(card, -900);                                 // meant as plus 900
console.log("after correction:  ", card.cents);
