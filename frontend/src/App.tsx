import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { AppShell } from "@/components/layout/app-shell";
import { ThemeProvider } from "@/components/theme-provider";
import { DocsPage } from "@/pages/docs-page";
import { EvaluationPage } from "@/pages/evaluation-page";
import { ExplorerPage } from "@/pages/explorer-page";
import { FeedbackPage } from "@/pages/feedback-page";
import { HealthPage } from "@/pages/health-page";
import { HistoryPage } from "@/pages/history-page";
import { OverviewPage } from "@/pages/overview-page";
import { RegistryPage } from "@/pages/registry-page";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

export function App() {
  return (
    <ThemeProvider>
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <Routes>
            <Route element={<AppShell />} path="/">
              <Route element={<OverviewPage />} index />
              <Route element={<ExplorerPage />} path="explorer" />
              <Route element={<EvaluationPage />} path="evaluation" />
              <Route element={<RegistryPage />} path="registry" />
              <Route element={<HistoryPage />} path="history" />
              <Route element={<FeedbackPage />} path="feedback" />
              <Route element={<HealthPage />} path="health" />
              <Route element={<DocsPage />} path="docs" />
              <Route element={<Navigate replace to="/" />} path="*" />
            </Route>
          </Routes>
        </BrowserRouter>
      </QueryClientProvider>
    </ThemeProvider>
  );
}
