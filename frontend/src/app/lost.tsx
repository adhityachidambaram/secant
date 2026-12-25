import { Link, useRouteError } from "react-router";
import { Button } from "@/components/ui/button";
import { Empty, Failed } from "@/components/ui/states";

export const Lost = () => (
  <div className="p-6"><Empty title="There is no page at this address." action={<Button asChild><Link to="/">Go to the Command Center</Link></Button>}>The link may be old, or the address was typed by hand.</Empty></div>
);

export function RouteFailed() {
  const problem = useRouteError();
  return <main className="p-6"><Failed problem={problem} retry={() => location.reload()} /><Button variant="link" className="ml-6" asChild><Link to="/">Go to the Command Center</Link></Button></main>;
}
