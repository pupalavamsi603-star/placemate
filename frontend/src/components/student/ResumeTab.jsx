import { useRef, useState } from "react";
import { toast } from "sonner";
import { Eye, FileText, Loader2, Upload } from "lucide-react";
import { Button } from "@/components/ui/button";
import { api, fileUrl, formatApiError } from "@/lib/api";

export const ResumeTab = ({ profile, onSaved }) => {
  const inputRef = useRef(null);
  const [uploading, setUploading] = useState(false);

  const upload = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    const body = new FormData();
    body.append("file", file);
    setUploading(true);
    try {
      await api.post("/student/resume", body, { headers: { "Content-Type": "multipart/form-data" } });
      toast.success("Resume uploaded to secure object storage");
      onSaved();
    } catch (err) {
      toast.error(formatApiError(err));
    } finally {
      setUploading(false);
      if (inputRef.current) inputRef.current.value = "";
    }
  };

  const view = async () => {
    try {
      const { data } = await api.get("/student/resume/link");
      window.open(fileUrl(data.download_token), "_blank", "noopener");
    } catch (err) {
      toast.error(formatApiError(err));
    }
  };

  return (
    <div className="grid gap-6 lg:grid-cols-[1.4fr_1fr]" data-testid="student-resume-tab">
      <section className="border border-border bg-card p-8">
        <h3 className="font-display text-xl font-semibold tracking-tight">Resume</h3>
        <p className="mt-1 text-sm text-muted-foreground">
          PDF only, max 5 MB. Stored in object storage — never inside the database.
        </p>

        <div className="mt-8 border border-dashed border-foreground/25 bg-muted/40 p-10 text-center">
          <FileText className="mx-auto h-8 w-8 text-muted-foreground" strokeWidth={1.5} />
          {profile.resume_file_id ? (
            <>
              <p className="mt-4 font-mono text-sm font-bold" data-testid="resume-filename">
                {profile.resume_filename}
              </p>
              <p className="mt-1 text-xs text-muted-foreground">Uploaded and linked to your profile</p>
            </>
          ) : (
            <p className="mt-4 text-sm text-muted-foreground">No resume uploaded yet</p>
          )}

          <input ref={inputRef} type="file" accept="application/pdf" onChange={upload} className="hidden"
            data-testid="resume-file-input" />
          <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
            <Button onClick={() => inputRef.current?.click()} disabled={uploading}
              className="rounded-full bg-[#0A0A0A] text-white transition-transform duration-200 hover:-translate-y-0.5 hover:bg-[#0A0A0A]"
              data-testid="resume-upload-button">
              {uploading ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Upload className="mr-2 h-4 w-4" />}
              {profile.resume_file_id ? "Replace resume" : "Upload resume"}
            </Button>
            {profile.resume_file_id ? (
              <Button variant="outline" onClick={view} className="rounded-full" data-testid="resume-view-button">
                <Eye className="mr-2 h-4 w-4" /> View via signed link
              </Button>
            ) : null}
          </div>
        </div>
      </section>

      <aside className="border border-border bg-card p-8">
        <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-muted-foreground">How access works</p>
        <ul className="mt-5 space-y-4 text-sm text-muted-foreground">
          <li className="border-l-2 border-volt pl-4">
            Downloads use a signed link that expires in 5 minutes.
          </li>
          <li className="border-l-2 border-volt pl-4">
            Coordinators can only request a link if you enabled sharing and they own your department.
          </li>
          <li className="border-l-2 border-volt pl-4">
            Every coordinator resume view is written to the audit log with a timestamp.
          </li>
        </ul>
      </aside>
    </div>
  );
};

export default ResumeTab;
