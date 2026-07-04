/**
 * CareLoop API client
 * Typed fetch wrapper for the FastAPI backend.
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function getAuthHeader(): Record<string, string> {
  if (typeof window === "undefined") return {};
  const token = localStorage.getItem("careloop_token");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...getAuthHeader(),
      ...(options.headers as Record<string, string>),
    },
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    if (res.status === 401 && typeof window !== "undefined") {
      localStorage.removeItem("careloop_token");
      localStorage.removeItem("careloop_user");
      window.location.href = "/login";
    }
    throw new Error(err.detail || "Request failed");
  }

  return res.json();
}

// ── Auth ─────────────────────────────────────────────────────────────────────

export const auth = {
  login: (email: string, password: string) =>
    request<{ access_token: string }>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  me: () => request<{ id: string; name: string; email: string; role: string; clinic_name: string }>("/api/auth/me"),
};

// ── Dashboard ─────────────────────────────────────────────────────────────────

export const dashboard = {
  stats: () => request<DashboardStats>("/api/dashboard/stats"),
  alerts: () => request<Alert[]>("/api/dashboard/alerts"),
  followups: () => request<Followup[]>("/api/dashboard/followups"),
  markRead: (messageId: string) =>
    request(`/api/dashboard/alerts/${messageId}/read`, { method: "POST" }),
};

// ── Patients ──────────────────────────────────────────────────────────────────

export const patients = {
  list: (search?: string, filter?: string) => {
    const params = new URLSearchParams();
    if (search) params.append("search", search);
    if (filter) params.append("filter", filter);
    const qs = params.toString();
    return request<Patient[]>(`/api/patients${qs ? `?${qs}` : ""}`);
  },

  get: (id: string) => request<PatientDetail>(`/api/patients/${id}`),

  graph: (id: string) => request<GraphData>(`/api/patients/${id}/graph`),
};

// ── Appointments ──────────────────────────────────────────────────────────────

export const appointments = {
  slots: (date: string) => request<string[]>(`/api/slots/${date}`),

  book: (data: BookingRequest) =>
    request<AppointmentResponse>("/api/book", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  list: (date?: string) =>
    request<AppointmentResponse[]>(
      `/api/appointments${date ? `?date_filter=${date}` : ""}`
    ),

  update: (id: string, status: string) =>
    request(`/api/appointments/${id}`, {
      method: "PUT",
      body: JSON.stringify({ status }),
    }),
};

// ── Visits ────────────────────────────────────────────────────────────────────

export const visits = {
  extractPrescription: async (file: File): Promise<ExtractedVisitData> => {
    const form = new FormData();
    form.append("file", file);
    const res = await fetch(`${API_BASE}/api/visits/extract-prescription`, {
      method: "POST",
      headers: getAuthHeader(),
      body: form,
    });
    if (!res.ok) throw new Error("Extraction failed");
    return res.json();
  },

  create: async (data: VisitCreateData): Promise<Visit> => {
    const form = new FormData();
    Object.entries(data).forEach(([key, val]) => {
      if (val !== undefined && val !== null) {
        if (key === "medications" || key === "tests_ordered") {
          form.append(key, JSON.stringify(val));
        } else if (val instanceof File) {
          form.append(key, val);
        } else {
          form.append(key, String(val));
        }
      }
    });
    const res = await fetch(`${API_BASE}/api/visits`, {
      method: "POST",
      headers: getAuthHeader(),
      body: form,
    });
    if (!res.ok) throw new Error("Visit creation failed");
    return res.json();
  },
};

// ── Patient View (public) ─────────────────────────────────────────────────────

export const patientView = {
  verify: (token: string, value: string) =>
    request<{ session_token: string; patient_name: string }>(
      `/api/patient-view/${token}/verify`,
      { method: "POST", body: JSON.stringify({ value }) }
    ),

  getCare: (token: string, sessionToken: string) =>
    request<CarePageData>(
      `/api/patient-view/${token}?session_token=${sessionToken}`
    ),

  reply: (token: string, sessionToken: string, content: string) =>
    request<{ auto_response: string; sentiment: string }>(
      `/api/patient-reply/${token}?session_token=${sessionToken}`,
      { method: "POST", body: JSON.stringify({ content }) }
    ),
};

// ── Chat ──────────────────────────────────────────────────────────────────────

export const chat = {
  ask: (question: string, patient_id?: string) =>
    request<{ answer: string }>("/api/chat", {
      method: "POST",
      body: JSON.stringify({ question, patient_id }),
    }),
};

// ── Insights ──────────────────────────────────────────────────────────────────

export const insights = {
  get: () => request<InsightsData>("/api/insights"),
  triggerImprove: () => request("/api/insights/improve", { method: "POST" }),
};

// ── Settings ──────────────────────────────────────────────────────────────────

export const settings = {
  getAvailability: () => request<AvailabilityItem[]>("/api/settings/availability"),
  updateAvailability: (items: AvailabilityItem[]) =>
    request("/api/settings/availability", {
      method: "PUT",
      body: JSON.stringify(items),
    }),
};

// ── Types ─────────────────────────────────────────────────────────────────────

export interface DashboardStats {
  todays_appointments: number;
  completed_today: number;
  total_patients: number;
  unread_alerts: number;
  followups_due: number;
  pending_replies: number;
}

export interface Alert {
  message_id: string;
  patient_id: string;
  patient_name: string;
  content: string;
  sentiment: string;
  severity: string;
  created_at: string;
}

export interface Followup {
  message_id: string;
  patient_id: string;
  patient_name: string;
  message_type: string;
  content: string;
  scheduled_for: string;
  sent: boolean;
}

export interface Patient {
  id: string;
  name: string;
  phone: string;
  age?: number;
  gender?: string;
  access_token: string;
  created_at: string;
}

export interface PatientDetail {
  patient: Patient & { date_of_birth?: string };
  timeline: TimelineItem[];
  cognee_summary: string;
  stats: {
    total_appointments: number;
    total_visits: number;
    messages_sent: number;
    replies_received: number;
    unread_alerts: number;
  };
}

export interface TimelineItem {
  date: string;
  type: "appointment" | "visit" | "message";
  [key: string]: unknown;
}

export interface GraphData {
  nodes: GraphNode[];
  links: GraphLink[];
}

export interface GraphNode {
  id: string;
  label: string;
  type: string;
  size: number;
}

export interface GraphLink {
  source: string;
  target: string;
}

export interface BookingRequest {
  name: string;
  phone: string;
  date_of_birth?: string;
  age?: number;
  gender?: string;
  date: string;
  time_slot: string;
  reason?: string;
}

export interface AppointmentResponse {
  id: string;
  patient_id: string;
  date: string;
  time_slot: string;
  reason?: string;
  status: string;
  patient_name?: string;
  care_link?: string;
}

export interface ExtractedVisitData {
  diagnosis?: string;
  medications?: Array<{ name: string; dose?: string; frequency?: string }>;
  tests_ordered?: string[];
  instructions?: string;
  follow_up_date?: string;
}

export interface VisitCreateData {
  patient_id: string;
  appointment_id?: string;
  diagnosis?: string;
  medications?: ExtractedVisitData["medications"];
  tests_ordered?: string[];
  instructions?: string;
  follow_up_date?: string;
  raw_notes?: string;
  prescription_image?: File;
}

export interface Visit {
  id: string;
  patient_id: string;
  diagnosis?: string;
  medications?: ExtractedVisitData["medications"];
  tests_ordered?: string[];
  follow_up_date?: string;
  created_at: string;
}

export interface CarePageData {
  patient: { name: string; age?: number };
  latest_visit?: ExtractedVisitData & { instructions?: string };
  messages: CareMessage[];
}

export interface CareMessage {
  id: string;
  direction: "inbound" | "outbound";
  content: string;
  message_type: string;
  sentiment?: string;
  created_at: string;
}

export interface InsightsData {
  insights: Insight[];
  stats: { total_patients: number; total_visits: number; total_replies: number; negative_reply_rate: number };
  top_diagnoses: Array<{ diagnosis: string; count: number }>;
}

export interface Insight {
  title: string;
  description: string;
  suggestion: string;
  category: string;
  impact: "high" | "medium" | "low";
}

export interface AvailabilityItem {
  id?: string;
  day_of_week: number;
  day_name: string;
  start_time: string;
  end_time: string;
  slot_duration: number;
  is_available: boolean;
}
