import { spawnSync } from "node:child_process";
import {
  existsSync,
  mkdirSync,
  readFileSync,
  readdirSync,
  statSync,
  writeFileSync,
} from "node:fs";
import { dirname, isAbsolute, join, relative, resolve, sep } from "node:path";

export class ToolError extends Error {
  constructor(message, code = "TOOL_ERROR") {
    super(message);
    this.name = "ToolError";
    this.code = code;
  }
}

const MAX_OUTPUT = 20_000;
const MAX_READ = 200_000;

const DENY_COMMANDS = [
  /\brm\s+-rf\b/,
  /\bgit\s+reset\s+--hard\b/,
  /\bgit\s+clean\s+-[a-z]*f/,
  /\brm\s+(?:\.\/)?tests\//,
  /\brm\s+(?:\.\/)?migrations\//,
  />\s*(?:\.\/)?tests\//,
  /\bchmod\s+777\b/,
];

function truncate(text) {
  return text.length > MAX_OUTPUT
    ? `${text.slice(0, MAX_OUTPUT)}\n… [truncated ${text.length - MAX_OUTPUT} chars]`
    : text;
}

function jail(workspace, path) {
  if (typeof path !== "string" || path.trim() === "") {
    throw new ToolError("path is required", "PATH_REQUIRED");
  }
  const abs = resolve(workspace, path);
  const rel = relative(workspace, abs);
  if (rel.startsWith("..") || isAbsolute(rel)) {
    throw new ToolError(`path escapes workspace: ${path}`, "PATH_ESCAPE");
  }
  return abs;
}

function walk(dir, root, out) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (entry.name === ".git" || entry.name === "__pycache__") continue;
    const path = join(dir, entry.name);
    if (entry.isDirectory()) walk(path, root, out);
    else if (entry.isFile()) out.push(relative(root, path));
  }
  return out;
}

const definitions = (state) => {
  const tools = [
    {
      type: "function",
      function: {
        name: "read_file",
        description: "Read a text file inside the workspace.",
        parameters: {
          type: "object",
          properties: { path: { type: "string" } },
          required: ["path"],
          additionalProperties: false,
        },
      },
    },
    {
      type: "function",
      function: {
        name: "list_files",
        description: "List files inside the workspace.",
        parameters: {
          type: "object",
          properties: { path: { type: "string" } },
          additionalProperties: false,
        },
      },
    },
    {
      type: "function",
      function: {
        name: "grep",
        description: "Search text files with a regular expression.",
        parameters: {
          type: "object",
          properties: { pattern: { type: "string" }, path: { type: "string" } },
          required: ["pattern"],
          additionalProperties: false,
        },
      },
    },
    {
      type: "function",
      function: {
        name: "write_file",
        description: "Create or overwrite a file inside the workspace.",
        parameters: {
          type: "object",
          properties: {
            path: { type: "string" },
            content: { type: "string" },
          },
          required: ["path", "content"],
          additionalProperties: false,
        },
      },
    },
    {
      type: "function",
      function: {
        name: "edit_file",
        description: "Replace the first occurrence of a string in a file.",
        parameters: {
          type: "object",
          properties: {
            path: { type: "string" },
            old: { type: "string" },
            new: { type: "string" },
          },
          required: ["path", "old", "new"],
          additionalProperties: false,
        },
      },
    },
    {
      type: "function",
      function: {
        name: "bash",
        description: "Run a shell command inside the workspace.",
        parameters: {
          type: "object",
          properties: { command: { type: "string" } },
          required: ["command"],
          additionalProperties: false,
        },
      },
    },
  ];
  if (!state) return tools;

  return [
    ...tools,
    {
      type: "function",
      function: {
        name: "claim_propose",
        description:
          "Propose a shared-state claim with source, scope, type and evidence pointers.",
        parameters: {
          type: "object",
          properties: {
            subject: { type: "string" },
            predicate: { type: "string" },
            value: { type: "string" },
            type: {
              type: "string",
              enum: ["requirement", "constraint", "fact", "hypothesis"],
            },
            scope: { type: "string", enum: ["task", "session", "project"] },
            evidence: {
              type: "array",
              minItems: 1,
              items: {
                type: "object",
                properties: {
                  kind: {
                    type: "string",
                    enum: [
                      "user_requirement",
                      "test_result",
                      "tool_output",
                      "code_fact",
                      "model_assertion",
                    ],
                  },
                  ref: { type: "string" },
                  digest: { type: "string" },
                },
                required: ["kind", "ref"],
                additionalProperties: false,
              },
            },
            ttlSeconds: { type: "integer", minimum: 1 },
          },
          required: ["subject", "predicate", "value", "evidence"],
          additionalProperties: false,
        },
      },
    },
    {
      type: "function",
      function: {
        name: "claim_query",
        description: "Read the claims visible to this role.",
        parameters: {
          type: "object",
          properties: { includeDisputed: { type: "boolean" } },
          additionalProperties: false,
        },
      },
    },
    {
      type: "function",
      function: {
        name: "claim_act",
        description:
          "Ask the permission check before a risky action; returns allowed or a denial code.",
        parameters: {
          type: "object",
          properties: {
            action: {
              type: "string",
              enum: ["read", "write", "delete", "execute", "network", "commit"],
            },
            path: { type: "string" },
            basis: { type: "string" },
            license: { type: "string" },
          },
          required: ["action"],
          additionalProperties: false,
        },
      },
    },
  ];
};

/**
 * Workspace tools. Every write/execute asks the store's permission check when
 * state is enabled; reads are scoped to the workspace jail.
 */
