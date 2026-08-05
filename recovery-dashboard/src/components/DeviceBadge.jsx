export default function DeviceBadge({ device}) {
    return(
        <div className="flex items-center gap-2 rounded-full border border-slate-200 bg-white px-4 py-2">
            <div className="h-2 w-2 rounded-full bg-emerald-500" />
            <span className="text-sm font-medium text-slate-700">
                {device}
            </span>
        </div>
    );
}