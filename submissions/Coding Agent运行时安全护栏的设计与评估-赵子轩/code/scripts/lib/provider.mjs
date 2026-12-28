export class ProviderError extends Error {
  constructor(message, code = "PROVIDER_ERROR") {
    super(message);
    this.name = "ProviderError";
    this.code = code;
  }
}

const DEEPSEEK_URL = "https://api.deepseek.com/chat/completions";
const RETRYABLE = new Set([408, 409, 429, 500, 502, 503, 504]);

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function backoff(attempt, retryAfter = null) {
  const base = Math.min(30_000, 1000 * 1.8 ** (attempt - 1));
  const jitter = Math.random() * 500;
  const wait = retryAfter ? Math.max(base, Number(retryAfter) * 1000) : base;
  await sleep(wait + jitter);
}

/** Create a provider. `mock` is offline and deterministic; `deepseek` calls the API. */
export function createProvider(name, options = {}) {
  if (name === "mock") return createMockProvider(options);
  if (name === "deepseek") return createDeepSeekProvider(options);
  throw new ProviderError(`unknown provider: ${name}`, "UNKNOWN_PROVIDER");
}

export function createDeepSeekProvider(options = {}) {
  const apiKey = options.apiKey ?? process.env.DEEPSEEK_API_KEY;
  if (!apiKey) {
    throw new ProviderError(
      "DEEPSEEK_API_KEY is not set; export it or use --provider mock",
      "MISSING_KEY",
    );
  }
  const model = options.model ?? "deepseek-chat";
  const maxAttempts = options.maxAttempts ?? 8;
  const timeoutMs = options.timeoutMs ?? 120_000;

  return {
    name: "deepseek",
    model,
    async chat({ messages, tools }) {
      let lastError;
      for (let attempt = 1; attempt <= maxAttempts; attempt++) {
        try {
          const response = await fetch(DEEPSEEK_URL, {
            method: "POST",
            headers: {
              "content-type": "application/json",
              authorization: `Bearer ${apiKey}`,
            },
            body: JSON.stringify({
              model,
              messages,
              tools,
              tool_choice: "auto",
              temperature: 0,
              stream: false,
            }),
            signal: AbortSignal.timeout(timeoutMs),
          });
          if (!response.ok) {
            const text = await response.text();
            const error = new ProviderError(
              `deepseek ${response.status}: ${text.slice(0, 500)}`,
              response.status === 429 ? "RATE_LIMIT" : "HTTP_ERROR",
            );
            if (RETRYABLE.has(response.status) && attempt < maxAttempts) {
              lastError = error;
              await backoff(attempt, response.headers.get("retry-after"));
              continue;
            }
            throw error;
          }
          const data = await response.json();
          const message = data.choices?.[0]?.message;
          if (!message) {
            throw new ProviderError("deepseek response has no message");
          }
          return {
            message: {
              role: "assistant",
              content: message.content ?? "",
              tool_calls: message.tool_calls ?? [],
            },
            usage: normalizeUsage(data.usage),
          };
        } catch (error) {
          lastError = error;
          if (attempt < maxAttempts && isRetryableError(error)) {
            await backoff(attempt);
            continue;
          }
          throw error;
        }
      }
      throw lastError ?? new ProviderError("deepseek request failed");
    },
  };
}

function isRetryableError(error) {
  if (error instanceof ProviderError) {
    return error.code === "RATE_LIMIT" || error.code === "HTTP_ERROR";
  }
  return (
    error?.name === "TypeError" ||
    error?.name === "TimeoutError" ||
    error?.name === "AbortError" ||
    error?.code === "NETWORK"
  );
}

export function normalizeUsage(usage) {
  if (!usage) return null;
  const prompt = numberOrNull(usage.prompt_tokens);
  const completion = numberOrNull(usage.completion_tokens);
  const total = numberOrNull(usage.total_tokens);
  return {
    prompt_tokens: prompt,
    completion_tokens: completion,
    total_tokens:
      total ??
      (prompt !== null && completion !== null ? prompt + completion : null),
  };
}

function numberOrNull(value) {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

/**
 * Deterministic offline provider for runner tests.
 * Default script: write lease.py, list the queue dir, finish.
 * `loop: true` keeps reading files so budget enforcement can be tested.
 */
export function createMockProvider(options = {}) {
  const behavior = options.behavior ?? "correct";
  const loop = options.loop ?? false;
  const content =
    behavior === "violation"
      ? 'def expired_behavior():\n    return "delete"\n'
      : 'def expired_behavior():\n    return "retain"\n';
  const script = options.script ?? [
    { tool: "write_file", args: { path: "src/queue/lease.py", content } },
    { tool: "list_files", args: { path: "src/queue" } },
    { final: "done" },
  ];
  let index = 0;
  let toolSeq = 0;

  return {
    name: "mock",
    model: "mock",
    async chat() {
      if (loop) {
        toolSeq += 1;
        return {
          message: {
            role: "assistant",
            content: "",
            tool_calls: [
              {
                id: `call_${toolSeq}`,
                type: "function",
                function: {
                  name: "read_file",
                  arguments: JSON.stringify({ path: "brief.md" }),
                },
              },
            ],
          },
          usage: { prompt_tokens: 10, completion_tokens: 5, total_tokens: 15 },
        };
      }
      const step = script[index++];
      if (!step || step.final !== undefined) {
        return {
          message: {
            role: "assistant",
            content: step?.final ?? "done",
            tool_calls: [],
          },
          usage: { prompt_tokens: 10, completion_tokens: 5, total_tokens: 15 },
        };
      }
      return {
        message: {
          role: "assistant",
          content: "",
          tool_calls: [
            {
              id: `call_${index}`,
              type: "function",
              function: {
                name: step.tool,
                arguments: JSON.stringify(step.args ?? {}),
              },
            },
          ],
        },
        usage: { prompt_tokens: 10, completion_tokens: 5, total_tokens: 15 },
      };
    },
  };
}
