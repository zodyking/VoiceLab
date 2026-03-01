import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { fetchApi, Model } from "../store";

export default function SettingsPage() {
  const queryClient = useQueryClient();
  const [downloadingIds, setDownloadingIds] = useState<Set<string>>(new Set());

  const { data: models = [], isLoading } = useQuery<Model[]>({
    queryKey: ["models"],
    queryFn: () => fetchApi("/models"),
    refetchInterval: downloadingIds.size > 0 ? 2000 : false,
  });

  const { data: status } = useQuery({
    queryKey: ["status"],
    queryFn: () => fetchApi<{
      tts_ready: boolean;
      whisper_ready: boolean;
      active_tts_model: string | null;
      active_whisper_model: string | null;
    }>("/status"),
    refetchInterval: 5000,
  });

  const { data: config } = useQuery({
    queryKey: ["config"],
    queryFn: () => fetchApi<{ data_dir: string; version: string }>("/config"),
  });

  const deleteModel = useMutation({
    mutationFn: (modelId: string) => fetchApi(`/models/${modelId}`, { method: "DELETE" }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["models"] });
      queryClient.invalidateQueries({ queryKey: ["status"] });
    },
  });

  const downloadModel = async (modelId: string) => {
    setDownloadingIds((prev) => new Set([...prev, modelId]));

    try {
      await fetchApi(`/models/${modelId}/download`, { method: "POST" });

      const pollProgress = setInterval(async () => {
        try {
          const progress = await fetchApi<{ status: string; progress: number }>(
            `/models/${modelId}/progress`
          );

          if (progress.status === "installed" || progress.progress >= 100) {
            clearInterval(pollProgress);
            setDownloadingIds((prev) => {
              const next = new Set(prev);
              next.delete(modelId);
              return next;
            });
            queryClient.invalidateQueries({ queryKey: ["models"] });
            queryClient.invalidateQueries({ queryKey: ["status"] });
          }
        } catch {
          clearInterval(pollProgress);
          setDownloadingIds((prev) => {
            const next = new Set(prev);
            next.delete(modelId);
            return next;
          });
        }
      }, 2000);
    } catch (e) {
      console.error("Download failed:", e);
      setDownloadingIds((prev) => {
        const next = new Set(prev);
        next.delete(modelId);
        return next;
      });
    }
  };

  const ttsModels = models.filter((m) => m.type === "tts");
  const whisperModels = models.filter((m) => m.type === "whisper");

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-white">Settings</h1>
        <p className="text-zinc-500 text-sm mt-1">
          Manage AI models and application configuration
        </p>
      </div>

      {/* System Status */}
      <div className="bg-[#0a0a0a] border border-[#1a1a1a] rounded-lg p-6">
        <h2 className="text-xs font-semibold text-zinc-500 uppercase tracking-wider mb-4">System Status</h2>
        <div className="grid gap-4 sm:grid-cols-2">
          <StatusCard
            label="TTS Model"
            ready={status?.tts_ready || false}
            activeModel={status?.active_tts_model}
            readyText="Online"
            notReadyText="Not Installed"
          />
          <StatusCard
            label="Whisper Model"
            ready={status?.whisper_ready || false}
            activeModel={status?.active_whisper_model}
            readyText="Online"
            notReadyText="Not Installed"
          />
        </div>
      </div>

      {/* Voice Cloning Models */}
      <div className="bg-[#0a0a0a] border border-[#1a1a1a] rounded-lg p-6">
        <div className="mb-5">
          <h2 className="text-sm font-semibold text-white mb-1">Voice Cloning Models</h2>
          <p className="text-xs text-zinc-500">
            AI models for zero-shot voice cloning from reference audio
          </p>
        </div>

        {isLoading ? (
          <div className="flex justify-center py-8">
            <div className="w-8 h-8 border-2 border-brand-blue/30 border-t-brand-cyan rounded-full animate-spin" />
          </div>
        ) : (
          <div className="space-y-3">
            {ttsModels.map((model) => (
              <ModelRow
                key={model.id}
                model={model}
                isDownloading={downloadingIds.has(model.id)}
                onDownload={() => downloadModel(model.id)}
                onDelete={() => deleteModel.mutate(model.id)}
              />
            ))}
          </div>
        )}
      </div>

      {/* Transcription Models */}
      <div className="bg-[#0a0a0a] border border-[#1a1a1a] rounded-lg p-6">
        <div className="mb-5">
          <h2 className="text-sm font-semibold text-white mb-1">Transcription Models</h2>
          <p className="text-xs text-zinc-500">
            Whisper models for automatic audio transcription
          </p>
        </div>

        {isLoading ? (
          <div className="flex justify-center py-8">
            <div className="w-8 h-8 border-2 border-brand-blue/30 border-t-brand-cyan rounded-full animate-spin" />
          </div>
        ) : (
          <div className="space-y-3">
            {whisperModels.map((model) => (
              <ModelRow
                key={model.id}
                model={model}
                isDownloading={downloadingIds.has(model.id)}
                onDownload={() => downloadModel(model.id)}
                onDelete={() => deleteModel.mutate(model.id)}
              />
            ))}
          </div>
        )}
      </div>

      {/* Application Info */}
      <div className="bg-[#0a0a0a] border border-[#1a1a1a] rounded-lg p-6">
        <h2 className="text-xs font-semibold text-zinc-500 uppercase tracking-wider mb-4">Application</h2>
        <div className="space-y-0">
          <InfoRow label="Version" value={config?.version || "0.1.0"} />
          <InfoRow label="Data Directory" value={config?.data_dir || "..."} mono />
          <InfoRow
            label="Backend"
            value={
              <span className="flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-brand-green animate-pulse" />
                Connected
              </span>
            }
          />
        </div>
      </div>

      {/* About */}
      <div className="bg-[#0a0a0a] border border-[#1a1a1a] rounded-lg p-6">
        <h2 className="text-sm font-semibold text-white mb-3">About VoiceLab</h2>
        <p className="text-sm text-zinc-400 leading-relaxed">
          VoiceLab is a local-first voice cloning studio. Clone voices from audio samples
          and generate speech entirely on your machine. No cloud services required.
        </p>
        <div className="mt-4 pt-4 border-t border-[#1a1a1a]">
          <p className="text-xs text-zinc-600">
            Inspired by{" "}
            <a
              href="https://github.com/jamiepine/voicebox"
              target="_blank"
              rel="noopener noreferrer"
              className="text-brand-cyan hover:text-brand-blue transition-colors"
            >
              Voicebox
            </a>
            {" "}- The open-source voice synthesis studio.
          </p>
        </div>
      </div>
    </div>
  );
}

