import { useRef, useState } from "react";
import { sizeOf } from "@/lib/breakdown";
import { count, sentence } from "@/lib/words";
import { Problem, api } from "@/services/api";
import type { Intake, TakenFile } from "@/types/api";

export interface Given { path: string; file: File }
export interface Row { file: File; path: string; bytes: number; state: "waits" | "goes" | "taken" | "refused"; taken?: TakenFile; why?: string }

// Files go to the service one after the other, each as it is. What the service says about a file stands beside it at once.
export function useIntake() {
  const [rows, setRows] = useState<Row[]>([]), intake = useRef<Promise<Intake> | null>(null), queue = useRef<Promise<void>>(Promise.resolve()), all = useRef(new Map<string, Row>());
  const show = () => setRows([...all.current.values()]);
  const put = (row: Row) => { all.current.set(row.path, row); show(); };
  const open = (): Promise<Intake> => {
    intake.current ??= api.openIntake().catch((problem: unknown) => { intake.current = null; throw problem; });
    return intake.current;
  };

  const hand = async ({ path, file }: Given) => {
    // A file that was taken out or chosen again in the meantime is not this one any more.
    const row = all.current.get(path), still = () => all.current.get(path)?.file === file;
    if (!row || !still()) return;
    try {
      const { id, largest_file, most_bytes, most_files } = await open(), others = [...all.current.values()].filter((r) => r.state === "taken" && r.path !== path);
      if (file.size > largest_file) throw new Error(`One file may be ${sizeOf(largest_file)} at most.`);
      if (others.reduce((n, r) => n + r.bytes, file.size) > most_bytes) throw new Error(`All files together may be ${sizeOf(most_bytes)} at most.`);
      if (others.length >= most_files) throw new Error(`At most ${count(most_files, "file")} make one incident.`);
      put({ ...row, state: "goes" });
      const taken = await api.handIn(id, path, file);
      if (still()) put({ file, path, bytes: taken.bytes, state: "taken", taken });
    } catch (problem) {
      const lost = problem instanceof Problem && problem.status === 0;
      if (still()) put({ ...row, state: "refused", why: lost ? "It did not arrive. If the file was changed or is a folder, choose it again." : sentence((problem as Error).message) });
    }
  };
  const add = (given: Given[]) => {
    for (const { path, file } of given) all.current.set(path, { file, path, bytes: file.size, state: "waits" });
    show();
    for (const g of given) queue.current = queue.current.then(() => hand(g));
  };
  const remove = async (row: Row) => {
    if (row.taken && intake.current) await api.takeBack((await intake.current).id, row.taken.path).catch((problem: unknown) => { if (!(problem instanceof Problem && problem.status === 404)) throw problem; });
    all.current.delete(row.path);
    show();
  };
  const start = async (description: string) => { await queue.current; return api.startIntake((await open()).id, description); };
  const taken = rows.filter((r) => r.state === "taken");
  return { rows, taken, going: rows.some((r) => r.state === "waits" || r.state === "goes"), add, remove, start };
}

// Everything that was dropped, folders included, with the names of the folders in front.
export async function dropped(data: DataTransfer): Promise<Given[]> {
  const entries = [...data.items].map((i) => i.webkitGetAsEntry()), plain = [...data.files], out: Given[] = [];
  if (!entries.some((e) => e?.isDirectory)) return plain.map((file) => ({ path: file.name, file }));
  const walk = async (entry: FileSystemEntry): Promise<void> => {
    if (entry.isFile) out.push({ path: entry.fullPath.replace(/^\//, ""), file: await new Promise<File>((done, failed) => (entry as FileSystemFileEntry).file(done, failed)) });
    else if (entry.isDirectory) {
      const reader = (entry as FileSystemDirectoryEntry).createReader();
      for (let some = [null] as (FileSystemEntry | null)[]; some.length;) {
        some = await new Promise<FileSystemEntry[]>((done, failed) => reader.readEntries(done, failed));
        for (const e of some) if (e) await walk(e);
      }
    }
  };
  for (const e of entries) if (e) await walk(e);
  return out;
}
