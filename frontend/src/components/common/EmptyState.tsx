import type { ReactNode } from "react";

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon: ReactNode;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-zinc-300 bg-white px-6 py-10 text-center">
      <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-orange-50 text-[#FF5722] border border-orange-200">
        {icon}
      </div>
      <h4 className="text-sm font-bold text-[#0A0A0A]">{title}</h4>
      <p className="mt-1 max-w-xs text-xs text-[#52525B]">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}
