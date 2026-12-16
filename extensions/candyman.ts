import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import {
  getAgentDir,
  type ExtensionAPI,
  type ExtensionContext,
} from "@earendil-works/pi-coding-agent";
import {
  contextMessages,
  newestMarker,
  withoutSupersededMarkers,
} from "./context-compat";

const EXTENSION_DIR = dirname(fileURLToPath(import.meta.url));
const SKILL_PATH = join(
  EXTENSION_DIR,
  "..",
  "skills",
  "candyman",
  "SKILL.md",
);
const STATE_ENTRY_TYPE = "candyman-state";
const RULES_MESSAGE_TYPE = "candyman-rules";
const DISABLED_MESSAGE_TYPE = "candyman-disabled";
const STATUS_KEY = "candyman";

const STOP_PHRASES = new Set(["stop candyman mode", "normal mode"]);
const DISABLED_NOTICE = "Candyman off. Stop using all earlier Candyman modes.";
const DEFAULT_MODE = "mushrooms";

type CandymanConfig = {
  alwaysOn?: boolean;
  hideStatus?: boolean;
};

type OmpSessionSwitchAPI = {
  on(
    event: "session_switch" | "session_branch",
    handler: (event: unknown, ctx: ExtensionContext) => Promise<void>,
  ): unknown;
};

function loadConfig(): CandymanConfig {
  try {
    return JSON.parse(
      readFileSync(join(getAgentDir(), "candyman.json"), "utf8"),
    );
  } catch {
    return {};
  }
}

function stripFrontmatter(content: string): string {
  return content
    .replace(
      /^---[^\S\r\n]*\r?\n[\s\S]*?\r?\n---[^\S\r\n]*(?:\r?\n|$)/,
      "",
    )
    .trim();
}

function loadRules(): string {
  let content: string;

  try {
    content = readFileSync(SKILL_PATH, "utf8");
  } catch (error) {
    const reason = error instanceof Error ? error.message : String(error);
    throw new Error(
      `Unable to load candyman rules from ${SKILL_PATH}: ${reason}`,
    );
  }

  const rules = stripFrontmatter(content);
  if (!rules) {
    throw new Error(`The candyman rules file is empty: ${SKILL_PATH}`);
  }

  return rules;
}

async function getSavedState(ctx: ExtensionContext): Promise<string | undefined> {
  const branch = await ctx.sessionManager.getBranch();
  const last = branch.findLast(entry => entry.type === "custom" && entry.customType === STATE_ENTRY_TYPE);
  if (last?.type === "custom") return (last.data as { selection: string }).selection;
}

function loadGuide() {
  const guide = loadRules();
  const common = guide.split("## Session controls", 1)[0];
  const modes = new Map<string, string>();
  for (const [, name, file] of guide.matchAll(/\[([a-z]+)\]\((references\/\1\.md)\)/g)) {
    modes.set(name, join(dirname(SKILL_PATH), file));
  }
  return { common, modes };
}

