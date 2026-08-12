import { useState } from "react";
import { toast } from "sonner";
import { Loader2, Save } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { api, formatApiError } from "@/lib/api";

const Field = ({ label, children, hint }) => (
  <div>
    <Label className="font-mono text-[11px] uppercase tracking-widest text-muted-foreground">{label}</Label>
    <div className="mt-2">{children}</div>
    {hint ? <p className="mt-1.5 text-xs text-muted-foreground">{hint}</p> : null}
  </div>
);

export const ProfileTab = ({ profile, roles, user, onSaved }) => {
  const [form, setForm] = useState({
    roll_number: profile.roll_number || "",
    degree: profile.degree || "",
    graduation_year: profile.graduation_year || "",
    cgpa: profile.cgpa ?? "",
    target_role: profile.target_role || "",
    headline: profile.headline || "",
    skills: (profile.skills || []).join(", "),
    projects_count: profile.projects_count || 0,
    internships_count: profile.internships_count || 0,
    share_consent: Boolean(profile.share_consent),
  });
  const [saving, setSaving] = useState(false);

  const set = (key, value) => setForm((prev) => ({ ...prev, [key]: value }));

  const save = async () => {
    setSaving(true);
    try {
      const payload = {
        roll_number: form.roll_number || null,
        degree: form.degree || null,
        graduation_year: form.graduation_year ? Number(form.graduation_year) : null,
        cgpa: form.cgpa === "" ? null : Number(form.cgpa),
        target_role: form.target_role || null,
        headline: form.headline || null,
        skills: form.skills.split(",").map((s) => s.trim()).filter(Boolean),
        projects_count: Number(form.projects_count) || 0,
        internships_count: Number(form.internships_count) || 0,
        share_consent: form.share_consent,
      };
      Object.keys(payload).forEach((k) => payload[k] === null && delete payload[k]);
      await api.put("/student/profile", payload);
      toast.success("Profile saved");
      onSaved();
    } catch (err) {
      toast.error(formatApiError(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="grid gap-6 lg:grid-cols-[1.4fr_1fr]" data-testid="student-profile-tab">
      <section className="border border-border bg-card p-8">
        <h3 className="font-display text-xl font-semibold tracking-tight">Placement profile</h3>
        <p className="mt-1 text-sm text-muted-foreground">
          Completeness feeds directly into your readiness score.
        </p>
        <div className="mt-8 grid gap-6 sm:grid-cols-2">
          <Field label="Roll number">
            <Input value={form.roll_number} onChange={(e) => set("roll_number", e.target.value)}
              className="h-11 rounded-sm" data-testid="profile-roll-number" />
          </Field>
          <Field label="Degree">
            <Input value={form.degree} onChange={(e) => set("degree", e.target.value)} placeholder="B.Tech"
              className="h-11 rounded-sm" data-testid="profile-degree" />
          </Field>
          <Field label="Graduation year">
            <Input type="number" value={form.graduation_year} onChange={(e) => set("graduation_year", e.target.value)}
              className="h-11 rounded-sm" data-testid="profile-graduation-year" />
          </Field>
          <Field label="CGPA (0-10)">
            <Input type="number" step="0.01" value={form.cgpa} onChange={(e) => set("cgpa", e.target.value)}
              className="h-11 rounded-sm" data-testid="profile-cgpa" />
          </Field>
          <Field label="Target role">
            <Select value={form.target_role} onValueChange={(v) => set("target_role", v)}>
              <SelectTrigger className="h-11 rounded-sm" data-testid="profile-target-role">
                <SelectValue placeholder="Select target role" />
              </SelectTrigger>
              <SelectContent>
                {roles.map((r) => (
                  <SelectItem key={r} value={r} data-testid={`role-option-${r.replace(/[^a-z]/gi, "-").toLowerCase()}`}>
                    {r}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </Field>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Projects">
              <Input type="number" value={form.projects_count} onChange={(e) => set("projects_count", e.target.value)}
                className="h-11 rounded-sm" data-testid="profile-projects" />
            </Field>
            <Field label="Internships">
              <Input type="number" value={form.internships_count}
                onChange={(e) => set("internships_count", e.target.value)} className="h-11 rounded-sm"
                data-testid="profile-internships" />
            </Field>
          </div>
        </div>
        <div className="mt-6 space-y-6">
          <Field label="Headline">
            <Input value={form.headline} onChange={(e) => set("headline", e.target.value)}
              placeholder="Final-year CS student targeting backend roles" className="h-11 rounded-sm"
              data-testid="profile-headline" />
          </Field>
          <Field label="Skills (comma separated)" hint="Declared skills add context for the AI recommendations.">
            <Textarea value={form.skills} onChange={(e) => set("skills", e.target.value)} rows={3}
              className="rounded-sm" data-testid="profile-skills" />
          </Field>
        </div>
        <Button onClick={save} disabled={saving}
          className="mt-8 rounded-full bg-[#0A0A0A] text-white transition-transform duration-200 hover:-translate-y-0.5 hover:bg-[#0A0A0A]"
          data-testid="profile-save-button">
          {saving ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Save className="mr-2 h-4 w-4" />}
          Save profile
        </Button>
      </section>

      <aside className="space-y-6">
        <div className="border border-border bg-card p-8">
          <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted-foreground">Institution binding</p>
          <p className="mt-3 font-display text-lg font-semibold tracking-tight">{user.institution_name || "—"}</p>
          <p className="mt-1 font-mono text-xs uppercase tracking-widest text-muted-foreground">
            {profile.department}
          </p>
          <p className="mt-4 text-xs leading-relaxed text-muted-foreground">
            Only the verified coordinator of this institution and department can ever be shown your record.
          </p>
        </div>

        <div className="border border-border bg-[#0A0A0A] p-8 text-white">
          <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-volt">Privacy consent</p>
          <div className="mt-5 flex items-start justify-between gap-6">
            <div>
              <p className="text-sm font-medium">Share resume &amp; scores with my coordinator</p>
              <p className="mt-2 text-xs leading-relaxed text-white/60">
                While this is off, coordinators see your name and readiness label only — no resume, email, CGPA or score.
                Every view they make is recorded in the audit log.
              </p>
            </div>
            <Switch checked={form.share_consent} onCheckedChange={(v) => set("share_consent", Boolean(v))}
              data-testid="profile-share-consent" />
          </div>
          <p className="mt-5 font-mono text-[10px] uppercase tracking-widest text-white/40">
            Remember to save after changing consent
          </p>
        </div>
      </aside>
    </div>
  );
};

export default ProfileTab;
