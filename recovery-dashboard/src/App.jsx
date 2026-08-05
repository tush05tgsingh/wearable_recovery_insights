import { useEffect, useState } from "react";

import Header from "./components/Header";
import MetricCard from "./components/MetricCard";
import DeviceBadge from "./components/DeviceBadge";
import RecoveryChart from "./components/RecoveryChart";
import DeviceComparison from "./components/DeviceComparison";

function buildDeviceScores(latest) {
  if (!latest) return [];

  return [
    {
      device: "WHOOP",
      recovery_score: latest.recovery_whoop,
      sleep_score: latest.sleep_score,
      hrv_ms: latest.hrv,
      resting_heart_rate: latest.rhr,
    },
    {
      device: "Garmin",
      recovery_score: latest.recovery_garmin,
      sleep_score: latest.sleep_score,
      hrv_ms: latest.hrv,
      resting_heart_rate: latest.rhr,
    },
    {
      device: "Oura",
      recovery_score: latest.recovery_oura,
      sleep_score: latest.sleep_score,
      hrv_ms: latest.hrv,
      resting_heart_rate: latest.rhr,
    },
  ];
}

function average(values) {
  const clean = values.filter((v) => v !== null && v !== undefined);
  if (!clean.length) return null;
  return Math.round(clean.reduce((sum, v) => sum + v, 0) / clean.length);
}

function App() {

  const [dashboard, setDashboard] = useState(null);

  const [devices, setDevices] = useState([]);

  const [loading, setLoading] = useState(true);

  const [error, setError] = useState(null);


  async function fetchDashboard() {

    try {

      setLoading(true);

      setError(null);

      // Fetch aggregated dashboard data

      const dashboardResponse = await fetch(
        `/api/comparison`
      );

      if (!dashboardResponse.ok) {
        throw new Error(
          "Failed to fetch dashboard data"
        );
      }

      const dashboardData =
        await dashboardResponse.json();

      // API returns results oldest -> newest; "today" is the last entry
      const latest =
        dashboardData.results[dashboardData.results.length - 1];

      setDashboard(dashboardData);

      setDevices(buildDeviceScores(latest));

    } catch (err) {

      console.error(err);

      setError(
        "Unable to load recovery data. Make sure your FastAPI server is running."
      );

    } finally {

      setLoading(false);

    }
  }


  useEffect(() => {

    fetchDashboard();

  }, []);


  if (loading) {

    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">

        <div className="text-center">

          <div className="mx-auto h-10 w-10 animate-spin rounded-full border-4 border-slate-200 border-t-slate-900" />

          <p className="mt-4 text-sm text-slate-500">
            Loading recovery data...
          </p>

        </div>

      </div>
    );

  }


  if (error) {

    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">

        <div className="max-w-md rounded-2xl border border-red-200 bg-white p-8 text-center shadow-sm">

          <h2 className="text-lg font-semibold text-slate-900">
            Something went wrong
          </h2>

          <p className="mt-2 text-sm text-slate-500">
            {error}
          </p>

          <button
            onClick={fetchDashboard}
            className="mt-6 rounded-lg bg-slate-900 px-5 py-2.5 text-sm font-medium text-white hover:bg-slate-800"
          >
            Try Again
          </button>

        </div>

      </div>
    );

  }


  // API returns results oldest -> newest; "today" is the last entry
  const latest = dashboard.results[dashboard.results.length - 1];
  const trend = dashboard.results.map((r) => ({
    date: r.date,
    recovery: r.average_recovery_score,
  }));
  const avgRecoveryScore = average(
    dashboard.results.map((r) => r.average_recovery_score)
  );
  const avgSleepScore = average(dashboard.results.map((r) => r.sleep_score));

  return (

    <div className="min-h-screen bg-slate-50">

      <Header
        onRefresh={fetchDashboard}
      />

      <main className="mx-auto max-w-7xl px-6 py-8">


        {/* Page Header */}

        <div className="mb-8">

          <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">

            <div>

              <p className="text-sm font-medium text-slate-500">
                {latest.date}
              </p>

              <h2 className="mt-1 text-3xl font-bold tracking-tight text-slate-800">
                Good morning 👋
              </h2>

              <p className="mt-2 text-slate-500">
                Here's how your body is recovering today.
              </p>

            </div>

          </div>

        </div>


        {/* Metric Cards */}

        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">

          <MetricCard
            type="recovery"
            title="Recovery Score"
            value={
              latest.average_recovery_score
            }
            unit="/ 100"
            subtitle="Across all connected wearables"
          />

          <MetricCard
            type="sleep"
            title="Sleep Score"
            value={
              latest.sleep_score
            }
            unit="/ 100"
            subtitle="Last night's sleep quality"
          />

          <MetricCard
            type="hrv"
            title="Average HRV"
            value={
              latest.hrv
            }
            unit="ms"
            subtitle="Heart rate variability"
          />

          <MetricCard
            type="resting"
            title="Resting Heart Rate"
            value={
              latest.rhr
            }
            unit="bpm"
            subtitle="Average resting heart rate"
          />

        </div>


        {/* Charts */}

        <div className="mt-8 grid gap-6 lg:grid-cols-2">

          <RecoveryChart data={trend} />

          <DeviceComparison
            devices={devices}
          />

        </div>


        {/* Device Details */}

        <div className="mt-8 rounded-2xl border border-slate-200 bg-white shadow-sm">

          <div className="border-b border-slate-200 p-6">

            <h2 className="text-lg font-semibold text-slate-900">
              Wearable Details
            </h2>

            <p className="mt-1 text-sm text-slate-500">
              Recovery metrics from each connected device
            </p>

          </div>


          <div className="divide-y divide-slate-100">

            {devices.map((device) => (

              <div
                key={device.device}
                className="grid gap-4 p-6 sm:grid-cols-5 sm:items-center"
              >

                <div className="font-semibold text-slate-900">
                  {device.device}
                </div>


                <div>

                  <p className="text-xs text-slate-500">
                    Recovery
                  </p>

                  <p className="mt-1 font-semibold">
                    {device.recovery_score ?? "—"}
                  </p>

                </div>


                <div>

                  <p className="text-xs text-slate-500">
                    Sleep
                  </p>

                  <p className="mt-1 font-semibold">
                    {device.sleep_score ?? "—"}
                  </p>

                </div>


                <div>

                  <p className="text-xs text-slate-500">
                    HRV
                  </p>

                  <p className="mt-1 font-semibold">
                    {device.hrv_ms
                      ? `${device.hrv_ms} ms`
                      : "—"}
                  </p>

                </div>


                <div>

                  <p className="text-xs text-slate-500">
                    Resting HR
                  </p>

                  <p className="mt-1 font-semibold">
                    {device.resting_heart_rate
                      ? `${device.resting_heart_rate} bpm`
                      : "—"}
                  </p>

                </div>

              </div>

            ))}

          </div>

        </div>


        {/* Recovery Insight */}

        <div className="mt-8 rounded-2xl border border-emerald-100 bg-emerald-50 p-6">

          <div className="flex gap-4">

            <div className="text-2xl">
              💡
            </div>

            <div>

              <h3 className="font-semibold text-emerald-900">
                Recovery Insight
              </h3>

              <p className="mt-1 text-sm leading-6 text-emerald-800">
                Your average recovery score is{" "}
                {avgRecoveryScore ?? "—"}.
                Your average sleep score is{" "}
                {avgSleepScore ?? "—"}.
                Keep monitoring your sleep and HRV
                to understand how your recovery changes
                over time.
              </p>

            </div>

          </div>

        </div>

      </main>
       
    </div>

  );
}

export default App;