import { useState, useRef } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { fetchApi, fetchApiRaw, VoiceProfile, Model } from "../store";

export default function VoicesPage() {
  const queryClient = useQueryClient();
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showModelModal, setShowModelModal] = useState(false);

  const { data: profiles = [], isLoading, error } = useQuery<VoiceProfile[]>({
    queryKey: ["profiles"],
    queryFn: () => fetchApi("/profiles"),
  });

  const { data: models = [] } = useQuery<Model[]>({
    queryKey: ["models"],
    queryFn: () => fetchApi("/models"),
  });

  const { data: status } = useQuery({
    queryKey: ["status"],
    queryFn: () => fetchApi<{ tts_ready: boolean; whisper_ready: boolean }>("/status"),
  });

  const deleteProfile = useMutation({
    mutationFn: (id: string) => fetchApi(`/profiles/${id}`, { method: "DELETE" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["profiles"] }),
  });

  void models;

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Voice Profiles</h1>
          <p className="text-zinc-500 text-sm mt-1">
            Create and manage voice profiles for AI cloning
          </p>
        </div>
        <div className="flex gap-3">
          <button
            onClick={() => setShowModelModal(true)}
            className="px-4 py-2.5 rounded border border-[#1a1a1a] bg-[#0f0f0f] text-zinc-300 hover:border-brand-blue hover:text-white transition-all text-sm font-medium flex items-center gap-2"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
            </svg>
            Download Models
          </button>
          <button
            onClick={() => setShowCreateModal(true)}
            className="px-4 py-2.5 rounded bg-gradient-to-r from-brand-blue to-brand-cyan text-black text-sm font-semibold hover:shadow-glow-blue transition-all flex items-center gap-2"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
            </svg>
            Create Profile
          </button>
        </div>
      </div>

      {/* Status Alert */}
      {!status?.tts_ready && (
        <div className="p-4 bg-[#0a0a0a] border-l-4 border-brand-purple rounded flex items-start gap-3">
          <svg className="w-5 h-5 text-brand-purple flex-shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
          <div>
            <p className="font-semibold text-white">No TTS model installed</p>
            <p className="text-sm text-zinc-400 mt-1">
              Download an AI voice model to enable speech generation.
            </p>
            <button
              onClick={() => setShowModelModal(true)}
              className="mt-3 text-sm font-medium text-brand-cyan hover:text-brand-blue transition-colors"
            >
              Download Models →
            </button>
          </div>
        </div>
      )}

      {error && (
        <div className="p-4 bg-red-950/30 border border-red-900/50 text-red-400 rounded">
          {(error as Error).message}
        </div>
      )}

      {/* Loading */}
      {isLoading ? (
        <div className="flex items-center justify-center h-64">
          <div className="w-8 h-8 border-2 border-brand-blue/30 border-t-brand-cyan rounded-full animate-spin" />
        </div>
      ) : profiles.length === 0 ? (
        /* Empty State */
        <div className="bg-[#0a0a0a] border border-[#1a1a1a] rounded-lg p-12 text-center">
          <div className="w-16 h-16 mx-auto mb-5 rounded-lg bg-gradient-to-br from-brand-blue/20 to-brand-cyan/20 flex items-center justify-center border border-brand-blue/30">
            <svg className="w-8 h-8 text-brand-cyan" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
            </svg>
          </div>
          <h3 className="text-lg font-semibold text-white mb-2">No voice profiles yet</h3>
          <p className="text-zinc-500 text-sm mb-6 max-w-sm mx-auto">
            Create a voice profile by uploading or recording audio. The AI will clone the voice from just a few seconds.
          </p>
          <button
            onClick={() => setShowCreateModal(true)}
            className="px-6 py-3 rounded bg-gradient-to-r from-brand-blue to-brand-cyan text-black font-semibold hover:shadow-glow-cyan transition-all"
          >
            Create Your First Profile
          </button>
        </div>
      ) : (
        /* Profiles Grid */
        <div className="grid gap-4 md:grid-cols-2">
          {profiles.map((profile) => (
            <ProfileCard
              key={profile.id}
              profile={profile}
              onDelete={() => deleteProfile.mutate(profile.id)}
            />
          ))}
        </div>
      )}

      {showCreateModal && (
        <CreateProfileModal onClose={() => setShowCreateModal(false)} />
      )}

      {showModelModal && (
        <ModelDownloadModal onClose={() => setShowModelModal(false)} />
      )}
    </div>
  );
}

