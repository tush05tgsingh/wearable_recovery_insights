import {RefreshCw, Activity} from "lucide-react";

export default function Header({ onRefresh }){
    return(
        <header className="border-b border-slate-200 bg-white">
            <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-5">
                <div className="flex items-center gap-3">
                    <div className="rounded-xl bg-slate-900 p-2.5 text-white">
                        <Activity size={22}/>
                    </div>
                    <div className="text-xl font-bold text-slate-900">
                        Recovery Dashboard
                    </div>
                    <p className="text-sm text-slate-500">
                        Your wearable health overview
                    </p>
                </div>
            </div>
            <button
                onClick={onRefresh}
                className="flex items-center gap=2 rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium text-slate-600 transition hover:bg-slate-50"
                >
                    <RefreshCw size={16} />
                </button>
        </header>
    );
}