/** Talk to the FastAPI server. Errors carry the server's own plain message. */
export const request = async <T,>(path: string, init?: RequestInit): Promise<T> => {
  const res = await fetch(path, init);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const detail = body.detail;
    const first = Array.isArray(detail) ? detail[0] : null;
    const message = typeof detail === "string" ? detail : first ? `${first.loc?.at(-1) ?? "value"}: ${first.msg}` : res.statusText;
    throw new Error(message);
  }
  return res.json();
};

const send = <T,>(method: string, path: string, body?: unknown) =>
  request<T>(path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });

export const post = <T,>(path: string, body?: unknown) => send<T>("POST", path, body);
export const put = <T,>(path: string, body?: unknown) => send<T>("PUT", path, body);
