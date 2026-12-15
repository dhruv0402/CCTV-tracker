export type Role =
  | "ADMIN"
  | "ENROLMENT_OFFICER"
  | "OPERATOR"
  | "INVESTIGATOR"
  | "APPROVER"
  | "AUDITOR";

export interface ReviewItem {
  sighting_id: string;
  machine_status: "HIGH_CANDIDATE" | "REVIEW_CANDIDATE" | "UNKNOWN" | "UNUSABLE_FACE";
  verification_state: "UNVERIFIED" | "VERIFIED_BY_HUMAN" | "REJECTED_BY_HUMAN";
  display_label: string;
  blurred: boolean;
  match_score: number | null;
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null
): Promise<T> {
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const res = await fetch(path, { ...options, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail ?? err.error?.message ?? "Request failed");
  }
  return (await res.json()) as T;
}
