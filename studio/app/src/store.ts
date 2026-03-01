import { create } from "zustand";

export interface VoiceProfile {
  id: string;
  name: string;
  language: string;
  description: string;
  audio_file: string;
  transcript: string | null;
  created_at: number;
  samples_count: number;
}

export interface Model {
  id: string;
  name: string;
  type: "tts" | "whisper";
  size_mb: number;
  description: string;
  installed: boolean;
}

export interface Recording {
  id: string;
  filename: string;
  duration: number;
  sample_rate: number;
  created_at: number;
  transcript?: string;
}

export interface GenerationHistory {
  id: string;
  profile_id: string;
  profile_name: string;
  text: string;
  audio_file: string;
  duration: number;
  created_at: number;
}

interface AppState {
  selectedProfile: string | null;
  isGenerating: boolean;
  isRecording: boolean;
  recordingSessionId: string | null;
  recordingSource: "microphone" | "system";
  downloadingModels: Record<string, number>;
  
  setSelectedProfile: (profile: string | null) => void;
  setIsGenerating: (generating: boolean) => void;
  setIsRecording: (recording: boolean) => void;
  setRecordingSessionId: (sessionId: string | null) => void;
  setRecordingSource: (source: "microphone" | "system") => void;
  setModelDownloadProgress: (modelId: string, progress: number) => void;
  clearModelDownloadProgress: (modelId: string) => void;
}

export const useStore = create<AppState>((set) => ({
  selectedProfile: null,
  isGenerating: false,
  isRecording: false,
  recordingSessionId: null,
  recordingSource: "microphone",
  downloadingModels: {},

  setSelectedProfile: (profile) => set({ selectedProfile: profile }),
  setIsGenerating: (generating) => set({ isGenerating: generating }),
  setIsRecording: (recording) => set({ isRecording: recording }),
  setRecordingSessionId: (sessionId) => set({ recordingSessionId: sessionId }),
  setRecordingSource: (source) => set({ recordingSource: source }),
  setModelDownloadProgress: (modelId, progress) =>
    set((state) => ({
      downloadingModels: { ...state.downloadingModels, [modelId]: progress },
    })),
  clearModelDownloadProgress: (modelId) =>
    set((state) => {
      const { [modelId]: _, ...rest } = state.downloadingModels;
      return { downloadingModels: rest };
    }),
}));

export const API_BASE = "http://localhost:8000/api";

export async function fetchApi<T>(
  endpoint: string,
  options?: RequestInit
): Promise<T> {
  const res = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });

  if (!res.ok) {
    const error = await res.text();
    throw new Error(error || `Request failed: ${res.status}`);
  }

  return res.json();
}

export async function fetchApiRaw(
  endpoint: string,
  options?: RequestInit
): Promise<Response> {
  return fetch(`${API_BASE}${endpoint}`, options);
}
