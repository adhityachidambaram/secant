import { Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { clockOf, dots, rangeOf, reading } from "@/lib/signals";
import type { Course, Courses } from "@/types/api";

function At({ active, payload, unit }: { active?: boolean; payload?: readonly { payload?: { t: number; v: number | null } }[]; unit: string }) {
  const p = payload?.[0]?.payload;
  return active && p && p.v !== null ? <div className="num rounded-md border border-edge bg-raised px-2.5 py-1.5 text-sm"><strong className="font-semibold">{reading(p.v, unit)}</strong> <span className="text-soft">at {clockOf(p.t)}</span></div> : null;
}

function One({ course, since, until }: { course: Course; since: number; until: number }) {
  const { unit, usual, limit } = course, [low, high] = rangeOf(course), last = course.points.at(-1), near = limit !== null && limit <= high;
  return (
    <li className="min-w-0 rounded-md border border-line bg-sunk/70 p-3">
      <p className="flex items-baseline justify-between gap-3"><span className="truncate text-sm">{course.words}</span><strong className="num text-lg font-semibold whitespace-nowrap">{last ? reading(last[1], unit) : ""}</strong></p>
      <div role="img" aria-label={`${course.words}: now ${last ? reading(last[1], unit) : "not known"}${usual === null ? "" : `, usually about ${reading(usual, unit)}`}, lowest ${reading(Math.min(...course.points.map((p) => p[1])), unit)}, highest ${reading(Math.max(...course.points.map((p) => p[1])), unit)}`} className="mt-1.5 h-24">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={dots(course.points)} margin={{ top: 4, right: 4, bottom: 0, left: 0 }}>
            <XAxis dataKey="t" type="number" domain={[since, until]} hide />
            <YAxis domain={[low, high]} hide />
            <Tooltip content={<At unit={unit} />} cursor={{ stroke: "var(--edge)" }} isAnimationActive={false} />
            {usual !== null && <ReferenceLine y={usual} stroke="var(--faint)" strokeDasharray="4 4" />}
            {near && <ReferenceLine y={limit} stroke="var(--amber)" strokeDasharray="2 3" />}
            <Line dataKey="v" stroke="var(--chart-report)" strokeWidth={2} dot={course.points.length < 3} activeDot={{ r: 4, fill: "var(--chart-report)", stroke: "var(--panel)" }} connectNulls={false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <p className="num mt-1 flex justify-between text-xs text-faint"><span>{clockOf(since)}</span><span>{usual === null ? "too few readings for a usual level" : `usually about ${reading(usual, unit)}`}</span><span>{clockOf(until)}</span></p>
    </li>
  );
}

export const CoursesGrid = ({ data }: { data: Courses }) => <ul className="grid gap-3 sm:grid-cols-2 2xl:grid-cols-3">{data.courses.map((c) => <One key={c.measure} course={c} since={data.since} until={data.until} />)}</ul>;
