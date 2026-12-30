//== starter
type Row = { id: number; name: string; full: string | null };

function portion(rows: Row[], last: number, size: number): [filled: number, last: number | null] {
  // your code here
  return [-1, null];
}
//== solution
type Row = { id: number; name: string; full: string | null };

function portion(rows: Row[], last: number, size: number): [filled: number, last: number | null] {
  const part = rows.filter(row => row.id > last).slice(0, size);
  if (part.length === 0) return [0, null];
  let filled = 0;
  for (const row of part) {
    if (row.full === null) {
      row.full = row.name;
      filled++;
    }
  }
  return [filled, part[part.length - 1].id];
}
//== tests
portion([{ id: 1, name: "a", full: null }, { id: 4, name: "b", full: null }, { id: 9, name: "c", full: null }], 0, 2)
portion([{ id: 1, name: "a", full: "A new" }, { id: 4, name: "b", full: null }], 0, 2)
portion([{ id: 1, name: "a", full: "x" }, { id: 4, name: "b", full: "y" }, { id: 9, name: "c", full: null }], 0, 2)
portion([{ id: 1, name: "a", full: null }], 1, 2)
((t: Row[]) => [portion(t, 0, 5), t[0].full])([{ id: 3, name: "old", full: "Asha" }])
