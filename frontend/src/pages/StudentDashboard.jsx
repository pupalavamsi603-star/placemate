import { useCallback, useEffect, useState } from "react";
import { Loader2 } from "lucide-react";
import DashShell from "@/components/DashShell";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import ProfileTab from "@/components/student/ProfileTab";
import ResumeTab from "@/components/student/ResumeTab";
import AssessmentsTab from "@/components/student/AssessmentsTab";
import SkillGapTab from "@/components/student/SkillGapTab";
import JobsTab from "@/components/student/JobsTab";
import { useAuth } from "@/context/AuthContext";
import { api, formatApiError } from "@/lib/api";

const TABS = [
  ["profile", "Profile"],
  ["resume", "Resume"],
  ["assessments", "Assessments"],
  ["skillgap", "Skill gap"],
  ["jobs", "Jobs"],
];

export default function StudentDashboard() {
  const { user } = useAuth();
  const [state, setState] = useState(null);
  const [roles, setRoles] = useState([]);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const { data } = await api.get("/student/profile");
      setState(data);
    } catch (err) {
      setError(formatApiError(err));
    }
  }, []);

  useEffect(() => {
    load();
    api.get("/student/meta").then(({ data }) => setRoles(data.roles)).catch(() => setRoles([]));
  }, [load]);

  if (error) {
    return (
      <DashShell>
        <p className="text-sm text-destructive" data-testid="student-dashboard-error">{error}</p>
      </DashShell>
    );
  }

  if (!state) {
    return (
      <DashShell>
        <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
      </DashShell>
    );
  }

  const { profile, latest_report: report, effective_readiness: readiness } = state;

  return (
    <DashShell
      scopeLabel={`Your record is visible to ${user.institution_name || "your institution"} · ${profile.department} coordinators ${
        profile.share_consent ? "— sharing enabled" : "— sharing disabled by you"
      }`}
    >
      <div className="mb-10 rise">
        <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-muted-foreground">Student workspace</p>
        <h1 className="mt-3 font-display text-4xl font-semibold tracking-tighter sm:text-5xl">
          {user.name.split(" ")[0]}, here is your readiness
        </h1>
      </div>

      <Tabs defaultValue="profile">
        <TabsList className="mb-8 h-auto w-full justify-start gap-1 rounded-none border-b border-border bg-transparent p-0">
          {TABS.map(([value, label]) => (
            <TabsTrigger
              key={value}
              value={value}
              data-testid={`student-tab-${value}`}
              className="rounded-none border-b-2 border-transparent px-4 py-3 font-mono text-[11px] uppercase tracking-[0.16em] data-[state=active]:border-foreground data-[state=active]:bg-transparent data-[state=active]:shadow-none"
            >
              {label}
            </TabsTrigger>
          ))}
        </TabsList>

        <TabsContent value="profile">
          <ProfileTab profile={profile} roles={roles} user={user} onSaved={load} />
        </TabsContent>
        <TabsContent value="resume">
          <ResumeTab profile={profile} onSaved={load} />
        </TabsContent>
        <TabsContent value="assessments">
          <AssessmentsTab onGraded={load} />
        </TabsContent>
        <TabsContent value="skillgap">
          <SkillGapTab profile={profile} report={report} roles={roles} readiness={readiness} onAnalyzed={load} />
        </TabsContent>
        <TabsContent value="jobs">
          <JobsTab />
        </TabsContent>
      </Tabs>
    </DashShell>
  );
}
