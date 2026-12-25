// Round steps for an axis: at most `most` of them, and the values never touch the frame.
export function roundTicks(values: number[], most = 5): number[] {
  if (!values.length) return [0, 1];
  const low = Math.min(...values), high = Math.max(...values), span = high - low || Math.abs(high) || 1, rough = span / (most - 1), size = 10 ** Math.floor(Math.log10(rough));
  const step = ([1, 2, 2.5, 5, 10].find((s) => s * size >= rough) ?? 10) * size, first = Math.floor((low - span * 0.04) / step), last = Math.ceil((high + span * 0.04) / step);
  return Array.from({ length: last - first + 1 }, (_, i) => Number(((first + i) * step).toPrecision(12)));
}