function ProfileCard({
  profile,
  onDelete,
}: {
  profile: VoiceProfile;
  onDelete: () => void;
}) {
  const [isPlaying, setIsPlaying] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const playAudio = async () => {
    if (isPlaying && audioRef.current) {
      audioRef.current.pause();
      setIsPlaying(false);
      return;
    }

    try {
      const res = await fetchApiRaw(`/profiles/${profile.id}/audio`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);

      if (audioRef.current) {
        audioRef.current.pause();
      }

      const audio = new Audio(url);
      audioRef.current = audio;

      audio.onended = () => setIsPlaying(false);
      audio.play();
      setIsPlaying(true);
    } catch (e) {
      console.error("Failed to play audio:", e);
    }
  };

  return (
    <div className="bg-[#0a0a0a] border border-[#1a1a1a] rounded-lg p-4 hover:border-brand-blue/40 transition-all group">
      <div className="flex items-start gap-4">
        <button
          onClick={playAudio}
          className={`w-12 h-12 rounded flex items-center justify-center flex-shrink-0 transition-all ${
            isPlaying
              ? "bg-brand-cyan text-black shadow-glow-cyan"
              : "bg-gradient-to-br from-brand-blue to-brand-cyan text-black hover:shadow-glow-blue"
          }`}
        >
          {isPlaying ? (
            <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 24 24">
              <rect x="6" y="4" width="4" height="16" />
              <rect x="14" y="4" width="4" height="16" />
            </svg>
          ) : (
            <svg className="w-5 h-5 ml-0.5" fill="currentColor" viewBox="0 0 24 24">
              <path d="M8 5v14l11-7z" />
            </svg>
          )}
        </button>

        <div className="flex-1 min-w-0">
          <h3 className="font-semibold text-white truncate">{profile.name}</h3>
          <div className="flex items-center gap-2 mt-1.5">
            <span className="px-2 py-0.5 rounded bg-[#1a1a1a] text-[10px] font-medium text-zinc-400 uppercase tracking-wider">
              {profile.language}
            </span>
            <span className="text-xs text-zinc-500">
              {profile.samples_count} sample{profile.samples_count !== 1 ? "s" : ""}
            </span>
          </div>
          {profile.description && (
            <p className="mt-2 text-sm text-zinc-500 line-clamp-2 leading-relaxed">
              {profile.description}
            </p>
          )}
        </div>

        <button
          onClick={onDelete}
          className="p-2 text-zinc-600 hover:text-red-400 transition-colors opacity-0 group-hover:opacity-100"
          title="Delete profile"
        >
          <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
          </svg>
        </button>
      </div>
    </div>
  );
}

