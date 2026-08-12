import { Hexagon, LogOut } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/context/AuthContext";

export const DashShell = ({ scopeLabel, children, tabs }) => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const signOut = async () => {
    await logout();
    navigate(`/${user?.role || "student"}/login`);
  };

  return (
    <div className="min-h-screen bg-background">
      <header className="sticky top-0 z-40 border-b border-border bg-white/80 backdrop-blur-xl">
        <div className="mx-auto flex max-w-[1400px] items-center justify-between gap-6 px-6 py-4">
          <div className="flex items-center gap-3">
            <Hexagon className="h-5 w-5" strokeWidth={2.5} />
            <span className="font-display text-base font-semibold tracking-tight">PlacementIQ</span>
            <span className="hidden font-mono text-[10px] uppercase tracking-[0.18em] text-muted-foreground sm:inline">
              / {user?.role}
            </span>
          </div>
          <div className="flex items-center gap-4">
            <div className="hidden text-right sm:block">
              <p className="text-sm font-medium leading-tight">{user?.name}</p>
              <p className="font-mono text-[10px] uppercase tracking-widest text-muted-foreground">{user?.email}</p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={signOut}
              data-testid="logout-button"
              className="rounded-full border-foreground/20 transition-colors duration-200 hover:bg-foreground hover:text-background"
            >
              <LogOut className="mr-2 h-3.5 w-3.5" /> Sign out
            </Button>
          </div>
        </div>
        {scopeLabel ? (
          <div className="border-t border-border bg-[#0A0A0A] px-6 py-2" data-testid="access-scope-banner">
            <p className="mx-auto max-w-[1400px] font-mono text-[11px] uppercase tracking-[0.18em] text-volt">
              {scopeLabel}
            </p>
          </div>
        ) : null}
        {tabs}
      </header>
      <main className="mx-auto max-w-[1400px] px-6 py-10">{children}</main>
    </div>
  );
};

export default DashShell;
