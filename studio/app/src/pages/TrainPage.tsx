import { useState } from "react";
import { useQuery } from "@tanstack/react-query";

interface TrainingJob {
  id: string;
  dataset_id: string;
  status: "pending" | "running" | "completed" | "failed";
  progress: number;
  created_at: string;
  completed_at?: string;
  output_voice?: string;
}

export default function TrainPage() {
  const [selectedDataset, setSelectedDataset] = useState("");

  const { data: datasets = [] } = useQuery<{ id: string; name: string }[]>({
    queryKey: ["datasets"],
    queryFn: async () => {
      const res = await fetch("http://localhost:8000/api/datasets");
      if (!res.ok) throw new Error("Failed to fetch datasets");
      return res.json();
    },
  });

  const { data: jobs = [], isLoading } = useQuery<TrainingJob[]>({
    queryKey: ["training-jobs"],
    queryFn: async () => {
      const res = await fetch("http://localhost:8000/api/training/jobs");
      if (!res.ok) throw new Error("Failed to fetch training jobs");
      return res.json();
    },
  });

  const handleStartTraining = async () => {
    if (!selectedDataset) return;
    // TODO: Start training job
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Train Voice</h1>
        <p className="text-gray-600 dark:text-gray-400 mt-1">
          Train a custom voice model from your dataset
        </p>
      </div>

      <div className="card p-6 space-y-4">
        <h3 className="text-lg font-medium text-gray-900 dark:text-white">New Training</h3>
        
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Select Dataset
          </label>
          <select
            value={selectedDataset}
            onChange={(e) => setSelectedDataset(e.target.value)}
            className="input"
          >
            <option value="">Choose a dataset...</option>
            {datasets.map((ds) => (
              <option key={ds.id} value={ds.id}>{ds.name}</option>
            ))}
          </select>
        </div>

        <div className="pt-2">
          <button
            onClick={handleStartTraining}
            disabled={!selectedDataset}
            className="btn btn-primary"
          >
            Start Training
          </button>
        </div>

        <div className="p-4 bg-yellow-50 dark:bg-yellow-900/20 rounded-lg">
          <div className="flex items-start gap-3">
            <svg className="w-5 h-5 text-yellow-600 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
            <div>
              <h4 className="font-medium text-yellow-800 dark:text-yellow-200">Training Requirements</h4>
              <p className="text-sm text-yellow-700 dark:text-yellow-300 mt-1">
                Training requires PyTorch and a GPU for reasonable speed. Make sure you have the training components installed.
              </p>
            </div>
          </div>
        </div>
      </div>

      <div className="card p-6">
        <h3 className="text-lg font-medium text-gray-900 dark:text-white mb-4">Training Jobs</h3>
        {isLoading ? (
          <div className="flex justify-center py-8">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600" />
          </div>
        ) : jobs.length === 0 ? (
          <div className="text-center py-8">
            <svg className="w-12 h-12 mx-auto text-gray-400 mb-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
            </svg>
            <p className="text-gray-600 dark:text-gray-400">No training jobs yet</p>
          </div>
        ) : (
          <div className="space-y-3">
            {jobs.map((job) => (
              <div key={job.id} className="p-4 bg-gray-50 dark:bg-gray-700/50 rounded-lg">
                <div className="flex items-center justify-between mb-2">
                  <span className="font-medium text-gray-900 dark:text-white">
                    Job {job.id.slice(0, 8)}
                  </span>
                  <span className={`px-2 py-1 text-xs font-medium rounded-full ${
                    job.status === "completed"
                      ? "bg-green-100 text-green-700 dark:bg-green-900/20 dark:text-green-400"
                      : job.status === "running"
                      ? "bg-blue-100 text-blue-700 dark:bg-blue-900/20 dark:text-blue-400"
                      : job.status === "failed"
                      ? "bg-red-100 text-red-700 dark:bg-red-900/20 dark:text-red-400"
                      : "bg-gray-100 text-gray-700 dark:bg-gray-600 dark:text-gray-300"
                  }`}>
                    {job.status}
                  </span>
                </div>
                {job.status === "running" && (
                  <div className="w-full bg-gray-200 dark:bg-gray-600 rounded-full h-2">
                    <div
                      className="bg-primary-600 h-2 rounded-full transition-all"
                      style={{ width: `${job.progress}%` }}
                    />
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
