import { useQuery, useQueryClient } from "@tanstack/react-query";
import { UserPlus } from "lucide-react";
import { type FormEvent, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { Choice, Field, Input } from "@/components/ui/field";
import { PageHead } from "@/components/scene/page-head";
import { Panel } from "@/components/ui/panel";
import { Failed, Skeleton, Wrong } from "@/components/ui/states";
import { useMeNow } from "@/hooks/queries";
import { useAttempt } from "@/hooks/use-attempt";
import { cn } from "@/lib/cn";
import { ROLES, ROLE_NAMES } from "@/lib/roles";
import { here } from "@/lib/words";
import { api } from "@/services/api";
import { useToasts } from "@/stores/toasts";
import type { Role } from "@/types/api";

export default function People() {
  const me = useMeNow(), queries = useQueryClient(), { data, isPending, error, refetch } = useQuery({ queryKey: ["users"], queryFn: api.users }), change = useAttempt(), add = useAttempt(), show = useToasts((s) => s.show);
  useEffect(() => { document.title = "People | Secant"; }, []);
  const reload = () => queries.invalidateQueries({ queryKey: ["users"] });
  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = e.currentTarget, given = new FormData(form), name = String(given.get("name"));
    if (await add.attempt(() => api.addUser({ name, role: String(given.get("role")) as Role, password: String(given.get("password")) }))) { form.reset(); show({ tone: "good", text: `${name} can sign in now.` }); await reload(); }
  };
  return (
    <article className="space-y-5">
      <PageHead shape="people" title="People" about="Whoever manages accounts can't sign decisions, so nobody can approve their own way in." />
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
        <Panel flush title="Accounts">
          {isPending ? <Skeleton rows={4} /> : !data ? <Failed problem={error} retry={() => void refetch()} /> : (
            <div className="scroll-thin overflow-x-auto">
              <table className="w-full min-w-120">
                <thead><tr className="border-b border-line text-left text-xs text-faint">{["Name", "Role", "Account", "Added", ""].map((t) => <th key={t} scope="col" className="px-3 py-2 font-medium first:pl-4 last:pr-4">{t || <span className="sr-only">Actions</span>}</th>)}</tr></thead>
                <tbody>
                  {data.map((u) => (
                    <tr key={u.id} className={cn("border-b border-line last:border-0", !u.active && "text-faint")}>
                      <th scope="row" className="py-2 pr-3 pl-4 text-left font-medium">{u.name}{u.name === me.name && <span className="font-normal text-soft"> (you)</span>}</th>
                      <td className="px-3 py-2">{u.name === me.name ? u.role : <Choice aria-label={`Role of ${u.name}`} value={u.role} disabled={change.busy} onChange={(e) => void change.attempt(() => api.changeUser(u.id, { role: e.target.value as Role })).then(reload)} className="h-7.5 w-auto">{ROLE_NAMES.map((r) => <option key={r} value={r}>{r}</option>)}</Choice>}</td>
                      <td className="px-3 py-2"><Chip tone={u.active ? "green" : "neutral"}>{u.active ? "Open" : "Closed"}</Chip></td>
                      <td className="num px-3 py-2 text-sm whitespace-nowrap text-soft">{here(u.created_at)}</td>
                      <td className="py-2 pr-4 pl-3 text-right">{u.name !== me.name && <Button variant="ghost" disabled={change.busy} onClick={() => void change.attempt(() => api.changeUser(u.id, { active: !u.active })).then(reload)}>{u.active ? "Close account" : "Reopen account"}</Button>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {change.wrong && <div className="border-t border-line px-4 py-2.5"><Wrong>{change.wrong}</Wrong></div>}
        </Panel>
        <Panel title="Add somebody" about="They can change the password after signing in.">
          <form onSubmit={(e) => void submit(e)} className="space-y-3">
            <Field label="Name"><Input name="name" required minLength={2} maxLength={60} autoComplete="off" /></Field>
            <Field label="Role"><Choice name="role" defaultValue="viewer">{ROLE_NAMES.map((r) => <option key={r} value={r}>{r}: {ROLES[r]}</option>)}</Choice></Field>
            <Field label="First password" hint="At least 10 characters"><Input name="password" type="password" required minLength={10} maxLength={200} autoComplete="new-password" /></Field>
            <Wrong>{add.wrong}</Wrong>
            <Button type="submit" variant="primary" size="md" disabled={add.busy}><UserPlus />Add account</Button>
          </form>
        </Panel>
      </div>
    </article>
  );
}