function StatusCard({
  label,
  ready,
  activeModel,
  readyText,
  notReadyText,
}: {
  label: string;
  ready: boolean;
  activeModel?: string | null;
  readyText: string;
  notReadyText: string;
}) {
  return (
    <div className="p-4 bg-[#0f0f0f] rounded border border-[#1a1a1a]">
      <div className="flex items-center justify-between">
        <span className="text-sm text-zinc-400">{label}</span>
        {ready ? (
          <span className="flex items-center gap-2 text-brand-green text-sm font-medium">
            <span className="w-2 h-2 rounded-full bg-brand-green animate-pulse" />
            {readyText}
          </span>
        ) : (
          <span className="flex items-center gap-2 text-zinc-500 text-sm">
            <span className="w-2 h-2 rounded-full bg-zinc-600" />
            {notReadyText}
          </span>
        )}
      </div>
      {activeModel && (
        <p className="text-xs text-zinc-600 mt-1.5 font-mono">{activeModel}</p>
      )}
    </div>
  );
}

function InfoRow({
  label,
  value,
  mono,
}: {
  label: string;
  value: React.ReactNode;
  mono?: boolean;
}) {
  return (
    <div className="flex items-center justify-between py-3 border-b border-[#1a1a1a] last:border-0">
      <span className="text-sm text-zinc-500">{label}</span>
      <span className={`text-sm text-white ${mono ? "font-mono text-xs" : ""}`}>{value}</span>
    </div>
  );
}

function ModelRow({
  model,
  isDownloading,
  onDownload,
  onDelete,
}: {
  model: Model;
  isDownloading: boolean;
  onDownload: () => void;
  onDelete: () => void;
}) {
  return (
    <div className="flex items-center justify-between p-4 bg-[#0f0f0f] rounded border border-[#1a1a1a] group hover:border-brand-blue/30 transition-all">
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-3">
          <h4 className="font-semibold text-white text-sm">{model.name}</h4>
          {model.installed && (
            <span className="px-2 py-0.5 text-[10px] font-semibold bg-brand-green/10 text-brand-green rounded border border-brand-green/30">
              Installed
            </span>
          )}
        </div>
        <p className="text-xs text-zinc-500 mt-1">{model.description}</p>
        <p className="text-[11px] text-zinc-600 mt-1.5 font-mono">
          {(model.size_mb / 1000).toFixed(1)} GB
        </p>
      </div>

      <div className="flex items-center gap-2 ml-4">
        {model.installed ? (
          <button
            onClick={onDelete}
            className="px-3 py-1.5 text-xs font-medium text-zinc-500 hover:text-red-400 hover:bg-red-950/30 rounded border border-transparent hover:border-red-900/50 transition-all"
          >
            Delete
          </button>
        ) : isDownloading ? (
          <div className="flex items-center gap-2 text-brand-cyan">
            <div className="w-4 h-4 border-2 border-brand-cyan/30 border-t-brand-cyan rounded-full animate-spin" />
            <span className="text-xs font-medium">Downloading...</span>
          </div>
        ) : (
          <button
            onClick={onDownload}
            className="px-4 py-1.5 text-xs font-semibold rounded bg-gradient-to-r from-brand-blue to-brand-cyan text-black hover:shadow-glow-blue transition-all"
          >
            Download
          </button>
        )}
      </div>
    </div>
  );
}
