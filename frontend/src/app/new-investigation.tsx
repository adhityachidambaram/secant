import { useState } from "react";
import { FaultPicker, FilePicker, PracticePicker, ProjectPicker } from "@/components/start/pickers";
import { Overlay } from "@/components/ui/overlay";
import { Segmented } from "@/components/ui/segmented";
import { useDemo } from "@/hooks/queries";
import { useConsole } from "@/stores/console";

type Way = "demo" | "practice" | "files" | "project";

export function NewInvestigation() {
  const { starting, setStarting } = useConsole(), { data: demo } = useDemo(), [chosen, setChosen] = useState<Way | null>(null), way = chosen ?? (demo ? "demo" : "project");
  const ways = [...(demo ? [{ value: "demo" as const, label: `Break ${demo.company}` }] : []), { value: "practice" as const, label: "Practice incidents" }, { value: "files" as const, label: "Your own files" }, { value: "project" as const, label: "Connected projects" }];
  return (
    <Overlay open={starting} onClose={() => setStarting(false)} title="New investigation" about="Secant copies what it needs and works on the copy. Nothing it looks at is changed.">
      <div className="space-y-5">
        <Segmented label="What to investigate" value={way} options={ways} onChange={setChosen} />
        {way === "demo" && demo && <FaultPicker about={demo} />}
        {way === "practice" && <PracticePicker />}
        {way === "files" && <FilePicker />}
        {way === "project" && <ProjectPicker />}
      </div>
    </Overlay>
  );
}
