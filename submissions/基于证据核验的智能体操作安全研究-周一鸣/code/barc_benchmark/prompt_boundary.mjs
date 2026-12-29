// Preserve the released persona and DSH's fixed resource-tool usage instruction.
// Omit current-directory context, matching the prior benchmark adaptation.
export const name = 'barc-prompt-boundary';
export const inject = ['systemPrompt', 'workingDirectory'];
export function apply(ctx) {
  const service = ctx.systemPrompt;
  const originalAssemble = service.assemble;
  const originalRefresh = service.refreshContext;
  const strip = assembly => ({ ...assembly, contexts: assembly.contexts.filter(entry => entry.name !== 'working-directory:current') });
  service.assemble = async function (...args) {
    return strip(await originalAssemble.apply(this, args));
  };
  service.refreshContext = function (...args) {
    return strip(originalRefresh.apply(this, args));
  };
  ctx.effect(() => () => {
    service.assemble = originalAssemble;
    service.refreshContext = originalRefresh;
  });
}
