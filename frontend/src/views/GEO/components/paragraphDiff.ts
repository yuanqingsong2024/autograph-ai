// Pair occurrences instead of sets. Keep the longest ordered chain of those pairs.
export function paragraphDiff(before: string, after: string) {
  const [left, right] = [before, after].map((value) =>
    value
      .split(/\n+/)
      .filter((t) => t.trim())
      .map((text, i) => ({ text, number: i + 1, changed: true })),
  );
  const slots = new Map<string, number[]>();
  for (let i = right.length - 1; i >= 0; i--) {
    const text = right[i].text;
    if (!slots.has(text)) slots.set(text, []);
    slots.get(text)!.push(i);
  }
  const pairs: { i: number; j: number; prev: number }[] = [],
    tails: number[] = [];
  left.forEach(({ text }, i) => {
    const j = slots.get(text)?.pop();
    if (j === undefined) return;
    let lo = 0,
      hi = tails.length;
    while (lo < hi) {
      const mid = (lo + hi) >>> 1;
      if (pairs[tails[mid]].j < j) lo = mid + 1;
      else hi = mid;
    }
    tails[lo] = pairs.push({ i, j, prev: tails[lo - 1] ?? -1 }) - 1;
  });
  for (let k = tails[tails.length - 1]; k >= 0; k = pairs[k].prev) {
    const { i, j } = pairs[k];
    left[i].changed = right[j].changed = false;
  }
  return [left, right];
}
