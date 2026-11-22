# React API client and form error mapping

Labels: [YII] [WEB] [OPINION]. Examples assume TypeScript, `fetch`, and a bearer token; adapt to the project's existing libraries (do not add axios/react-query/react-hook-form unless already used or approved). Versions of frontend libraries were not verified here.

## API client
```ts
// api/client.ts
export type FieldErrors = Record<string, string[]>;

export class ApiError extends Error {
  constructor(public status: number, message: string, public fieldErrors: FieldErrors = {}) {
    super(message);
  }
}

const BASE = import.meta.env.VITE_API_URL ?? '/api';   // Vite example; use the project's env mechanism

let accessToken: string | null = null;                  // in memory; see contracts.md for tradeoffs
export const setAccessToken = (t: string | null) => { accessToken = t; };

function toFieldErrors(body: unknown): FieldErrors {
  // Yii2 default 422: [{ field, message }]
  if (Array.isArray(body)) {
    return body.reduce<FieldErrors>((acc, e: any) => {
      if (e && typeof e.field === 'string') (acc[e.field] ??= []).push(String(e.message));
      return acc;
    }, {});
  }
  return {};
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<{ data: T; headers: Headers }> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: {
      Accept: 'application/json',
      ...(init.body ? { 'Content-Type': 'application/json' } : {}),
      ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
      ...init.headers,
    },
  });
  const body = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) {
    const message = (body && !Array.isArray(body) && body.message) || res.statusText;
    throw new ApiError(res.status, String(message), res.status === 422 ? toFieldErrors(body) : {});
  }
  return { data: body as T, headers: res.headers };
}

export function pageMeta(h: Headers) {
  return {
    total: Number(h.get('X-Pagination-Total-Count') ?? 0),
    pages: Number(h.get('X-Pagination-Page-Count') ?? 0),
    page: Number(h.get('X-Pagination-Current-Page') ?? 1),
    perPage: Number(h.get('X-Pagination-Per-Page') ?? 0),
  };
}
```
- `X-Pagination-*` readable only if exposed via CORS (or same origin). [WEB ⚠] [YII ⚠]
- Handle 401 centrally (clear token, redirect) and 429 with backoff using `X-Rate-Limit-Reset`. [YII ✔ header name]

## Form with server validation errors (plain React)
```tsx
function PostForm() {
  const [values, setValues] = useState({ title: '', body: '' });
  const [errors, setErrors] = useState<FieldErrors>({});
  const [formError, setFormError] = useState<string | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setErrors({}); setFormError(null);
    try {
      await api('/v1/posts', { method: 'POST', body: JSON.stringify(values) });
    } catch (err) {
      if (err instanceof ApiError && err.status === 422) setErrors(err.fieldErrors);
      else setFormError(err instanceof ApiError ? err.message : 'Unexpected error');
    }
  }
  return (
    <form onSubmit={onSubmit} noValidate>
      <input value={values.title} onChange={e => setValues(v => ({ ...v, title: e.target.value }))} aria-invalid={!!errors.title} />
      {errors.title?.map(m => <p key={m} role="alert">{m}</p>)}
      {/* ... */}
      {formError && <p role="alert">{formError}</p>}
    </form>
  );
}
```
With a form library, feed `fieldErrors` into its `setError(field, {message})` equivalent.

## Notes
- Send JSON keys exactly as the Yii2 form/model expects (`load($data, '')` on the server for flat JSON). [YII ⚠ see yii2-validation]
- Client validation duplicates a subset of rules for UX only; the server remains authoritative. [OPINION]
- Server returns snake_case by default if DB columns are snake_case; convert at the client boundary only if the project convention requires it, in one place. [OPINION]
- Abort in-flight requests on unmount (`AbortController`) to avoid state updates on unmounted components. [WEB ⚠]
