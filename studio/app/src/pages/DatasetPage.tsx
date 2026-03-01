import { useState, useRef, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { fetchApi, fetchApiRaw, Recording, useStore } from "../store";

function AudioVisualizer({ isActive, source }: { isActive: boolean; source: "microphone" | "system" }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const animationRef = useRef<number | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  useEffect(() => {
    if (!isActive) {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
        animationRef.current = null;
      }
      if (streamRef.current) {
        streamRef.current.getTracks().forEach(track => track.stop());
        streamRef.current = null;
      }
      if (audioContextRef.current) {
        audioContextRef.current.close();
        audioContextRef.current = null;
      }
      if (canvasRef.current) {
        const ctx = canvasRef.current.getContext("2d");
        if (ctx) {
          ctx.fillStyle = "#0a0a0a";
          ctx.fillRect(0, 0, canvasRef.current.width, canvasRef.current.height);
        }
      }
      return;
    }

    const setupAudio = async () => {
      try {
        const constraints: MediaStreamConstraints = source === "system" 
          ? { audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false } }
          : { audio: true };
        
        const stream = await navigator.mediaDevices.getUserMedia(constraints);
        streamRef.current = stream;

        const audioContext = new AudioContext();
        audioContextRef.current = audioContext;

        const analyser = audioContext.createAnalyser();
        analyser.fftSize = 256;
        analyserRef.current = analyser;

        const source_node = audioContext.createMediaStreamSource(stream);
        source_node.connect(analyser);

        draw();
      } catch (err) {
        console.error("Failed to access microphone:", err);
      }
    };

    const draw = () => {
      if (!canvasRef.current || !analyserRef.current) return;

      const canvas = canvasRef.current;
      const ctx = canvas.getContext("2d");
      if (!ctx) return;

      const analyser = analyserRef.current;
      const bufferLength = analyser.frequencyBinCount;
      const dataArray = new Uint8Array(bufferLength);

      const render = () => {
        if (!isActive) return;
        animationRef.current = requestAnimationFrame(render);

        analyser.getByteFrequencyData(dataArray);

        ctx.fillStyle = "#0a0a0a";
        ctx.fillRect(0, 0, canvas.width, canvas.height);

        const barWidth = (canvas.width / bufferLength) * 2.5;
        let x = 0;

        for (let i = 0; i < bufferLength; i++) {
          const barHeight = (dataArray[i] / 255) * canvas.height * 0.9;

          const gradient = ctx.createLinearGradient(0, canvas.height - barHeight, 0, canvas.height);
          gradient.addColorStop(0, source === "system" ? "#a855f7" : "#00d4ff");
          gradient.addColorStop(1, source === "system" ? "#ec4899" : "#0ea5e9");

          ctx.fillStyle = gradient;
          ctx.fillRect(x, canvas.height - barHeight, barWidth - 1, barHeight);

          x += barWidth + 1;
        }
      };

      render();
    };

    setupAudio();

    return () => {
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
      if (streamRef.current) {
        streamRef.current.getTracks().forEach(track => track.stop());
      }
      if (audioContextRef.current) {
        audioContextRef.current.close();
      }
    };
  }, [isActive, source]);

  return (
    <canvas
      ref={canvasRef}
      width={600}
      height={80}
      className="w-full h-20 rounded-lg border border-[#1a1a1a] bg-[#0a0a0a]"
    />
  );
}