function CreateProfileModal({ onClose }: { onClose: () => void }) {
  const queryClient = useQueryClient();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [name, setName] = useState("");
  const [language, setLanguage] = useState("en");
  const [description, setDescription] = useState("");
  const [transcript, setTranscript] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file || !name) return;

    setIsSubmitting(true);
    setError("");

    try {
      const formData = new FormData();
      formData.append("name", name);
      formData.append("language", language);
      formData.append("description", description);
      formData.append("transcript", transcript);
      formData.append("audio", file);

      const res = await fetch("http://localhost:8000/api/profiles", {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        throw new Error(await res.text());
      }

      queryClient.invalidateQueries({ queryKey: ["profiles"] });
      onClose();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/90 flex items-center justify-center z-50 p-4">
      <div className="bg-[#0a0a0a] rounded-lg border border-[#1a1a1a] w-full max-w-md shadow-2xl">
        <div className="flex items-center justify-between p-5 border-b border-[#1a1a1a]">
          <h2 className="text-lg font-bold text-white">Create Voice Profile</h2>
          <button onClick={onClose} className="text-zinc-500 hover:text-white transition-colors">
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-5 space-y-4">
          {error && (
            <div className="p-3 bg-red-950/30 border border-red-900/50 text-red-400 rounded text-sm">
              {error}
            </div>
          )}

          <div>
            <label className="block text-sm font-medium text-zinc-300 mb-2">
              Profile Name *
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full px-3 py-2.5 bg-[#050505] border border-[#1a1a1a] rounded text-white placeholder-zinc-600 focus:outline-none focus:border-brand-blue"
              placeholder="e.g., My Voice"
              required
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-zinc-300 mb-2">
              Language
            </label>
            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              className="w-full px-3 py-2.5 bg-[#050505] border border-[#1a1a1a] rounded text-white focus:outline-none focus:border-brand-blue"
            >
              <option value="en">English</option>
              <option value="zh">Chinese</option>
              <option value="ja">Japanese</option>
              <option value="ko">Korean</option>
              <option value="de">German</option>
              <option value="fr">French</option>
              <option value="es">Spanish</option>
              <option value="pt">Portuguese</option>
              <option value="ru">Russian</option>
              <option value="it">Italian</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-zinc-300 mb-2">
              Reference Audio *
            </label>
            <div
              onClick={() => fileInputRef.current?.click()}
              className="border-2 border-dashed border-[#1a1a1a] rounded-lg p-6 text-center cursor-pointer hover:border-brand-blue/50 transition-colors"
            >
              {file ? (
                <div className="flex items-center justify-center gap-2 text-brand-cyan">
                  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19V6l12-3v13M9 19c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zm12-3c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zM9 10l12-3" />
                  </svg>
                  <span className="font-medium">{file.name}</span>
                </div>
              ) : (
                <>
                  <svg className="w-10 h-10 mx-auto text-zinc-600 mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
                  </svg>
                  <p className="text-zinc-400 text-sm font-medium">
                    Click to upload audio
                  </p>
                  <p className="text-zinc-600 text-xs mt-1">
                    3-10 seconds recommended • WAV, MP3, FLAC, OGG
                  </p>
                </>
              )}
            </div>
            <input
              ref={fileInputRef}
              type="file"
              accept="audio/*"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="hidden"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-zinc-300 mb-2">
              Transcript <span className="text-zinc-600">(optional)</span>
            </label>
            <textarea
              value={transcript}
              onChange={(e) => setTranscript(e.target.value)}
              className="w-full px-3 py-2.5 bg-[#050505] border border-[#1a1a1a] rounded text-white placeholder-zinc-600 focus:outline-none focus:border-brand-blue h-20 resize-none"
              placeholder="What is being said in the audio..."
            />
            <p className="text-xs text-zinc-600 mt-1.5">
              Providing a transcript improves voice cloning quality
            </p>
          </div>

          <div>
            <label className="block text-sm font-medium text-zinc-300 mb-2">
              Description <span className="text-zinc-600">(optional)</span>
            </label>
            <input
              type="text"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full px-3 py-2.5 bg-[#050505] border border-[#1a1a1a] rounded text-white placeholder-zinc-600 focus:outline-none focus:border-brand-blue"
              placeholder="e.g., Casual speaking voice"
            />
          </div>

          <div className="flex gap-3 pt-3">
            <button
              type="button"
              onClick={onClose}
              className="flex-1 py-2.5 rounded border border-[#1a1a1a] bg-[#0f0f0f] text-zinc-400 hover:text-white hover:border-[#262626] transition-colors font-medium"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={!file || !name || isSubmitting}
              className="flex-1 py-2.5 rounded bg-gradient-to-r from-brand-blue to-brand-cyan text-black font-semibold hover:shadow-glow-blue transition-all disabled:opacity-40 disabled:cursor-not-allowed"
            >
              {isSubmitting ? "Creating..." : "Create Profile"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

function ModelDownloadModal({ onClose }: { onClose: () => void }) {
  const queryClient = useQueryClient();
  const [downloadingIds, setDownloadingIds] = useState<Set<string>>(new Set());

  const { data: models = [], isLoading } = useQuery<Model[]>({
    queryKey: ["models"],
    queryFn: () => fetchApi("/models"),
    refetchInterval: downloadingIds.size > 0 ? 2000 : false,
  });

  const downloadModel = async (modelId: string) => {
    setDownloadingIds((prev) => new Set([...prev, modelId]));

    try {
      await fetchApi(`/models/${modelId}/download`, { method: "POST" });

      const pollProgress = setInterval(async () => {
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
    <div className="fixed inset-0 bg-black/90 flex items-center justify-center z-50 p-4">
      <div className="bg-[#0a0a0a] rounded-lg border border-[#1a1a1a] w-full max-w-lg max-h-[80vh] overflow-hidden flex flex-col shadow-2xl">
        <div className="flex items-center justify-between p-5 border-b border-[#1a1a1a]">
          <h2 className="text-lg font-bold text-white">Download Models</h2>
          <button onClick={onClose} className="text-zinc-500 hover:text-white transition-colors">
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div className="p-5 overflow-y-auto space-y-6">
          {isLoading ? (
            <div className="flex justify-center py-8">
              <div className="w-8 h-8 border-2 border-brand-blue/30 border-t-brand-cyan rounded-full animate-spin" />
            </div>
          ) : (
            <>
              <div>
                <h3 className="text-xs font-semibold text-zinc-500 uppercase tracking-wider mb-3">
                  Voice Cloning Models
                </h3>
                <div className="space-y-3">
                  {ttsModels.map((model) => (
                    <ModelCard
                      key={model.id}
                      model={model}
                      isDownloading={downloadingIds.has(model.id)}
                      onDownload={() => downloadModel(model.id)}
                    />
                  ))}
                </div>
              </div>

              <div>
                <h3 className="text-xs font-semibold text-zinc-500 uppercase tracking-wider mb-3">
                  Transcription Models
                </h3>
                <div className="space-y-3">
                  {whisperModels.map((model) => (
                    <ModelCard
                      key={model.id}
                      model={model}
                      isDownloading={downloadingIds.has(model.id)}
                      onDownload={() => downloadModel(model.id)}
                    />
                  ))}
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

function ModelCard({
  model,
  isDownloading,
  onDownload,
}: {
  model: Model;
  isDownloading: boolean;
  onDownload: () => void;
}) {
  return (
    <div className="p-4 bg-[#0f0f0f] rounded border border-[#1a1a1a]">
      <div className="flex items-center justify-between">
        <div>
          <h4 className="font-semibold text-white text-sm">{model.name}</h4>
          <p className="text-xs text-zinc-500 mt-1">{model.description}</p>
          <p className="text-[11px] text-zinc-600 mt-1.5 font-mono">
            {(model.size_mb / 1000).toFixed(1)} GB
          </p>
        </div>

        {model.installed ? (
          <span className="px-3 py-1.5 text-xs font-semibold bg-brand-green/10 text-brand-green rounded border border-brand-green/30">
            Installed
          </span>
        ) : isDownloading ? (
          <div className="flex items-center gap-2 text-brand-cyan">
            <div className="w-4 h-4 border-2 border-brand-cyan/30 border-t-brand-cyan rounded-full animate-spin" />
            <span className="text-xs font-medium">Downloading...</span>
          </div>
        ) : (
          <button
            onClick={onDownload}
            className="px-4 py-1.5 text-sm font-semibold rounded bg-gradient-to-r from-brand-blue to-brand-cyan text-black hover:shadow-glow-blue transition-all"
          >
            Download
          </button>
        )}
      </div>
    </div>
  );
}
