import {
  contextMessages,
  newestMarker,
  withoutSupersededMarkers,
  type ContextMessageMarker,
} from "../extensions/context-compat";

const ACTIVE = "candyman-rules";
const DISABLED = "candyman-disabled";

function assert(condition: unknown, message: string): asserts condition {
  if (!condition) {
    throw new Error(message);
  }
}

function frozen(messages: ContextMessageMarker[]): ContextMessageMarker[] {
  messages.forEach(message => Object.freeze(message));
  Object.freeze(messages);
  return messages;
}

function sameItems(
  actual: readonly ContextMessageMarker[],
  expected: readonly ContextMessageMarker[],
): boolean {
  return (
    actual.length === expected.length &&
    actual.every((message, index) => message === expected[index])
  );
}

async function main(): Promise<void> {
  const ompMessages = [{ role: "custom", customType: ACTIVE }];
  const ompManager = {
    buildSessionContext: () => ({ messages: ompMessages }),
    buildContextEntries: () => {
      throw new Error("Pi fallback must not run when OMP API is available");
    },
  };
  assert(
    (await contextMessages(ompManager)) === ompMessages,
    "OMP session-context messages were not returned",
  );

  const piEntries = [{ type: "custom_message", customType: ACTIVE }];
  assert(
    (await contextMessages({ buildContextEntries: () => piEntries })) ===
      piEntries,
    "Pi context entries were not returned",
  );

  // Newer OMP keeps session bodies on disk, so these reads return Promises.
  assert(
    (await contextMessages({
      buildSessionContext: async () => ({ messages: ompMessages }),
    })) === ompMessages,
    "Promised OMP session-context messages were not returned",
  );

  assert(
    (await contextMessages({
      buildContextEntries: async () => piEntries,
    })) === piEntries,
    "Promised Pi context entries were not returned",
  );

  assert(
    (await contextMessages({})).length === 0,
    "Unsupported session managers must fail open",
  );

  assert(
    (
      await contextMessages({
        buildSessionContext: () => {
          throw new Error("temporary context failure");
        },
      })
    ).length === 0,
    "Context failures must fail open",
  );

  assert(
    (
      await contextMessages({
        buildSessionContext: async () => {
          throw new Error("temporary async context failure");
        },
      })
    ).length === 0,
    "Rejected context reads must fail open",
  );

  const rulesV1 = { role: "custom", customType: ACTIVE, content: "v1" };
  const rulesV2 = { role: "custom", customType: ACTIVE, content: "v2" };
  const off = { role: "custom", customType: DISABLED, content: "off" };
  const user = { role: "user", content: "hi" };
  const assistant = { role: "assistant", content: "hello" };

  assert(
    newestMarker([rulesV1, off, rulesV2, user], ACTIVE, DISABLED) === rulesV2,
    "OMP marker ordering was not preserved",
  );

  assert(
    newestMarker(
      [
        { type: "custom_message", customType: ACTIVE },
        { type: "custom_message", customType: DISABLED },
      ],
      ACTIVE,
      DISABLED,
    )?.customType === DISABLED,
    "Pi marker ordering was not preserved",
  );

  assert(
    newestMarker(
      [
        { role: "user", customType: ACTIVE },
        { type: "message", customType: ACTIVE },
      ],
      ACTIVE,
      DISABLED,
    ) === undefined,
    "Ordinary messages must not count as markers",
  );

  // Restore compares this content with freshly generated rules, so stale rules
  // persisted before an update must reach the caller intact from both runtimes.
  assert(
    newestMarker(
      await contextMessages({
        buildSessionContext: async () => ({ messages: [rulesV1, user] }),
      }),
      ACTIVE,
      DISABLED,
    )?.content === "v1",
    "Stale OMP rules content was not surfaced",
  );

  assert(
    newestMarker(
      await contextMessages({
        buildContextEntries: async () => [
          { type: "custom_message", customType: ACTIVE, content: "v1" },
        ],
      }),
      ACTIVE,
      DISABLED,
    )?.content === "v1",
    "Stale Pi rules content was not surfaced",
  );

  const switched = frozen([user, rulesV1, assistant, rulesV2, user]);
  assert(
    sameItems(withoutSupersededMarkers(switched, ACTIVE, DISABLED), [
      user,
      assistant,
      rulesV2,
      user,
    ]),
    "Switching must leave only the newest ruleset in context",
  );

  const turnedOff = frozen([rulesV1, user, off, assistant]);
  assert(
    sameItems(withoutSupersededMarkers(turnedOff, ACTIVE, DISABLED), [
      user,
      off,
      assistant,
    ]),
    "Turning off must keep only the newest off notice",
  );

  const reactivated = frozen([rulesV1, user, off, assistant, rulesV2]);
  assert(
    sameItems(withoutSupersededMarkers(reactivated, ACTIVE, DISABLED), [
      user,
      assistant,
      rulesV2,
    ]),
    "Reactivation must drop the earlier ruleset and off notice",
  );

  const userLookalike = { role: "user", customType: ACTIVE, content: "v0" };
  const entryLookalike = { type: "message", customType: DISABLED };
  const otherPlugin = { role: "custom", customType: "other", content: "x" };
  const piRules = { type: "custom_message", customType: ACTIVE, content: "v1" };
  const mixed = frozen([
    userLookalike,
    piRules,
    otherPlugin,
    entryLookalike,
    rulesV2,
  ]);
  assert(
    sameItems(withoutSupersededMarkers(mixed, ACTIVE, DISABLED), [
      userLookalike,
      otherPlugin,
      entryLookalike,
      rulesV2,
    ]),
    "Only Candyman custom markers may be removed",
  );

  // Frozen inputs make any in-place edit throw, so passing proves the session
  // history handed to the hook is never mutated.
  assert(
    sameItems(switched, [user, rulesV1, assistant, rulesV2, user]),
    "Context input must not be mutated",
  );

  for (const current of [
    frozen([user, rulesV1, assistant]),
    frozen([user, userLookalike, otherPlugin]),
  ]) {
    assert(
      withoutSupersededMarkers(current, ACTIVE, DISABLED) === current,
      "Context without superseded markers must not be copied",
    );
  }

  console.log("Pi/OMP context compatibility checks passed");
}

main().catch((error: unknown) => {
  throw error;
});
