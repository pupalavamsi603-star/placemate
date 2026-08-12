import { Link } from "react-router-dom";
import { ArrowLeft, Hexagon } from "lucide-react";

export const AuthShell = ({ label, title, subtitle, children, footer, image }) => (
  <div className="grid min-h-screen lg:grid-cols-[1.05fr_1fr]">
    <div className="relative hidden overflow-hidden bg-[#0A0A0A] lg:block grain">
      <img src={image} alt="" className="absolute inset-0 h-full w-full object-cover opacity-35" />
      <div className="relative z-10 flex h-full flex-col justify-between p-12">
        <Link to="/" className="flex items-center gap-2 text-white" data-testid="auth-home-link">
          <Hexagon className="h-5 w-5 text-volt" strokeWidth={2.5} />
          <span className="font-display text-lg font-semibold tracking-tight">PlacementIQ</span>
        </Link>
        <div className="max-w-md">
          <p className="mb-4 font-mono text-xs uppercase tracking-[0.2em] text-volt">{label}</p>
          <h2 className="font-display text-4xl font-light leading-[1.1] tracking-tighter text-white">
            Placement readiness, measured — not guessed.
          </h2>
          <p className="mt-6 text-sm leading-relaxed text-white/60">
            Skill-gap analytics, department-scoped coordinator oversight and audited access to every student record.
          </p>
        </div>
        <p className="font-mono text-[11px] uppercase tracking-widest text-white/30">
          Verified institutions only · Audited access
        </p>
      </div>
    </div>

    <div className="flex flex-col justify-center px-6 py-12 sm:px-12 lg:px-16">
      <div className="w-full max-w-md rise">
        <Link
          to="/"
          className="mb-10 inline-flex items-center gap-2 font-mono text-xs uppercase tracking-widest text-muted-foreground transition-colors duration-200 hover:text-foreground"
          data-testid="back-to-entry-points"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> All entry points
        </Link>
        <p className="mb-3 font-mono text-xs uppercase tracking-[0.2em] text-muted-foreground">{label}</p>
        <h1 className="font-display text-4xl font-semibold tracking-tighter sm:text-5xl">{title}</h1>
        {subtitle ? <p className="mt-4 text-sm text-muted-foreground">{subtitle}</p> : null}
        <div className="mt-10">{children}</div>
        {footer ? <div className="mt-8 border-t border-border pt-6 text-sm">{footer}</div> : null}
      </div>
    </div>
  </div>
);

export default AuthShell;