export default function DatasetPage() {
  const queryClient = useQueryClient();
  const {
    isRecording,
    recordingSessionId,
    recordingSource,
    setIsRecording,
    setRecordingSessionId,
    setRecordingSource,
  } = useStore();

  const [recordingDuration, setRecordingDuration] = useState(0);
  const [showVisualizer, setShowVisualizer] = useState(false);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const { data: recordings = [], isLoading } = useQuery<Recording[]>({
    queryKey: ["recordings"],
    queryFn: () => fetchApi("/audio/recordings"),
  });

  const deleteRecording = useMutation({
    mutationFn: (id: string) => fetchApi(`/audio/recordings/${id}`, { method: "DELETE" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["recordings"] }),
  });

  const startRecording = async () => {
    try {
      setShowVisualizer(true);
      
      const res = await fetchApi<{ session_id: string; status: string }>("/audio/record/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ source: recordingSource }),
      });

      setRecordingSessionId(res.session_id);
      setIsRecording(true);
      setRecordingDuration(0);

      timerRef.current = setInterval(() => {
        setRecordingDuration((d) => d + 1);
      }, 1000);
    } catch (e) {
      console.error("Failed to start recording:", e);
      setShowVisualizer(false);
    }
  };

  const stopRecording = async () => {
    if (!recordingSessionId) return;

    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }

    setShowVisualizer(false);

    try {
      await fetchApi(`/audio/record/stop/${recordingSessionId}`, { method: "POST" });
      queryClient.invalidateQueries({ queryKey: ["recordings"] });
    } catch (e) {
      console.error("Failed to stop recording:", e);
    }

    setIsRecording(false);
    setRecordingSessionId(null);
    setRecordingDuration(0);
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    try {
      await fetch("http://localhost:8000/api/audio/upload", {
        method: "POST",
        body: formData,
      });
      queryClient.invalidateQueries({ queryKey: ["recordings"] });
    } catch (err) {
      console.error("Upload failed:", err);
    }

    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  useEffect(() => {
    return () => {
      if (timerRef.current) {
        clearInterval(timerRef.current);
      }
    };
  }, []);

  const formatDuration = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, "0")}`;
  };

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Recording Studio</h1>
          <p className="text-zinc-500 text-sm mt-1">
            Record audio from microphone or capture system audio
          </p>
        </div>
        <div className="flex gap-3">
          <button
            onClick={() => fileInputRef.current?.click()}
            className="px-4 py-2.5 rounded border border-[#1a1a1a] bg-[#0f0f0f] text-zinc-300 hover:border-brand-blue hover:text-white transition-all text-sm font-medium flex items-center gap-2"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
            </svg>
            Upload Audio
          </button>
          <input
            ref={fileInputRef}
            type="file"
            accept="audio/*"
            onChange={handleUpload}
            className="hidden"
          />
        </div>
      </div>

      {/* Recording Panel */}
      <div className="bg-[#0a0a0a] border border-[#1a1a1a] rounded-lg p-6">
        <div className="flex items-center justify-between mb-6">
          <h3 className="text-sm font-semibold text-zinc-300 uppercase tracking-wider">Record Audio</h3>
          
          {/* Source Toggle */}
          <div className="flex items-center bg-[#050505] rounded p-1 border border-[#1a1a1a]">
            <button
              onClick={() => setRecordingSource("microphone")}
              className={`px-3 py-1.5 rounded text-xs font-medium transition-all flex items-center gap-2 ${
                recordingSource === "microphone"
                  ? "bg-gradient-to-r from-brand-blue to-brand-cyan text-black shadow-glow-blue"
                  : "text-zinc-500 hover:text-white"
              }`}
            >
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
              </svg>
              Microphone
            </button>
            <button
              onClick={() => setRecordingSource("system")}
              className={`px-3 py-1.5 rounded text-xs font-medium transition-all flex items-center gap-2 ${
                recordingSource === "system"
                  ? "bg-gradient-to-r from-brand-purple to-brand-magenta text-white shadow-glow-purple"
                  : "text-zinc-500 hover:text-white"
              }`}
            >
              <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
              </svg>
              System Audio
            </button>
          </div>
        </div>

        {/* Audio Visualizer */}
        <div className="mb-6">
          <AudioVisualizer isActive={showVisualizer} source={recordingSource} />
        </div>

        {/* Recording Button */}
        <div className="flex flex-col items-center py-6">
          <button
            onClick={isRecording ? stopRecording : startRecording}
            className={`w-28 h-28 rounded-full flex items-center justify-center transition-all ${
              isRecording
                ? "bg-red-500 hover:bg-red-400 shadow-[0_0_40px_rgba(239,68,68,0.5)] animate-pulse"
                : "bg-gradient-to-br from-brand-blue to-brand-cyan hover:shadow-glow-cyan"
            }`}
          >
            {isRecording ? (
              <svg className="w-12 h-12 text-white" fill="currentColor" viewBox="0 0 24 24">
                <rect x="6" y="6" width="12" height="12" rx="2" />
              </svg>
            ) : (
              <svg className="w-12 h-12 text-black" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
              </svg>
            )}
          </button>

          {isRecording ? (
            <div className="mt-6 text-center">
              <p className="text-3xl font-mono font-bold text-red-400 tabular-nums">
                {formatDuration(recordingDuration)}
              </p>
              <p className="text-sm text-zinc-500 mt-2">
                Recording {recordingSource === "system" ? "system audio" : "from microphone"}...
              </p>
            </div>
          ) : (
            <p className="text-zinc-500 mt-6 text-sm">
              Click to start recording {recordingSource === "system" ? "system audio" : "from microphone"}
            </p>
          )}
        </div>

        {/* System Audio Tip */}
        {recordingSource === "system" && !isRecording && (
          <div className="mt-4 p-4 bg-brand-purple/10 border border-brand-purple/30 rounded flex items-start gap-3">
            <svg className="w-5 h-5 flex-shrink-0 mt-0.5 text-brand-purple" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <p className="text-sm text-zinc-400">
              System audio capture records what's playing through your speakers. Make sure audio is playing before you start recording.
            </p>
          </div>
        )}
      </div>

      {/* Recordings List */}
      <div className="bg-[#0a0a0a] border border-[#1a1a1a] rounded-lg p-6">
        <h3 className="text-sm font-semibold text-zinc-300 uppercase tracking-wider mb-5">Recordings</h3>

        {isLoading ? (
          <div className="flex justify-center py-10">
            <div className="w-8 h-8 border-2 border-brand-blue/30 border-t-brand-cyan rounded-full animate-spin" />
          </div>
        ) : recordings.length === 0 ? (
          <div className="text-center py-10">
            <div className="w-14 h-14 mx-auto mb-4 rounded-lg bg-[#0f0f0f] border border-[#1a1a1a] flex items-center justify-center">
              <svg className="w-7 h-7 text-zinc-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
              </svg>
            </div>
            <p className="text-zinc-400 text-sm font-medium">No recordings yet</p>
            <p className="text-zinc-600 text-xs mt-1">
              Record or upload audio to get started
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {recordings.map((recording) => (
              <RecordingCard
                key={recording.id}
                recording={recording}
                onDelete={() => deleteRecording.mutate(recording.id)}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function RecordingCard({
  recording,
  onDelete,
}: {
  recording: Recording;
  onDelete: () => void;
}) {
  const [isPlaying, setIsPlaying] = useState(false);
  const [showCreateProfile, setShowCreateProfile] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const playAudio = async () => {
    if (isPlaying && audioRef.current) {
      audioRef.current.pause();
      setIsPlaying(false);
      return;
    }

    try {
      const res = await fetchApiRaw(`/audio/recordings/${recording.id}`);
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
      console.error("Failed to play:", e);
    }
  };

  const formatDuration = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs.toString().padStart(2, "0")}`;
  };

  const formatDate = (timestamp: number) => {
    return new Date(timestamp * 1000).toLocaleString();
  };

  return (
    <>
      <div className="flex items-center gap-4 p-4 bg-[#0f0f0f] rounded border border-[#1a1a1a] group hover:border-brand-blue/30 transition-all">
        <button
          onClick={playAudio}
          className={`w-10 h-10 rounded flex items-center justify-center flex-shrink-0 transition-all ${
            isPlaying
              ? "bg-brand-cyan text-black shadow-glow-cyan"
              : "bg-gradient-to-br from-brand-blue to-brand-cyan text-black hover:shadow-glow-blue"
          }`}
        >
          {isPlaying ? (
            <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24">
              <rect x="6" y="4" width="4" height="16" />
              <rect x="14" y="4" width="4" height="16" />
            </svg>
          ) : (
            <svg className="w-4 h-4 ml-0.5" fill="currentColor" viewBox="0 0 24 24">
              <path d="M8 5v14l11-7z" />
            </svg>
          )}
        </button>

        <div className="flex-1 min-w-0">
          <p className="text-white font-medium truncate">{recording.filename}</p>
          <div className="flex items-center gap-3 text-xs text-zinc-500 mt-1">
            <span className="font-mono">{formatDuration(recording.duration)}</span>
            <span className="text-zinc-700">•</span>
            <span>{formatDate(recording.created_at)}</span>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowCreateProfile(true)}
            className="px-3 py-1.5 text-xs font-medium text-brand-cyan hover:text-white hover:bg-brand-blue/10 rounded border border-transparent hover:border-brand-blue/30 transition-all"
          >
            Create Profile
          </button>
          <button
            onClick={onDelete}
            className="p-2 text-zinc-600 hover:text-red-400 transition-colors opacity-0 group-hover:opacity-100"
            title="Delete"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
            </svg>
          </button>
        </div>
      </div>

      {showCreateProfile && (
        <CreateProfileFromRecordingModal
          recordingId={recording.id}
          onClose={() => setShowCreateProfile(false)}
        />
      )}
    </>
  );
}

function CreateProfileFromRecordingModal({
  recordingId,
  onClose,
}: {
  recordingId: string;
  onClose: () => void;
}) {
  const queryClient = useQueryClient();
  const [name, setName] = useState("");
  const [language, setLanguage] = useState("en");
  const [description, setDescription] = useState("");
  const [transcript, setTranscript] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name) return;

    setIsSubmitting(true);
    setError("");

    try {
      const formData = new FormData();
      formData.append("name", name);
      formData.append("language", language);
      formData.append("description", description);
      formData.append("transcript", transcript);

      const res = await fetch(`http://localhost:8000/api/profiles/from-recording/${recordingId}`, {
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
            </select>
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
              disabled={!name || isSubmitting}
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
