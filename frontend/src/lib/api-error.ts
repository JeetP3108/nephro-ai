export class ApiError extends Error {
  readonly status: number;
  readonly code: string | null;
  readonly requestId: string | null;

  constructor(
    message: string,
    options: { status: number; code?: string | null; requestId?: string | null },
  ) {
    super(message);
    this.name = "ApiError";
    this.status = options.status;
    this.code = options.code ?? null;
    this.requestId = options.requestId ?? null;
  }
}

interface FastApiValidationIssue {
  loc?: unknown;
  msg?: unknown;
  type?: unknown;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

export function parseApiErrorDetail(payload: unknown): {
  message: string;
  code: string | null;
} {
  if (!isRecord(payload)) {
    return { message: "The API returned an unexpected error.", code: null };
  }

  const detail = payload.detail;
  if (typeof detail === "string" && detail.trim()) {
    return { message: detail, code: typeof payload.code === "string" ? payload.code : null };
  }

  if (isRecord(detail)) {
    const message =
      typeof detail.message === "string" && detail.message.trim()
        ? detail.message
        : "The request was rejected.";
    const code = typeof detail.code === "string" ? detail.code : null;
    return { message, code };
  }

  if (Array.isArray(detail)) {
    const messages = detail
      .map((issue) => {
        if (!isRecord(issue)) {
          return null;
        }
        const typed = issue as FastApiValidationIssue;
        return typeof typed.msg === "string" ? typed.msg : null;
      })
      .filter((item): item is string => Boolean(item));
    if (messages.length > 0) {
      return { message: messages.join(" "), code: "validation_error" };
    }
  }

  return { message: "The API returned an unexpected error.", code: null };
}
