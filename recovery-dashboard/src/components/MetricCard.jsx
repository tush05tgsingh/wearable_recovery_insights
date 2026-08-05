import{
    Activity, 
    Moon,
    HeartPulse,
    Heart
} from "lucide-react";

const icons = {
    recovery: Activity,
    sleep: Moon,
    hrv: HeartPulse,
    resting: Heart,
};

const colors = {
    recovery: "bg-emerald-50 text-emerald-600",
    sleep: "bg-indigo-50 text-indigo-600",
    hrv: "bg-purple-50 text-purple-600",
    resting: "bg-rose-50 text-rose-600",
}

export default function MetricCard({
    type, 
    title,
    value, 
    unit,
    subtitle,
}) {
    const Icon = icons[type];

    return(
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:shadow-md">
        <div className="flex items-center justify-between">
            <div>
                <p className="text-sm font-medium text-slate-500" >
                    {title}
                </p>

                <div className="mt-3 flex items-baseline gap-2">
                    <span className="text-3xl font-bold text-slate-900">{value}</span>

                    {unit && (
                        <span className="text-sm text-slate-500">
                            {unit}
                        </span>
                    )}
                </div>

                <p className="mt-2 text-xs text-slate-500">
                    {subtitle}
                </p>
            </div>

            <div className={`rounded-xl p-3 ${colors[type]}`}>
                <Icon size={24} />
            </div>
        </div>
    </div>
    );

}