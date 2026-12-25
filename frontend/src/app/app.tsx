import { useEffect, useState } from "react";
import { RouterProvider } from "react-router/dom";
import { Failed, Working } from "@/components/ui/states";
import { client, forgetEverything, keys, useMe } from "@/hooks/queries";
import { Problem, whenSignedOut } from "@/services/api";
import { useReview } from "@/stores/review";
import { router } from "./routes";
import { SignIn } from "./sign-in";

// Nobody sees a page before the service has said who they are.
export function App() {
  const me = useMe(), [ended, setEnded] = useState(false);
  useEffect(() => whenSignedOut(() => {
    useReview.getState().end();
    setEnded(client.getQueryData(keys.me) !== undefined && client.getQueryData(keys.me) !== null);
    forgetEverything();
  }), []);
  if (me.data) return <RouterProvider router={router} />;
  if (me.isPending) return <Working className="grid min-h-dvh place-items-center">Reaching the service</Working>;
  if (me.isError && !(me.error instanceof Problem && me.error.status === 401)) return <main className="grid min-h-dvh place-items-center"><Failed problem={me.error} retry={() => void me.refetch()} /></main>;
  return <SignIn note={ended ? "Your session has ended. Sign in again." : null} />;
}
