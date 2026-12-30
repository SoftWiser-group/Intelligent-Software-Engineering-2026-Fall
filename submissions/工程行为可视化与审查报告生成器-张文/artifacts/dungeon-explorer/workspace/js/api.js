/*
 * Dungeon Explorer — tiny browser client for the records archive API.
 * Dependency-free and injectable (fetch/timeout) so the Node tests can drive
 * it with a fake transport.
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  if (root) root.DungeonApi = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  "use strict";

  const root = typeof globalThis !== "undefined" ? globalThis : this;
  const DEFAULT_NAME = "无名提灯者";
  const MAX_NAME_LENGTH = 18;
  const DEFAULT_TIMEOUT = 6000;

  function sanitizeName(value) {
    const text = String(value === undefined || value === null ? "" : value)
      .replace(/[\u0000-\u001f\u007f]/g, " ")
      .replace(/[<>&"'`]/g, "")
      .replace(/\s+/g, " ")
      .trim()
      .slice(0, MAX_NAME_LENGTH);
    return text || DEFAULT_NAME;
  }

  function randomHex(byteLength) {
    const bytes = new Uint8Array(byteLength);
    const cryptoApi = root.crypto || (typeof crypto !== "undefined" ? crypto : null);
    if (cryptoApi && typeof cryptoApi.getRandomValues === "function") {
      cryptoApi.getRandomValues(bytes);
    } else {
      for (let i = 0; i < bytes.length; i += 1) bytes[i] = Math.floor(Math.random() * 256);
    }
    return Array.prototype.map
      .call(bytes, function (byte) {
        return byte.toString(16).padStart(2, "0");
      })
      .join("");
  }

  function generateIdentity() {
    return {
      id: "p_" + randomHex(8),
      token: randomHex(16)
    };
  }

  function createClient(options) {
    const opts = options || {};
    const baseUrl = String(opts.baseUrl || "").replace(/\/+$/, "");
    const timeout = Math.max(500, Number(opts.timeout) || DEFAULT_TIMEOUT);
    const fetchImpl =
      opts.fetch ||
      (typeof root.fetch === "function" ? root.fetch.bind(root) : null);

    function request(path, config) {
      if (!fetchImpl) {
        return Promise.reject(makeError("fetch_unavailable", "Fetch is not available in this browser.", 0));
      }
      const settings = config || {};
      const controller =
        typeof root.AbortController === "function" && settings.signal === undefined
          ? new root.AbortController()
          : null;
      const signal = settings.signal || (controller ? controller.signal : undefined);
      let timer = 0;
      if (controller) {
        timer = root.setTimeout(function () {
          controller.abort();
        }, timeout);
      }

      const requestOptions = {
        method: settings.method || "GET",
        headers: { Accept: "application/json" }
      };
      if (settings.body !== undefined) {
        requestOptions.headers["Content-Type"] = "application/json";
        requestOptions.body = JSON.stringify(settings.body);
      }
      if (signal) requestOptions.signal = signal;

      return Promise.resolve()
        .then(function () {
          return fetchImpl(baseUrl + path, requestOptions);
        })
        .then(function (response) {
          return Promise.resolve(response.text()).then(function (text) {
            let payload = null;
            if (text) {
              try {
                payload = JSON.parse(text);
              } catch (error) {
                payload = { raw: text };
              }
            }
            if (!response.ok) {
              const code = payload && payload.error ? payload.error : "http_" + response.status;
              const message =
                payload && payload.message
                  ? payload.message
                  : "The records archive rejected the request.";
              throw makeError(code, message, response.status, payload);
            }
            return payload === null ? {} : payload;
          });
        })
        .catch(function (error) {
          if (error && error.name === "AbortError") {
            throw makeError("timeout", "The records archive did not answer in time.", 0);
          }
          if (error && error.code) throw error;
          throw makeError("network_error", "Could not reach the records archive.", 0, null, error);
        })
        .finally(function () {
          if (timer) root.clearTimeout(timer);
        });
    }

    return {
      baseUrl: baseUrl,
      health: function () {
        return request("/api/health");
      },
      stats: function () {
        return request("/api/stats");
      },
      leaderboard: function (query) {
        const source = query || {};
        const params = [];
        params.push("metric=" + encodeURIComponent(source.metric === "time" ? "time" : "score"));
        params.push("limit=" + encodeURIComponent(String(source.limit || 10)));
        if (source.playerId) params.push("playerId=" + encodeURIComponent(source.playerId));
        return request("/api/leaderboard?" + params.join("&"));
      },
      getProfile: function (playerId) {
        return request("/api/profiles/" + encodeURIComponent(String(playerId || "")));
      },
      saveProfile: function (input) {
        const source = input || {};
        return request("/api/profiles", {
          method: "POST",
          body: {
            id: source.id,
            name: sanitizeName(source.name),
            token: source.token
          }
        });
      },
      submitRun: function (input) {
        const source = input || {};
        return request("/api/runs", {
          method: "POST",
          body: {
            playerId: source.playerId,
            token: source.token,
            run: source.run || {},
            seed: source.seed
          }
        });
      }
    };
  }

  function makeError(code, message, status, payload, cause) {
    const error = new Error(message);
    error.name = "DungeonApiError";
    error.code = code;
    error.status = status || 0;
    error.payload = payload || null;
    if (cause) error.cause = cause;
    return error;
  }

  return {
    DEFAULT_NAME: DEFAULT_NAME,
    MAX_NAME_LENGTH: MAX_NAME_LENGTH,
    createClient: createClient,
    generateIdentity: generateIdentity,
    sanitizeName: sanitizeName
  };
});
