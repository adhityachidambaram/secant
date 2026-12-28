import { FileUp, FolderUp, LoaderCircle, Play } from "lucide-react";
import { type DragEvent, type FormEvent, useRef, useState } from "react";
import { Link } from "react-router";
import { Button } from "@/components/ui/button";
import { Field, Input } from "@/components/ui/field";
import { Wrong, Working } from "@/components/ui/states";
import { refresh, useExamples, useMeNow, useProjects } from "@/hooks/queries";
import { useStart } from "@/hooks/use-start";
import { cn } from "@/lib/cn";
import { count, plain, sentence } from "@/lib/words";
import { api } from "@/services/api";
import { demo } from "@/services/demo";
import { useConsole } from "@/stores/console";
import type { Demo } from "@/types/demo";

const row = "group flex w-full items-start gap-2.5 rounded-md border border-line bg-sunk px-3 py-2.5 text-left hover:border-cyan disabled:opacity-60";
const Go = ({ busy }: { busy: boolean }) => (busy ? <LoaderCircle className="turns mt-0.5 size-4 shrink-0 text-violet" aria-hidden /> : <Play className="mt-0.5 size-4 shrink-0 text-faint group-hover:text-cyan" aria-hidden />);

// Each fault happens for real to a fresh copy of the sample company: a commit or a file goes in, and the nightly run is made with it.
export function FaultPicker({ about, compact }: { about: Demo; compact?: boolean }) {
  const { start, busy, wrong } = useStart(), groups = [...new Set(about.faults.map((f) => f.group))];
  return (
    <div className="space-y-4">
      <div className={cn("grid gap-x-5 gap-y-4", !compact && "md:grid-cols-3")}>
        {groups.map((g) => (
          <section key={g}>
            <h3 className="mb-2 text-base">{g}</h3>
            <ul className="space-y-1.5">
              {about.faults.filter((f) => f.group === g).map((f) => (
                <li key={f.id}><button type="button" disabled={busy !== null} onClick={() => void start(f.id, () => demo.breakIt(f.id))} className={row}><Go busy={busy === f.id} /><span className="min-w-0"><span className="block font-medium">{f.title}</span><span className="block text-xs text-soft">{busy === f.id ? "Making the night's run with it" : sentence(f.what)}</span></span></button></li>
              ))}
            </ul>
          </section>
        ))}
      </div>
      <Wrong>{wrong}</Wrong>
    </div>
  );
}

export function PracticePicker() {
  const { data, isPending } = useExamples(), { start, busy, wrong } = useStart();
  if (isPending) return <Working />;
  return (
    <div className="space-y-3">
      <p className="text-soft">Finished incidents that come with Secant, one for each kind of failure. Names and numbers in them are synthetic.</p>
      <ul className="grid gap-1.5 sm:grid-cols-2 lg:grid-cols-3">
        {data?.map((e) => <li key={e.name}><button type="button" disabled={busy !== null} onClick={() => void start(e.name, () => api.runExample(e.name))} className={row}><Go busy={busy === e.name} /><span className="font-medium">{e.title}</span></button></li>)}
      </ul>
      <Wrong>{wrong}</Wrong>
    </div>
  );
}

const MOST_FILES = 200, MOST_BYTES = 10_000_000;
const whole = (file: File) => new Promise<string>((done, failed) => {
  const reader = new FileReader();
  reader.onload = () => done(String(reader.result).split(",")[1] ?? "");
  reader.onerror = () => failed(new Error(`${file.name} could not be read`));
  reader.readAsDataURL(file);
});

