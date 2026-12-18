/** Talk to the FastAPI server. Errors carry the server's own plain message. */
export const request = async <T,>(path: string, init?: RequestInit): Promise<T> => {
  const res = await fetch(path, init);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(typeof body.detail === "string" ? body.detail : res.statusText);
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
