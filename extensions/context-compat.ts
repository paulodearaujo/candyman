export type ContextMessageMarker = Readonly<{
  type?: string;
  role?: string;
  customType?: string;
  content?: unknown;
}>;

type CompatibleSessionManager = {
  buildSessionContext?: () =>
    | { messages: readonly ContextMessageMarker[] }
    | Promise<{ messages: readonly ContextMessageMarker[] }>;
  buildContextEntries?: () =>
    | readonly ContextMessageMarker[]
    | Promise<readonly ContextMessageMarker[]>;
};

export async function contextMessages(
  sessionManager: unknown,
): Promise<readonly ContextMessageMarker[]> {
  // Context inspection is advisory. If a runtime changes its session-manager
  // API or temporarily cannot build context, report "not present" so the
  // caller can safely re-inject the rules instead of breaking session startup.
  if (sessionManager === null || typeof sessionManager !== "object") {
    return [];
  }

  const compatible = sessionManager as CompatibleSessionManager;

  try {
    if (typeof compatible.buildSessionContext === "function") {
      const messages = (await compatible.buildSessionContext()).messages;
      return Array.isArray(messages) ? messages : [];
    }

    if (typeof compatible.buildContextEntries === "function") {
      const entries = await compatible.buildContextEntries();
      return Array.isArray(entries) ? entries : [];
    }
  } catch {
    return [];
  }

  return [];
}

function isMarker(
  message: ContextMessageMarker,
  activeType: string,
  disabledType: string,
): boolean {
  return (
    (message.role === "custom" || message.type === "custom_message") &&
    (message.customType === activeType || message.customType === disabledType)
  );
}

export function newestMarker<T extends ContextMessageMarker>(
  messages: readonly T[],
  activeType: string,
  disabledType: string,
): T | undefined {
  return messages.findLast(message => isMarker(message, activeType, disabledType));
}

/**
 * Drops every rules/disabled marker except the newest, keeping all other
 * messages in order. Returns `messages` itself when nothing is superseded.
 */
export function withoutSupersededMarkers<T extends ContextMessageMarker>(
  messages: T[],
  activeType: string,
  disabledType: string,
): T[] {
  const marks = (message: T) => isMarker(message, activeType, disabledType);
  const newest = messages.findLastIndex(marks);
  if (messages.findIndex(marks) === newest) {
    return messages;
  }
  return messages.filter((message, index) => index === newest || !marks(message));
}
