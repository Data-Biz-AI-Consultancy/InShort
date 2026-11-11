/** JSON the UI expects from the InShort API. */

export type CaptureStatus = "full" | "partial" | "failed";

export type SourcePriority = "high" | "normal";

export type TextOrigin = "source" | "ai" | "user";

export type SourceRef = {
  id: number;
  name: string;
  priority: SourcePriority;
};

export type TextRecord = {
  id?: number;
  body: string;
  origin?: TextOrigin;
  created_at?: string;
  updated_at?: string;
};

export type TriageFlags = {
  opened: boolean;
  skipped: boolean;
  save_worthy: boolean;
  share_worthy: boolean;
};

export type ArticleListItem = TriageFlags & {
  id: number;
  title: string;
  canonical_url: string;
  author: string | null;
  published_at: string | null;
  source: SourceRef | null;
  capture_status: CaptureStatus;
  capture_note: string;
  summary: TextRecord | null;
};

export type ArticleDetail = ArticleListItem & {
  extracted_text: string;
  note: TextRecord | null;
  draft: TextRecord | null;
};

export type ChatMessage = {
  id: number;
  body: string;
  origin: TextOrigin;
  created_at: string;
};

export type NotionResult = {
  status: "success" | "failed";
  notion_url: string | null;
  error_message: string | null;
};

export type SettingsValues = {
  ollama_base_url: string;
  ollama_api_key: string;
  ollama_model: string;
  include_instructions: string;
  skip_instructions: string;
  notion_token: string;
  notion_database_id: string;
};

export const EMPTY_SETTINGS: SettingsValues = {
  ollama_base_url: "https://ollama.com/v1",
  ollama_api_key: "",
  ollama_model: "gemma4:31b",
  include_instructions: "",
  skip_instructions: "",
  notion_token: "",
  notion_database_id: "",
};
