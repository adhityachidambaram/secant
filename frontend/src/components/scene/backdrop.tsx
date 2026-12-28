import { folds } from "@/lib/backdrop";

const ALL = folds();
export const Backdrop = () => (
  <svg viewBox="0 0 1100 600" preserveAspectRatio="xMidYMin slice" className="backdrop" aria-hidden>{ALL.map((f) => <polygon key={f.points} points={f.points} fill={f.fill} opacity={f.opacity} />)}</svg>
);
