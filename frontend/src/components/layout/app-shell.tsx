import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  BookOpen,
  Boxes,
  ClipboardList,
  FlaskConical,
  HeartPulse,
  LayoutDashboard,
  Menu,
  MessageSquare,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Sun,
} from "lucide-react";
import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";

import { useTheme } from "@/hooks/use-theme";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { getReady } from "@/lib/api";
import { queryKeys } from "@/lib/query-keys";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { to: "/", label: "Overview", icon: LayoutDashboard },
  { to: "/explorer", label: "Model Explorer", icon: FlaskConical },
  { to: "/evaluation", label: "Evaluation", icon: Activity },
  { to: "/registry", label: "Model Registry", icon: Boxes },
  { to: "/history", label: "Prediction History", icon: ClipboardList },
  { to: "/feedback", label: "Feedback", icon: MessageSquare },
  { to: "/health", label: "System Health", icon: HeartPulse },
  { to: "/docs", label: "Documentation", icon: BookOpen },
] as const;

export function AppShell() {
  const { theme, toggleTheme } = useTheme();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const readyQuery = useQuery({
    queryKey: queryKeys.ready,
    queryFn: getReady,
    refetchInterval: 15_000,
    retry: 1,
  });

  const demoMode = readyQuery.data?.adapter_mode === "demo";
  const connected = readyQuery.isSuccess && readyQuery.data.status === "ready";

  return (
    <div className="flex min-h-screen bg-[var(--background)] text-[var(--foreground)]">
      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-40 flex h-screen flex-col bg-[var(--sidebar)] text-[var(--sidebar-foreground)] transition-all md:sticky md:top-0",
          collapsed ? "w-[72px]" : "w-64",
          mobileOpen ? "translate-x-0" : "-translate-x-full md:translate-x-0",
        )}
      >
        <div className="flex h-14 items-center justify-between border-b border-white/10 px-3">
          {!collapsed ? (
            <div>
              <p className="text-sm font-semibold tracking-tight">NephroAI</p>
              <p className="text-[11px] text-[var(--sidebar-muted)]">Research workbench</p>
            </div>
          ) : (
            <span className="text-sm font-semibold">N</span>
          )}
          <Button
            aria-label={collapsed ? "Expand navigation" : "Collapse navigation"}
            className="hidden text-[var(--sidebar-foreground)] hover:bg-white/10 md:inline-flex"
            onClick={() => setCollapsed((value) => !value)}
            size="icon"
            variant="ghost"
          >
            {collapsed ? <PanelLeftOpen className="h-4 w-4" /> : <PanelLeftClose className="h-4 w-4" />}
          </Button>
        </div>
        <nav className="flex-1 space-y-1 p-2">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                className={({ isActive }) =>
                  cn(
                    "flex items-center gap-2 rounded-md px-2 py-2 text-sm text-[var(--sidebar-foreground)] hover:bg-white/10",
                    isActive && "bg-white/15 font-medium",
                    collapsed && "justify-center",
                  )
                }
                end={item.to === "/"}
                onClick={() => setMobileOpen(false)}
                to={item.to}
              >
                <Icon className="h-4 w-4 shrink-0" />
                {!collapsed ? <span>{item.label}</span> : <span className="sr-only">{item.label}</span>}
              </NavLink>
            );
          })}
        </nav>
      </aside>

      {mobileOpen ? (
        <button
          aria-label="Close navigation"
          className="fixed inset-0 z-30 bg-[#18354a]/40 md:hidden"
          onClick={() => setMobileOpen(false)}
          type="button"
        />
      ) : null}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-14 items-center justify-between border-b border-[var(--border)] bg-[var(--card)] px-4">
          <div className="flex items-center gap-2">
            <Button
              aria-label="Open navigation"
              className="md:hidden"
              onClick={() => setMobileOpen(true)}
              size="icon"
              variant="ghost"
            >
              <Menu className="h-4 w-4" />
            </Button>
            <p className="hidden text-sm text-[var(--muted-foreground)] sm:block">
              Internal research workspace · not a diagnostic device
            </p>
          </div>
          <div className="flex items-center gap-2">
            {demoMode ? <Badge variant="warning">Demo Mode</Badge> : null}
            <span
              className={cn(
                "inline-flex items-center gap-1.5 rounded-full border px-2 py-1 text-[11px] font-medium",
                connected
                  ? "border-transparent bg-[#d7eee3] text-[#1f6b4a] dark:bg-[#1b4332] dark:text-[#b7e4c7]"
                  : "border-transparent bg-[#f4d6d6] text-[#9b2c2c] dark:bg-[#5c2424] dark:text-[#f0a8a8]",
              )}
            >
              <span
                className={cn("h-1.5 w-1.5 rounded-full", connected ? "bg-[#1f6b4a]" : "bg-[#9b2c2c]")}
              />
              {readyQuery.isLoading ? "Checking API" : connected ? "API ready" : "API unavailable"}
            </span>
            <Button
              aria-label={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
              onClick={toggleTheme}
              size="icon"
              variant="secondary"
            >
              {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </Button>
          </div>
        </header>
        <main className="flex-1 p-4 md:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
