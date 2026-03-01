import { useState, useRef } from "react";
import { useQuery } from "@tanstack/react-query";
import { fetchApi, fetchApiRaw, VoiceProfile, GenerationHistory, useStore } from "../store";

export default function GeneratePage() {
  const { selectedProfile, setSelectedProfile, isGenerating, setIsGenerating } = useStore();
  const [text, setText] = useState("");
  const [language, setLanguage] = useState("English");
  const [speed, setSpeed] = useState(1.0);
  const [error, setError] = useState("");
  const [generatedAudioUrl, setGeneratedAudioUrl] = useState<string | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const { data: profiles = [] } = useQuery<VoiceProfile[]>({
    queryKey: ["profiles"],
    queryFn: () => fetchApi("/profiles"),
  });

  const { data: history = [], refetch: refetchHistory } = useQuery<GenerationHistory[]>({
    queryKey: ["history"],
    queryFn: () => fetchApi("/history?limit=10"),
  });

  const { data: status } = useQuery({
    queryKey: ["status"],
    queryFn: () => fetchApi<{ tts_ready: boolean }>("/status"),
  });

  const handleGenerate = async () => {
    if (!text.trim() || !selectedProfile) return;

    setIsGenerating(true);
    setError("");
    setGeneratedAudioUrl(null);

    try {
      const res = await fetchApiRaw("/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text,
          profile_id: selectedProfile,
          language,
          speed,
        }),
      });

      if (!res.ok) {
        throw new Error(await res.text());
      }

      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      setGeneratedAudioUrl(url);

      refetchHistory();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setIsGenerating(false);
    }
  };

  const playAudio = () => {
    if (audioRef.current) {
      audioRef.current.play();
    }
  };

  const downloadAudio = () => {
    if (generatedAudioUrl) {
      const a = document.createElement("a");
      a.href = generatedAudioUrl;
      a.download = "generated.wav";
      a.click();
    }
  };

  const selectedProfileData = profiles.find((p) => p.id === selectedProfile);

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Generate Speech</h1>
          <p className="text-zinc-500 text-sm mt-1">
            Convert text to speech using AI voice cloning
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className={`w-2 h-2 rounded-full ${status?.tts_ready ? "bg-brand-green" : "bg-zinc-600"}`}></span>
          <span className="text-xs text-zinc-500">{status?.tts_ready ? "TTS Ready" : "TTS Offline"}</span>
        </div>
      </div>

      {!status?.tts_ready && (
        <div className="p-4 bg-[#0a0a0a] border-l-4 border-brand-purple rounded">
          <p className="font-medium text-white">AI Model Required</p>
          <p className="text-sm text-zinc-400 mt-1">
            Download the Qwen3-TTS model from Settings to enable voice generation.
          </p>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Main Content */}
        <div className="lg:col-span-2 space-y-5">
          {/* Voice Selection */}
          <div className="bg-[#0a0a0a] border border-[#1a1a1a] rounded-lg p-5">
            <div className="flex items-center justify-between mb-4">
              <label className="text-sm font-medium text-zinc-300">Voice Profile</label>
              <a href="/voices" className="text-xs text-brand-cyan hover:text-brand-blue transition-colors">
                + Create New
              </a>
            </div>
            {profiles.length === 0 ? (
              <div className="p-6 bg-[#050505] rounded border border-dashed border-[#1a1a1a] text-center">
                <div className="w-12 h-12 mx-auto mb-3 rounded-full bg-[#0f0f0f] flex items-center justify-center">
                  <svg className="w-6 h-6 text-zinc-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
                  </svg>
                </div>
                <p className="text-zinc-500 text-sm">No voice profiles available</p>
                <a href="/voices" className="inline-block mt-2 text-brand-cyan text-sm hover:underline">
                  Create a voice profile →
                </a>
              </div>
            ) : (
              <div className="grid gap-2 sm:grid-cols-2">
                {profiles.map((profile) => (
                  <button
                    key={profile.id}
                    onClick={() => setSelectedProfile(profile.id)}
                    className={`p-3 rounded border text-left transition-all duration-150 ${
                      selectedProfile === profile.id
                        ? "border-brand-blue bg-brand-blue/10 shadow-glow-blue"
                        : "border-[#1a1a1a] bg-[#0f0f0f] hover:border-[#262626]"
                    }`}
                  >
                    <div className="flex items-center gap-3">
                      <div className={`w-9 h-9 rounded flex items-center justify-center transition-colors ${
                        selectedProfile === profile.id
                          ? "bg-gradient-to-br from-brand-blue to-brand-cyan"
                          : "bg-[#1a1a1a]"
                      }`}>
                        <svg className={`w-4 h-4 ${selectedProfile === profile.id ? "text-black" : "text-zinc-400"}`} fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                          <path strokeLinecap="round" strokeLinejoin="round" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
                        </svg>
                      </div>
                      <div className="min-w-0">
                        <p className="font-medium text-white truncate text-sm">{profile.name}</p>
                        <p className="text-xs text-zinc-500 uppercase tracking-wider">{profile.language}</p>
                      </div>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Text Input */}
          <div className="bg-[#0a0a0a] border border-[#1a1a1a] rounded-lg p-5">
            <label className="block text-sm font-medium text-zinc-300 mb-3">
              Text to Speak
            </label>
            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              className="w-full h-36 px-4 py-3 bg-[#050505] border border-[#1a1a1a] rounded text-white placeholder-zinc-600 focus:outline-none focus:border-brand-blue focus:ring-1 focus:ring-brand-blue/50 resize-none font-mono text-sm"
              placeholder="Enter the text you want to convert to speech..."
            />
            <div className="flex items-center justify-between mt-3 text-xs text-zinc-600">
              <span>{text.length} characters</span>
              <span>~{Math.ceil(text.split(/\s+/).filter(Boolean).length / 150)} min read</span>
            </div>
          </div>

          {/* Settings */}
          <div className="bg-[#0a0a0a] border border-[#1a1a1a] rounded-lg p-5">
            <div className="grid gap-5 sm:grid-cols-2">
              <div>
                <label className="block text-sm font-medium text-zinc-300 mb-2">Language</label>
                <select
                  value={language}
                  onChange={(e) => setLanguage(e.target.value)}
                  className="w-full px-3 py-2.5 bg-[#050505] border border-[#1a1a1a] rounded text-white focus:outline-none focus:border-brand-blue"
                >
                  <option value="English">English</option>
                  <option value="Chinese">Chinese</option>
                  <option value="Japanese">Japanese</option>
                  <option value="Korean">Korean</option>
                  <option value="German">German</option>
                  <option value="French">French</option>
                  <option value="Spanish">Spanish</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-zinc-300 mb-2">
                  Speed <span className="text-brand-cyan font-mono">{speed.toFixed(1)}x</span>
                </label>
                <input
                  type="range"
                  min="0.5"
                  max="2"
                  step="0.1"
                  value={speed}
                  onChange={(e) => setSpeed(parseFloat(e.target.value))}
                  className="w-full mt-2"
                />
                <div className="flex justify-between text-xs text-zinc-600 mt-1">
                  <span>0.5x</span>
                  <span>1.0x</span>
                  <span>2.0x</span>
                </div>
              </div>
            </div>
          </div>

          {error && (
            <div className="p-4 bg-red-950/30 border border-red-900/50 rounded">
              <p className="text-red-400 text-sm">{error}</p>
            </div>
          )}

          {/* Generate Button */}
          <button
            onClick={handleGenerate}
            disabled={!text.trim() || !selectedProfile || isGenerating}
            className="w-full py-4 rounded font-semibold text-black bg-gradient-to-r from-brand-blue to-brand-cyan transition-all duration-200 hover:shadow-glow-cyan disabled:opacity-40 disabled:cursor-not-allowed flex items-center justify-center gap-3"
          >
            {isGenerating ? (
              <>
                <div className="w-5 h-5 border-2 border-black/30 border-t-black rounded-full animate-spin" />
                <span>Generating...</span>
              </>
            ) : (
              <>
                <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z" />
                  <path strokeLinecap="round" strokeLinejoin="round" d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <span>Generate Speech</span>
              </>
            )}
          </button>

          {/* Generated Audio */}
          {generatedAudioUrl && (
            <div className="bg-[#0a0a0a] border border-brand-cyan/30 rounded-lg p-5 shadow-glow-cyan">
              <h3 className="text-sm font-medium text-brand-cyan mb-4">Generated Audio</h3>
              <audio
                ref={audioRef}
                src={generatedAudioUrl}
                controls
                className="w-full"
              />
              <div className="flex gap-3 mt-4">
                <button onClick={playAudio} className="flex-1 py-2.5 rounded border border-[#1a1a1a] bg-[#0f0f0f] text-zinc-300 hover:border-brand-blue hover:text-white transition-colors text-sm font-medium">
                  Play
                </button>
                <button onClick={downloadAudio} className="flex-1 py-2.5 rounded bg-gradient-to-r from-brand-blue to-brand-cyan text-black text-sm font-semibold hover:shadow-glow-blue transition-all">
                  Download
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Sidebar */}
        <div className="space-y-5">
          {/* Selected Voice */}
          <div className="bg-[#0a0a0a] border border-[#1a1a1a] rounded-lg p-5">
            <h3 className="text-xs font-medium text-zinc-500 uppercase tracking-wider mb-4">Selected Voice</h3>
            {selectedProfileData ? (
              <div className="space-y-4">
                <div className="flex items-center gap-3">
                  <div className="w-12 h-12 rounded bg-gradient-to-br from-brand-blue to-brand-cyan flex items-center justify-center shadow-glow-blue">
                    <svg className="w-6 h-6 text-black" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
                    </svg>
                  </div>
                  <div>
                    <p className="font-semibold text-white">{selectedProfileData.name}</p>
                    <p className="text-xs text-zinc-500 uppercase tracking-wider">{selectedProfileData.language}</p>
                  </div>
                </div>
                {selectedProfileData.description && (
                  <p className="text-sm text-zinc-400 leading-relaxed">{selectedProfileData.description}</p>
                )}
              </div>
            ) : (
              <div className="py-4 text-center">
                <p className="text-zinc-500 text-sm">No voice selected</p>
              </div>
            )}
          </div>

          {/* Recent History */}
          <div className="bg-[#0a0a0a] border border-[#1a1a1a] rounded-lg p-5">
            <h3 className="text-xs font-medium text-zinc-500 uppercase tracking-wider mb-4">Recent Generations</h3>
            {history.length === 0 ? (
              <p className="text-zinc-600 text-sm text-center py-4">No generations yet</p>
            ) : (
              <div className="space-y-2">
                {history.slice(0, 5).map((item) => (
                  <HistoryItem key={item.id} item={item} />
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function HistoryItem({ item }: { item: GenerationHistory }) {
  const [isPlaying, setIsPlaying] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const playAudio = async () => {
    if (isPlaying && audioRef.current) {
      audioRef.current.pause();
      setIsPlaying(false);
      return;
    }

    try {
      const res = await fetchApiRaw(`/history/${item.id}/audio`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);

      const audio = new Audio(url);
      audioRef.current = audio;
      audio.onended = () => setIsPlaying(false);
      audio.play();
      setIsPlaying(true);
    } catch (e) {
      console.error("Failed to play:", e);
    }
  };

  const formatDate = (timestamp: number) => {
    const date = new Date(timestamp * 1000);
    return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  };

  return (
    <div className="flex items-start gap-3 p-2 rounded hover:bg-[#0f0f0f] transition-colors group">
      <button
        onClick={playAudio}
        className={`w-8 h-8 rounded flex items-center justify-center flex-shrink-0 transition-all ${
          isPlaying
            ? "bg-brand-cyan text-black"
            : "bg-[#1a1a1a] text-zinc-400 group-hover:bg-brand-blue/20 group-hover:text-brand-cyan"
        }`}
      >
        {isPlaying ? (
          <svg className="w-3 h-3" fill="currentColor" viewBox="0 0 24 24">
            <rect x="6" y="4" width="4" height="16" />
            <rect x="14" y="4" width="4" height="16" />
          </svg>
        ) : (
          <svg className="w-3 h-3 ml-0.5" fill="currentColor" viewBox="0 0 24 24">
            <path d="M8 5v14l11-7z" />
          </svg>
        )}
      </button>
      <div className="min-w-0 flex-1">
        <p className="text-sm text-zinc-300 line-clamp-2 leading-relaxed">{item.text}</p>
        <div className="flex items-center gap-2 mt-1 text-xs text-zinc-600">
          <span>{item.profile_name}</span>
          <span className="text-zinc-700">•</span>
          <span>{formatDate(item.created_at)}</span>
        </div>
      </div>
    </div>
  );
}