export function FilePicker() {
  const { start, busy, wrong } = useStart(), setStarting = useConsole((s) => s.setStarting), [files, setFiles] = useState<File[]>([]), [over, setOver] = useState(false), some = useRef<HTMLInputElement>(null), folder = useRef<HTMLInputElement>(null);
  const size = files.reduce((n, f) => n + f.size, 0), problem = files.length > MOST_FILES ? `At most ${MOST_FILES} files make one incident.` : size > MOST_BYTES ? "The files together may be 10 MB at most." : null;
  const drop = (e: DragEvent) => { e.preventDefault(); setOver(false); setFiles([...e.dataTransfer.files]); };
  const send = () => start("files", async () => api.upload(await Promise.all(files.map(async (f) => ({ path: f.webkitRelativePath || f.name, content: await whole(f) })))));
  return (
    <div className="space-y-3">
      <p className="text-soft">Hand in what your tools exported about one incident: the alert, run history, logs, code changes, the pipeline map, table samples. JSON, CSV, SQL and plain text are read. The files stay on this server. For larger files, up to 500 MB together, or to tell it in your own words, use <Link to="/intake" onClick={() => setStarting(false)} className="text-cyan underline-offset-3 hover:underline">Universal Intake</Link>.</p>
      <div onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)} onDrop={drop} className={cn("flex flex-col items-center gap-3 rounded-md border border-dashed bg-sunk px-4 py-8 text-center", over ? "border-cyan" : "border-edge")}>
        <p>{files.length ? <strong className="font-medium">{count(files.length, "file")}, {(size / 1e6).toFixed(size < 1e6 ? 2 : 1)} MB</strong> : "Drop the files here"}</p>
        <div className="flex flex-wrap justify-center gap-2">
          <Button onClick={() => some.current?.click()}><FileUp />Choose files</Button>
          <Button onClick={() => folder.current?.click()}><FolderUp />Choose a folder</Button>
        </div>
        <input ref={some} type="file" multiple className="sr-only" tabIndex={-1} aria-label="Files of the incident" onChange={(e) => setFiles([...(e.target.files ?? [])])} />
        <input ref={folder} type="file" {...{ webkitdirectory: "" }} className="sr-only" tabIndex={-1} aria-label="Folder of the incident" onChange={(e) => setFiles([...(e.target.files ?? [])])} />
      </div>
      <Wrong>{problem ?? wrong}</Wrong>
      <Button variant="primary" size="md" disabled={!files.length || Boolean(problem) || busy !== null} onClick={() => void send()}>{busy ? "Handing in" : "Investigate these files"}</Button>
    </div>
  );
}

export function ProjectPicker() {
  const me = useMeNow(), { data = [], isPending } = useProjects(), { start, busy, wrong } = useStart(), [added, setAdded] = useState<string | null>(null);
  const check = (id: number) => (e: FormEvent<HTMLFormElement>) => { e.preventDefault(); const day = String(new FormData(e.currentTarget).get("day") ?? ""); void start(String(id), () => api.check(id, day)); };
  const add = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = e.currentTarget;
    setAdded(null);
    try { const made = await api.addProject(String(new FormData(form).get("file"))); form.reset(); await refresh(); setAdded(`${made.name} is connected. Secant reads it and never writes to it.`); } catch (problem) { setAdded(sentence((problem as Error).message)); }
  };
  if (isPending) return <Working />;
  return (
    <div className="space-y-5">
      {data.length ? (
        <ul className="scroll-thin max-h-80 divide-y divide-line overflow-y-auto rounded-md border border-line">
          {data.map((p) => (
            <li key={p.id} className="flex flex-wrap items-center gap-x-4 gap-y-2 px-3 py-2.5">
              <span className="min-w-0 flex-1 basis-52"><span className="block truncate font-medium">{p.name}</span><span className="block truncate text-xs text-faint">{p.last_run ? plain(p.last_run.message) || "Looked at" : "Not looked at yet"}</span></span>
              <form onSubmit={check(p.id)} className="flex items-center gap-2"><Input type="date" name="day" aria-label={`Day of ${p.name}, empty for the newest`} className="h-7.5 w-38 text-sm" /><Button type="submit" disabled={busy !== null}>{busy === String(p.id) ? "Starting" : "Investigate"}</Button></form>
            </li>
          ))}
        </ul>
      ) : <p className="text-soft">No project is connected yet.{!me.may.includes("manage") && " An admin can add one."}</p>}
      <Wrong>{wrong}</Wrong>
      {me.may.includes("manage") && (
        <form onSubmit={(e) => void add(e)} className="flex flex-wrap items-end gap-2 border-t border-line pt-4"><Field className="min-w-64 flex-1" label="Connect a project" hint="The path of its secant.yaml, on the computer Secant runs on"><Input name="file" required maxLength={400} /></Field><Button type="submit" size="md" className="mb-5">Connect</Button></form>
      )}
      {added && <p role="status" className="text-sm text-soft">{added}</p>}
    </div>
  );
}
