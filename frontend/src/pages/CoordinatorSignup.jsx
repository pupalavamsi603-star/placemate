import SignupForm from "@/components/SignupForm";

export default function CoordinatorSignup() {
  return (
    <SignupForm
      role="coordinator"
      label="Placement coordinator registration"
      title="Register coordinator access"
      subtitle="Your email domain must match the approved institution you select. Free-text institution names are not accepted."
      loginPath="/coordinator/login"
      image="https://images.unsplash.com/photo-1689366154849-b8e58a995fbc?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NTYxNzV8MHwxfHNlYXJjaHwyfHx1bml2ZXJzaXR5JTIwbW9kZXJuJTIwYXJjaGl0ZWN0dXJlfGVufDB8fHx8MTc4NjU0Mzg4MHww&ixlib=rb-4.1.0&q=85"
      consentText="I accept the terms of use and privacy notice. I confirm I am an authorised placement coordinator for the selected institution and department, and I understand that my resume views, score views, readiness changes and job edits are recorded in the audit log."
    />
  );
}
