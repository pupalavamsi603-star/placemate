import { Link } from "react-router-dom";
import { ArrowUpRight, BarChart3, FileCheck2, Hexagon, ShieldCheck } from "lucide-react";

const IMG_STUDENT =
  "https://images.unsplash.com/photo-1513258496099-48168024aec0?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NjAzNTl8MHwxfHNlYXJjaHwyfHxzdHVkZW50JTIwc3R1ZHlpbmclMjBsYXB0b3B8ZW58MHx8fHwxNzg2NTQzODgwfDA&ixlib=rb-4.1.0&q=85";
const IMG_UNIVERSITY =
  "https://images.unsplash.com/photo-1689366154849-b8e58a995fbc?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NTYxNzV8MHwxfHNlYXJjaHwyfHx1bml2ZXJzaXR5JTIwbW9kZXJuJTIwYXJjaGl0ZWN0dXJlfGVufDB8fHx8MTc4NjU0Mzg4MHww&ixlib=rb-4.1.0&q=85";
const IMG_DATA =
  "https://images.unsplash.com/photo-1644088379091-d574269d422f?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NjA1MTN8MHwxfHNlYXJjaHwyfHxkYXRhJTIwYW5hbHl0aWNzJTIwYWJzdHJhY3R8ZW58MHx8fHwxNzg2NTQzODgwfDA&ixlib=rb-4.1.0&q=85";

const ROLES = [
  {
    key: "student",
    label: "01 / Student",
    title: "Build a placement profile",
    copy: "Upload your resume, take skill assessments and see exactly which gaps stand between you and your target role.",
    image: IMG_STUDENT,
    login: "/student/login",
    signup: "/student/signup",
    icon: BarChart3,
  },
  {
    key: "coordinator",
    label: "02 / Placement Coordinator",
    title: "Monitor your department",
    copy: "Verified access to your own institution and department only. Review resumes, mark readiness, publish openings.",
    image: IMG_UNIVERSITY,
    login: "/coordinator/login",
    signup: "/coordinator/signup",
    icon: FileCheck2,
  },
  {
    key: "admin",
    label: "03 / Administrator",
    title: "Govern the ecosystem",
    copy: "Manage approved institutions and verified domains, disable accounts and review the full audit trail.",
    image: IMG_DATA,
    login: "/admin/login",
    signup: null,
    icon: ShieldCheck,
  },
];

