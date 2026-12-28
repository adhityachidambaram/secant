import { CircleAlert, CircleCheck, FileUp, FolderUp, LoaderCircle, X } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { type DragEvent, useEffect, useRef, useState } from "react";
import { PageHead } from "@/components/scene/page-head";
import { Button } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { Area, Field } from "@/components/ui/field";
import { Panel } from "@/components/ui/panel";
import { Empty, Wrong } from "@/components/ui/states";
import { useMeNow } from "@/hooks/queries";
import { type Given, type Row, dropped, useIntake } from "@/hooks/use-intake";
import { useStart } from "@/hooks/use-start";
import { sizeOf } from "@/lib/breakdown";
import { cn } from "@/lib/cn";
import { count, sentence } from "@/lib/words";

const chosen = (files: FileList | null): Given[] => [...(files ?? [])].map((file) => ({ path: file.webkitRelativePath || file.name, file }));

function Line({ row, first, onRemove }: { row: Row; first: string | null; onRemove: () => void }) {
  const { taken } = row, bad = row.state === "refused" || taken?.readable === false;
  return (
    <motion.li layout="position" initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, x: 24 }} transition={{ duration: 0.18 }} className="grid grid-cols-[1.25rem_minmax(0,1fr)_auto] items-start gap-x-3 px-4 py-2.5">
      <span className={cn("mt-0.5 [&_svg]:size-4", bad ? "text-amber" : "text-green")}>{row.state === "goes" ? <LoaderCircle className="turns text-violet" aria-label="On its way" /> : row.state === "waits" ? <span aria-label="Waits" className="mx-auto mt-1.5 block size-1.5 rounded-full bg-edge" /> : bad ? <CircleAlert aria-hidden /> : <CircleCheck aria-hidden />}</span>
      <div className="min-w-0">
        <p className="font-mono text-sm break-all">{row.path}</p>
        <p className="mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-soft">
          <span className="num">{sizeOf(row.bytes)}</span>
          {taken && <span>{sentence(taken.kind)}</span>}
          {row.state === "refused" && <Chip tone="amber">Not taken</Chip>}
          {taken && !taken.readable && <Chip tone="amber">Can't be read</Chip>}
          {first && <Chip>Same content as {first}</Chip>}
          {taken && <span className="font-mono text-faint" title={taken.sha256}>SHA-256 {taken.sha256.slice(0, 12)}</span>}
        </p>
        {(row.why ?? taken?.note) && <p className={cn("mt-1 max-w-[90ch] text-sm", bad ? "text-amber" : "text-soft")}>{sentence(row.why ?? taken?.note)}</p>}
      </div>
      {row.state !== "goes" && row.state !== "waits" && <Button variant="ghost" size="icon" aria-label={`Take ${row.path} out`} onClick={onRemove}><X /></Button>}
    </motion.li>
  );
}

export default function IntakePage() {
  const me = useMeNow(), { rows, taken, going, add, remove, start: hand } = useIntake(), { start, busy, wrong } = useStart(), [said, setSaid] = useState(""), [over, setOver] = useState(false), [problem, setProblem] = useState<string | null>(null);
  const some = useRef<HTMLInputElement>(null), folder = useRef<HTMLInputElement>(null), size = taken.reduce((n, r) => n + r.bytes, 0), unread = taken.filter((r) => !r.taken?.readable).length;
  useEffect(() => { document.title = "Universal Intake | Secant"; }, []);
  const drop = (e: DragEvent) => { e.preventDefault(); setOver(false); setProblem(null); dropped(e.dataTransfer).then(add, () => setProblem("What was dropped could not be opened. Choose the files instead.")); };
  const out = (row: Row) => { setProblem(null); remove(row).catch((why: unknown) => setProblem(sentence((why as Error).message))); };
  return (
    <article className="space-y-5">
      <PageHead shape="plane" title="Universal Intake" about="Hand in whatever you have about one incident, tidy or not, and say in your own words what happened. Secant sorts it, investigates it on its own copy, and stops before any repair." />
      {!me.may.includes("check") ? <Panel><Empty title="Your role can't start an investigation" className="p-0">You can read every incident. Ask an admin for the investigator role to hand in files.</Empty></Panel> : (
        <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
          <Panel flush title="Files" about="Alerts, logs, run history, code changes, configuration, pipeline maps, readings, requests, tables. JSON, CSV, Parquet, YAML, SQL, plain text and ZIP are read. Anything else is kept and listed, never guessed at." aside={taken.length > 0 && <span className="num text-sm text-soft">{count(taken.length, "file")}, {sizeOf(size)}</span>}>
            <div onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)} onDrop={drop} className={cn("m-4 flex flex-col items-center gap-3 rounded-md border border-dashed bg-sunk px-4 py-9 text-center", over ? "border-cyan" : "border-edge")}>
              <p>Drop files or a folder here</p>
              <div className="flex flex-wrap justify-center gap-2"><Button onClick={() => some.current?.click()}><FileUp />Choose files</Button><Button onClick={() => folder.current?.click()}><FolderUp />Choose a folder</Button></div>
              <p className="text-xs text-faint">Up to 200 MB a file, 500 MB and 200 files together. Each file is checked as it arrives.</p>
              <input ref={some} type="file" multiple className="sr-only" tabIndex={-1} aria-label="Files to hand in" onChange={(e) => { add(chosen(e.target.files)); e.target.value = ""; }} />
              <input ref={folder} type="file" {...{ webkitdirectory: "" }} className="sr-only" tabIndex={-1} aria-label="Folder to hand in" onChange={(e) => { add(chosen(e.target.files)); e.target.value = ""; }} />
            </div>
            {rows.length > 0 && <ul aria-label="Files handed in" aria-live="polite" className="scroll-thin max-h-128 divide-y divide-line overflow-y-auto border-t border-line"><AnimatePresence initial={false}>{rows.map((r) => <Line key={r.path} row={r} first={r.taken?.same_as && rows.some((x) => x.taken?.path === r.taken?.same_as) ? r.taken.same_as : null} onRemove={() => out(r)} />)}</AnimatePresence></ul>}
          </Panel>
          <Panel title="What happened" about="Not needed when the files say it. Alone it is enough if it says what went wrong, where and when.">
            <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); void start("intake", () => hand(said)); }}>
              <Field label="In your own words" hint="It is read like any other piece of evidence. It can't switch off a rule or approve anything."><Area rows={9} maxLength={20000} value={said} onChange={(e) => setSaid(e.target.value)} placeholder="Checkout started failing at 14:05 on 21 December, right after the 13:58 deploy of payment-api." /></Field>
              {unread > 0 && <p className="text-sm text-soft">{unread === 1 ? "One file can't be read. It is" : `${unread} files can't be read. They are`} listed in the result, not used.</p>}
              <Wrong>{problem ?? wrong}</Wrong>
              <Button type="submit" variant="primary" size="md" disabled={busy !== null || going || !(taken.length || said.trim())}>{going ? "Waiting for the files" : busy ? "Starting" : "Investigate"}</Button>
            </form>
          </Panel>
        </div>
      )}
    </article>
  );
}
