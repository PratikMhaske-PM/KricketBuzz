export function SkeletonBlock({ className = "h-6 w-full" }: { className?: string }) {
  return <div className={`animate-pulse rounded-2xl bg-zinc-200/80 ${className}`} />;
}

export function MatchCentreSkeleton() {
  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 space-y-6">
      <SkeletonBlock className="h-44 rounded-3xl" />
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <SkeletonBlock className="lg:col-span-2 h-36 rounded-2xl" />
        <SkeletonBlock className="h-36 rounded-2xl" />
      </div>
      <SkeletonBlock className="h-80 rounded-2xl" />
    </div>
  );
}