export default function Landing() {
  return (
    <div className="min-h-screen bg-background">
      <header className="sticky top-0 z-40 border-b border-border bg-white/75 backdrop-blur-xl">
        <div className="mx-auto flex max-w-[1400px] items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2">
            <Hexagon className="h-5 w-5" strokeWidth={2.5} />
            <span className="font-display text-lg font-semibold tracking-tight">PlacementIQ</span>
          </div>
          <nav className="flex items-center gap-1 font-mono text-[11px] uppercase tracking-[0.16em]">
            <Link
              to="/student/login"
              data-testid="nav-student-login"
              className="px-3 py-2 text-muted-foreground transition-colors duration-200 hover:text-foreground"
            >
              Student
            </Link>
            <Link
              to="/coordinator/login"
              data-testid="nav-coordinator-login"
              className="px-3 py-2 text-muted-foreground transition-colors duration-200 hover:text-foreground"
            >
              Coordinator
            </Link>
            <Link
              to="/admin/login"
              data-testid="nav-admin-login"
              className="px-3 py-2 text-muted-foreground transition-colors duration-200 hover:text-foreground"
            >
              Admin
            </Link>
          </nav>
        </div>
      </header>

      <section className="relative overflow-hidden border-b border-border">
        <div className="mx-auto grid max-w-[1400px] gap-16 px-6 py-20 lg:grid-cols-[1.15fr_0.85fr] lg:py-28">
          <div className="rise">
            <p className="mb-6 font-mono text-xs uppercase tracking-[0.22em] text-muted-foreground">
              Skill-gap intelligence for campus placement
            </p>
            <h1 className="max-w-3xl font-display text-4xl font-semibold leading-[0.95] tracking-tighter sm:text-5xl lg:text-6xl">
              Know the gap.
              <br />
              <span className="relative inline-block">
                Close the gap.
                <span className="absolute -bottom-1 left-0 h-3 w-full bg-volt/70" aria-hidden="true" />
              </span>
              <br />
              Get placed.
            </h1>
            <p className="mt-8 max-w-xl text-base leading-relaxed text-muted-foreground">
              Students measure readiness against real role requirements. Coordinators see only their own department,
              with every resume view and score access recorded.
            </p>
            <div className="mt-10 flex flex-wrap items-center gap-3">
              <Link
                to="/student/signup"
                data-testid="hero-student-cta"
                className="group inline-flex items-center gap-2 rounded-full bg-[#0A0A0A] px-6 py-3 text-sm font-medium text-white transition-transform duration-200 hover:-translate-y-1"
              >
                Create student account
                <ArrowUpRight className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-0.5" />
              </Link>
              <Link
                to="/coordinator/signup"
                data-testid="hero-coordinator-cta"
                className="inline-flex items-center gap-2 rounded-full border border-foreground/20 px-6 py-3 text-sm font-medium transition-colors duration-200 hover:bg-foreground hover:text-background"
              >
                Register as coordinator
              </Link>
            </div>
            <dl className="mt-16 grid max-w-lg grid-cols-3 gap-px overflow-hidden border border-border bg-border">
              {[
                ["12", "Tracked skills"],
                ["5", "Target roles"],
                ["4", "Assessment sets"],
              ].map(([value, label]) => (
                <div key={label} className="bg-card p-5">
                  <dt className="font-mono text-2xl font-bold">{value}</dt>
                  <dd className="mt-1 font-mono text-[10px] uppercase tracking-widest text-muted-foreground">
                    {label}
                  </dd>
                </div>
              ))}
            </dl>
          </div>

          <div className="relative hidden lg:block">
            <div className="absolute inset-x-6 top-8 h-full overflow-hidden border border-border bg-[#0A0A0A] grain">
              <img src={IMG_DATA} alt="Skill gap analytics" className="h-72 w-full object-cover opacity-60" />
              <div className="h-px w-full beam" />
              <div className="space-y-4 p-8">
                <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-volt">Sample readiness output</p>
                {[
                  ["Data Structures", 92],
                  ["Algorithms", 74],
                  ["Databases", 55],
                  ["Communication", 38],
                ].map(([skill, pct]) => (
                  <div key={skill}>
                    <div className="mb-1.5 flex items-baseline justify-between">
                      <span className="text-xs text-white/70">{skill}</span>
                      <span className="font-mono text-xs font-bold text-white">{pct}%</span>
                    </div>
                    <div className="h-1.5 w-full bg-white/10">
                      <div className="h-full bg-volt" style={{ width: `${pct}%` }} />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-[1400px] px-6 py-20">
        <h2 className="font-display text-lg font-semibold tracking-tight md:text-lg">Choose your entry point</h2>
        <p className="mt-2 max-w-xl text-sm text-muted-foreground">
          Each role has a dedicated portal. Accounts are activated by email verification, and coordinators must match an
          approved institution domain.
        </p>
        <div className="mt-10 grid gap-px overflow-hidden border border-border bg-border lg:grid-cols-3">
          {ROLES.map((role) => {
            const Icon = role.icon;
            return (
              <article key={role.key} className="group flex flex-col bg-card" data-testid={`entry-${role.key}`}>
                <div className="relative h-44 overflow-hidden bg-[#0A0A0A]">
                  <img
                    src={role.image}
                    alt=""
                    className="h-full w-full object-cover opacity-55 transition-transform duration-500 group-hover:scale-105"
                  />
                  <Icon className="absolute bottom-4 left-6 h-6 w-6 text-volt" strokeWidth={2} />
                </div>
                <div className="flex flex-1 flex-col p-8">
                  <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted-foreground">{role.label}</p>
                  <h3 className="mt-3 font-display text-2xl font-semibold tracking-tight">{role.title}</h3>
                  <p className="mt-3 flex-1 text-sm leading-relaxed text-muted-foreground">{role.copy}</p>
                  <div className="mt-8 flex items-center gap-3">
                    <Link
                      to={role.login}
                      data-testid={`entry-${role.key}-login`}
                      className="inline-flex items-center gap-1.5 rounded-full bg-[#0A0A0A] px-5 py-2.5 text-sm font-medium text-white transition-transform duration-200 hover:-translate-y-1"
                    >
                      Sign in <ArrowUpRight className="h-3.5 w-3.5" />
                    </Link>
                    {role.signup ? (
                      <Link
                        to={role.signup}
                        data-testid={`entry-${role.key}-signup`}
                        className="text-sm font-medium underline decoration-volt decoration-2 underline-offset-4 transition-colors duration-200 hover:text-muted-foreground"
                      >
                        Create account
                      </Link>
                    ) : (
                      <span className="font-mono text-[10px] uppercase tracking-widest text-muted-foreground">
                        Invite only
                      </span>
                    )}
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      </section>

      <footer className="border-t border-border bg-[#0A0A0A] px-6 py-10">
        <div className="mx-auto flex max-w-[1400px] flex-wrap items-center justify-between gap-4">
          <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-white/40">
            PlacementIQ · Sensitive student data hidden by default
          </p>
          <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-white/40">
            Resume access is consent-gated and audited
          </p>
        </div>
      </footer>
    </div>
  );
}
