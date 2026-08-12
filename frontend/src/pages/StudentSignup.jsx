import SignupForm from "@/components/SignupForm";

export default function StudentSignup() {
  return (
    <SignupForm
      role="student"
      label="Student registration"
      title="Create your placement profile"
      subtitle="Your institution and department are required so the right coordinator can support you."
      loginPath="/student/login"
      image="https://images.unsplash.com/photo-1513258496099-48168024aec0?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NjAzNTl8MHwxfHNlYXJjaHwyfHxzdHVkZW50JTIwc3R1ZHlpbmclMjBsYXB0b3B8ZW58MHx8fHwxNzg2NTQzODgwfDA&ixlib=rb-4.1.0&q=85"
      consentText="I accept the terms of use and privacy notice. I understand my resume, assessment scores and readiness status become visible to the verified placement coordinator of my department only after I explicitly enable sharing in my profile, and that every access is recorded."
    />
  );
}
