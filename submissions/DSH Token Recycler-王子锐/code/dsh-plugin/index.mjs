import { createCompressor } from './bridge.mjs'
import { outputConfig, pluginConfig } from './config.mjs'
import { registerEvidence } from './evidence/ledger.mjs'
import { registerReading } from './integration/reading-tool.mjs'
import { registerOutput } from './integration/tool-output.mjs'
import { registerDesktopPet } from './pet/register.mjs'

export const name = 'dsh-token-recycler'
export const inject = ['tools']

export function apply(ctx, config = {}) {
  const { reading, output, evidence, pet, python, store } = pluginConfig(config)
  const compress = createCompressor(python, store)
  const documents = reading.enabled === false ? {} : (reading.documents ?? {})
  const publish = registerDesktopPet(ctx, pet)
  const tracking = registerEvidence(ctx, evidence, documents, python, publish)
  if (reading.enabled !== false) registerReading(ctx, { ...reading, documents }, compress, tracking.sources, publish)
  if (output.enabled !== false) registerOutput(ctx, outputConfig(output), compress, tracking.isForced, publish)
}
