import { createDesktopPet } from './desktop.mjs'
import { createBanterGenerator } from './banter/generator.mjs'
import { createMemeSearch } from './banter/web.mjs'

// A profile owns one local helper for its lifetime. The right-click menu is
// available before the first tool call, including when there is nothing to show.
export function registerDesktopPet(ctx, config) {
  if (config.enabled !== true) return
  if (config.endpoint !== undefined) {
    ctx.logger.warn('dsh-token-recycler: pet.endpoint is retired; remove it to enable the local desktop window')
    return
  }
  let adapter
  const warn = code => ctx.logger.warn('dsh-token-recycler: desktop pet unavailable (' + code + ')')
  ctx.effect(() => {
    try {
      adapter = createDesktopPet(config, { onError: warn, search: createMemeSearch(ctx, config.banter),
        generate: createBanterGenerator(ctx, config.banter) })
    } catch (error) {
      warn(error.message)
    }
    return () => {
      const stopping = adapter?.dispose()
      adapter = undefined
      return stopping
    }
  })
  return event => adapter?.publish(event)
}
