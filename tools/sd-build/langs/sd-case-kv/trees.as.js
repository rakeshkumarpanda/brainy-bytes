//== starter
function compare(a, b) {
  // your code here
  return [[], 0];
}
//== solution
function tree(level) {
  const levels = [level];
  while (level.length > 1) {
    const above = [];
    for (let i = 0; i < level.length; i += 2) above.push(`(${level[i]}${level[i + 1]})`);
    level = above;
    levels.unshift(level);
  }
  return levels;
}

function compare(a, b) {
  const other = tree(b);
  let look = [0], bad = [], compared = 0;
  for (const [depth, level] of tree(a).entries()) {
    compared += look.length;
    bad = look.filter((i) => level[i] !== other[depth][i]);
    look = bad.flatMap((i) => [2 * i, 2 * i + 1]);
  }
  return [bad, compared];
}
//== tests
compare([..."abcdefgh"], [..."abcdXfgh"])
compare([..."abcdefgh"], [..."abcdefgh"])
compare([..."abcd"], [..."Xbcd"])
compare([..."abcd"], [..."XbcY"])
compare(["a"], ["b"])