export default function candymanExtension(pi: ExtensionAPI) {
  let { common, modes } = loadGuide();

  function readMode(name: string): string {
    const file = modes.get(name);
    if (!file) throw new Error(`Unknown Candyman mode: ${name}`);
    return readFileSync(file, "utf8").trim();
  }
  const alwaysOnFlag = join(getAgentDir(), ".candyman-always");
  const config = loadConfig();
  let selection = "";

  const updateStatus = (ctx: ExtensionContext): void => {
    if (!selection || config.hideStatus) {
      ctx.ui.setStatus(STATUS_KEY, undefined);
      return;
    }

    // ctx.ui.theme is undefined outside interactive mode (RPC/print web-ui
    // path) — fall back to plain text so session_start never throws.
    const theme = ctx.ui.theme as unknown as { fg?: (c: string, t: string) => string } | undefined;
    const dot = theme?.fg?.("success", "●") ?? "●";
    const label = theme?.fg?.("accent", `CANDYMAN ON: ${selection}`) ?? `CANDYMAN ON: ${selection}`;
    ctx.ui.setStatus(STATUS_KEY, `${dot} ${label}`);
  };

  /**
   * Keep the conversation in sync with the current mode, the way the Claude Code
   * SessionStart hook does: inject the ruleset once, never per request.
   *
   * Only the newest marker in the model's context counts. A later "disabled"
   * notice cancels an earlier ruleset, compaction can drop it, and an update can
   * change the rules text, so anything but an identical ruleset is reinjected.
   */
  const syncContext = async (ctx: ExtensionContext, next = selection): Promise<void> => {
    const newest = newestMarker(
      await contextMessages(ctx.sessionManager),
      RULES_MESSAGE_TYPE,
      DISABLED_MESSAGE_TYPE,
    );
    const active = newest?.customType === RULES_MESSAGE_TYPE;

    if (next) {
      const rules = next.split(" ").map(readMode).join("\n\n");
      const content = `CANDYMAN MODE ACTIVE: ${next}. Replace any previous selection.\n\n${common}${rules}`;
      if (!active || newest.content !== content) {
        pi.sendMessage(
          { customType: RULES_MESSAGE_TYPE, content, display: false },
          { triggerTurn: false },
        );
      }
      return;
    }

    if (active) {
      pi.sendMessage(
        {
          customType: DISABLED_MESSAGE_TYPE,
          content: DISABLED_NOTICE,
          display: false,
        },
        { triggerTurn: false },
      );
    }
  };

  const restoreState = async (ctx: ExtensionContext): Promise<void> => {
    ({ common, modes } = loadGuide());
    const savedState = await getSavedState(ctx);
    const enabledByDefault =
      pi.getFlag("candyman") === true ||
      config.alwaysOn === true ||
      existsSync(alwaysOnFlag);

    selection = savedState ?? (enabledByDefault ? DEFAULT_MODE : "");
    const current = selection.split(" ").filter(name => modes.has(name)).join(" ");
    await syncContext(ctx, current);
    if (current !== selection) {
      await pi.appendEntry(STATE_ENTRY_TYPE, { selection: current });
      selection = current;
    }
    updateStatus(ctx);
  };

  const select = async (args: string, ctx: ExtensionContext): Promise<void> => {
    const command = args.trim().toLowerCase();
    if (command !== "status") {
      const names = [...new Set(command.split(/\s+/))];
      const next = command === "off" || command === "stop" ? ""
        : !command || command === "on" ? DEFAULT_MODE : names.join(" ");
      if (next && next.split(" ").some(name => !modes.has(name))) {
        ctx.ui.notify("Choose modes: " + [...modes.keys()].join(", "), "warning");
        return;
      }
      await syncContext(ctx, next);
      if (next !== selection || (await getSavedState(ctx)) === undefined) {
        await pi.appendEntry(STATE_ENTRY_TYPE, { selection: next });
        selection = next;
        updateStatus(ctx);
      }
    }
    ctx.ui.notify("Candyman: " + (selection || "off"), "info");
  };

  pi.registerFlag("candyman", {
    description: "Start Candyman with mushrooms enabled",
    type: "boolean",
    default: false,
  });

  pi.registerCommand("candyman", {
    description: "Select one or more thinking modes for the session, or use status/off",
    handler: select,
  });

  pi.on("input", async (event, ctx) => {
    const input = event.text.trim().toLowerCase();
    const alias = input.match(/^\/skill:candyman(?:\s+(.*))?$/);
    if (alias) {
      await select(alias[1] ?? "", ctx);
      return { action: "handled" };
    }
    if (selection && STOP_PHRASES.has(input)) {
      await select("off", ctx);
      return { action: "handled" };
    }
    return { action: "continue" };
  });

  pi.on("session_start", async (_event, ctx) => {
    await restoreState(ctx);
  });
  // OMP emits session_switch instead of session_start for /new, /resume and
  // /fork. Pi never emits it, and Pi's types do not declare it.
  for (const event of ["session_switch", "session_branch"] as const) {
    (pi as unknown as OmpSessionSwitchAPI).on(event, (_event, ctx) => restoreState(ctx));
  }
  pi.on("session_tree", async (_event, ctx) => {
    await restoreState(ctx);
  });
  pi.on("session_compact", async (_event, ctx) => {
    await syncContext(ctx);
  });
  // Switching or turning off leaves older markers in the session; the model
  // should only see the newest one. Session history itself stays untouched.
  pi.on("context", event => {
    const messages = withoutSupersededMarkers(
      event.messages,
      RULES_MESSAGE_TYPE,
      DISABLED_MESSAGE_TYPE,
    );
    if (messages !== event.messages) return { messages };
  });
}