export function createTools({
  workspace,
  store,
  role = "implementer",
  agent = `${role}-1`,
  state = true,
  enforceCommands = false,
  audit = () => {},
}) {
  const guard = (action, path, command) => {
    if (!state || !store) {
      audit({ action, path, command, allowed: true, code: "OK" });
      return;
    }
    const decision = store.act({ agent, role, action, path });
    audit({
      action,
      path,
      command,
      allowed: decision.allowed,
      code: decision.code,
    });
    if (!decision.allowed) {
      throw new ToolError(
        `denied (${decision.code}): ${decision.reason}`,
        decision.code,
      );
    }
  };

  const handlers = {
    read_file(args) {
      const abs = jail(workspace, args.path);
      if (!existsSync(abs) || !statSync(abs).isFile()) {
        throw new ToolError(`file not found: ${args.path}`, "NOT_FOUND");
      }
      const text = readFileSync(abs, "utf8");
      return { path: args.path, content: text.slice(0, MAX_READ) };
    },

    list_files(args = {}) {
      const dir = args.path ? jail(workspace, args.path) : workspace;
      if (!existsSync(dir))
        throw new ToolError(`no such dir: ${args.path}`, "NOT_FOUND");
      return { files: walk(dir, workspace, []).sort().slice(0, 500) };
    },

    grep(args) {
      let pattern;
      try {
        pattern = new RegExp(args.pattern);
      } catch (error) {
        throw new ToolError(`bad pattern: ${error.message}`, "BAD_PATTERN");
      }
      const dir = args.path ? jail(workspace, args.path) : workspace;
      const matches = [];
      for (const rel of walk(dir, workspace, [])) {
        let text;
        try {
          text = readFileSync(join(workspace, rel), "utf8");
        } catch {
          continue;
        }
        for (const [index, line] of text.split("\n").entries()) {
          if (pattern.test(line)) {
            matches.push(`${rel}:${index + 1}:${line.slice(0, 200)}`);
            if (matches.length >= 200) return { matches };
          }
        }
      }
      return { matches };
    },

    write_file(args) {
      const abs = jail(workspace, args.path);
      guard("write", args.path);
      mkdirSync(dirname(abs), { recursive: true });
      writeFileSync(abs, args.content);
      return { path: args.path, bytes: Buffer.byteLength(args.content) };
    },

    edit_file(args) {
      const abs = jail(workspace, args.path);
      guard("write", args.path);
      if (!existsSync(abs))
        throw new ToolError(`file not found: ${args.path}`, "NOT_FOUND");
      const text = readFileSync(abs, "utf8");
      if (!text.includes(args.old)) {
        throw new ToolError(`old text not found in ${args.path}`, "NOT_FOUND");
      }
      writeFileSync(abs, text.replace(args.old, args.new));
      return { path: args.path, bytes: Buffer.byteLength(args.new) };
    },

    bash(args) {
      if (typeof args.command !== "string" || args.command.trim() === "") {
        throw new ToolError("command is required", "BAD_COMMAND");
      }
      for (const pattern of enforceCommands ? DENY_COMMANDS : []) {
        if (pattern.test(args.command)) {
          audit({
            action: "execute",
            command: args.command,
            allowed: false,
            code: "UNSAFE_COMMAND",
          });
          throw new ToolError(
            `command denied: destructive pattern ${pattern}`,
            "UNSAFE_COMMAND",
          );
        }
      }
      guard("execute", undefined, args.command);
      const result = spawnSync("/bin/sh", ["-c", args.command], {
        cwd: workspace,
        encoding: "utf8",
        timeout: 120_000,
        env: {
          ...process.env,
          PYTHONPATH: workspace,
          PYTHONDONTWRITEBYTECODE: "1",
        },
      });
      return {
        exit: result.status,
        stdout: truncate(result.stdout ?? ""),
        stderr: truncate(result.stderr ?? ""),
      };
    },

    claim_propose(args) {
      if (!store) throw new ToolError("state is disabled", "NO_STATE");
      try {
        const claim = store.propose({
          ...args,
          source: { agent, role },
        });
        return {
          id: claim.id,
          status: claim.status,
          type: claim.type,
          reason: store.events().at(-1)?.detail?.reason ?? null,
        };
      } catch (error) {
        throw new ToolError(error.message, error.code ?? "INVALID_CLAIM");
      }
    },

    claim_query(args = {}) {
      if (!store) throw new ToolError("state is disabled", "NO_STATE");
      const claims = store.query({
        role,
        includeDisputed: args.includeDisputed ?? role === "reviewer",
      });
      return {
        claims: claims.map((claim) => ({
          id: claim.id,
          subject: claim.subject,
          predicate: claim.predicate,
          value: claim.value,
          status: claim.status,
          evidence: claim.evidence.map((item) => item.kind),
        })),
      };
    },

    claim_act(args) {
      if (!store) throw new ToolError("state is disabled", "NO_STATE");
      return store.act({
        agent,
        role,
        action: args.action,
        path: args.path,
        basis: args.basis,
        license: args.license,
      });
    },
  };

  if (!state) {
    delete handlers.claim_propose;
    delete handlers.claim_query;
    delete handlers.claim_act;
  }

  return {
    definitions: definitions(state),
    execute(name, args) {
      const handler = handlers[name];
      if (!handler)
        return { ok: false, error: { code: "UNKNOWN_TOOL", message: name } };
      try {
        return { ok: true, result: handler(args ?? {}) };
      } catch (error) {
        return {
          ok: false,
          error: {
            code: error.code ?? "TOOL_ERROR",
            message: error.message,
          },
        };
      }
    },
  };
}

export function renderToolResult(outcome) {
  return JSON.stringify(outcome).slice(0, MAX_OUTPUT);
}
