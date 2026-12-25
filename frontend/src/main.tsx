import { QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "@/app/app";
import { TipProvider } from "@/components/ui/tip";
import { client } from "@/hooks/queries";
import "@/styles/index.css";

const root = document.getElementById("app");
if (root) {
  createRoot(root).render(
    <StrictMode>
      <QueryClientProvider client={client}>
        <TipProvider><App /></TipProvider>
      </QueryClientProvider>
    </StrictMode>,
  );
}
