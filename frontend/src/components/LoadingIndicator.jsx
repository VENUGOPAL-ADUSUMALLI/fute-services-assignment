import { Loader2 } from "lucide-react";

export default function LoadingIndicator({ label = "Loading…", fullScreen = false }) {
  const inner = (
    <div className="flex items-center gap-2 text-sm text-slate-500">
      <Loader2 className="h-4 w-4 animate-spin" /> {label}
    </div>
  );
  if (fullScreen) return <div className="flex min-h-screen items-center justify-center">{inner}</div>;
  return <div className="py-8 flex justify-center">{inner}</div>;
}
