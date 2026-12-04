// mod-ts.ts from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run mod-ts.ts
import http from 'k6/http';
import { check } from 'k6';
import { Options } from 'k6/options';

interface Dish { id: number; name: string; price: number; veg: boolean; }

export const options: Options = { iterations: 1 };

export default function (): void {
  const res = http.get('http://localhost:3333/api/menu');
  const dishes = res.json() as unknown as Dish[];
  const cheap: Dish[] = dishes.filter((d) => d.price < 100);
  check(res, { 'status is 200': (r) => r.status === 200 });
  console.log(`cheap dishes: ${cheap.map((d) => `${d.name} (${d.price})`).join(', ')}`);
}
