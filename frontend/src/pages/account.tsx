import { type FormEvent, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Field, Input } from "@/components/ui/field";
import { PageHead } from "@/components/scene/page-head";
import { Panel } from "@/components/ui/panel";
import { Segmented } from "@/components/ui/segmented";
import { Wrong } from "@/components/ui/states";
import { useMeNow } from "@/hooks/queries";
import { useAttempt } from "@/hooks/use-attempt";
import { ROLES } from "@/lib/roles";
import { api } from "@/services/api";
import { useConsole } from "@/stores/console";
import { useToasts } from "@/stores/toasts";

export default function Account() {
  const me = useMeNow(), { theme, setTheme } = useConsole(), { busy, wrong, attempt } = useAttempt(), show = useToasts((s) => s.show);
  useEffect(() => { document.title = `${me.name} | Secant`; }, [me.name]);
  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = e.currentTarget, given = new FormData(form);
    if (await attempt(() => api.changePassword(String(given.get("old")), String(given.get("fresh"))))) { form.reset(); show({ tone: "good", text: "Password changed. Your other sessions have ended." }); }
  };
  return (
    <article className="max-w-180 space-y-5">
      <PageHead shape="people" title={me.name} about={<>Your role is {me.role}: {ROLES[me.role]}.</>} />
      <Panel title="Appearance"><Segmented label="Appearance" value={theme} onChange={setTheme} options={[{ value: "dark", label: "Dark" }, { value: "light", label: "Light" }]} /></Panel>
      <Panel title="Password" about="Changing it ends every other session of yours.">
        <form onSubmit={(e) => void submit(e)} className="max-w-92 space-y-3">
          <Field label="Old password"><Input name="old" type="password" autoComplete="current-password" required maxLength={200} /></Field>
          <Field label="New password" hint="At least 10 characters"><Input name="fresh" type="password" autoComplete="new-password" required minLength={10} maxLength={200} /></Field>
          <Wrong>{wrong}</Wrong>
          <Button type="submit" variant="primary" size="md" disabled={busy}>Change password</Button>
        </form>
      </Panel>
    </article>
  );
}
