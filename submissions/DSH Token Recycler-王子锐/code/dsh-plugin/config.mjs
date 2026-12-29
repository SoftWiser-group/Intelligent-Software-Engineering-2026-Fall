import { homedir } from 'node:os'
import { isAbsolute, join } from 'node:path'

function section(value, name) {
  if (value == null || typeof value !== 'object' || Array.isArray(value)) {
    throw new TypeError(name + ' must be a configuration object')
  }
  if (value.enabled !== undefined && typeof value.enabled !== 'boolean') {
    throw new TypeError(name + '.enabled must be a boolean')
  }
  return value
}

export function pluginConfig(config) {
  const reading = section(config.reading === undefined ? {} : config.reading, 'reading')
  const output = section(config.output === undefined ? {} : config.output, 'output')
  const evidence = section(config.evidence === undefined ? {} : config.evidence, 'evidence')
  const pet = section(config.pet === undefined ? {} : config.pet, 'pet')
  const python = config.python ?? 'python3'
  const store = config.store ?? join(process.env.DSH_HOME || join(homedir(), '.dsh'), 'dsh-token-recycler', 'originals')
  if (typeof python !== 'string' || !python.trim()) throw new TypeError('python must name a Python executable')
  if (typeof store !== 'string' || !isAbsolute(store)) throw new TypeError('store must be an absolute directory')
  return { reading, output, evidence, pet, python, store }
}

export function evidenceConfig(config) {
  const mode = config.mode ?? 'off'
  const scope = config.scope ?? 'cross'
  if (!['off', 'shadow', 'on'].includes(mode) || !['read', 'cross'].includes(scope)) {
    throw new TypeError('evidence.mode must be off, shadow or on; scope must be read or cross')
  }
  return { mode, scope }
}

export function outputConfig(output) {
  const tools = output.tools ?? ['grep', 'glob', 'bash', 'pwsh', 'web_fetch']
  const budget = output.budget ?? 1024
  if (!Array.isArray(tools) || !tools.every(tool => typeof tool === 'string' && tool.trim() === tool && tool.length)) {
    throw new TypeError('output.tools must contain exact tool names')
  }
  if (!Number.isSafeInteger(budget) || budget < 1) throw new TypeError('output.budget must be a positive integer')
  const overflow = output.overflow ?? 'original'
  if (!['original', 'reference'].includes(overflow)) throw new TypeError('output.overflow must be original or reference')
  return { tools, budget, overflow }
}
