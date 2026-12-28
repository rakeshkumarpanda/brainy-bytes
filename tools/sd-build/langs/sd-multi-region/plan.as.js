//== starter
function wayBack(backups, gap, mistake) {
  // your code here
  return [-1, -1];
}
//== solution
function wayBack(backups, gap, mistake) {
  const target = mistake - 1;
  const usable = backups.filter(b => b <= target);
  if (usable.length === 0) return null;
  const base = Math.max(...usable);
  if (gap !== null && base <= gap && gap < target) return [base, gap];
  return [base, target];
}
//== tests
wayBack([0, 1440], null, 2000)
wayBack([0, 1440], 1700, 2000)
wayBack([0, 1440], 900, 2000)
wayBack([0, 1440], null, 1440)
wayBack([500], null, 300)
