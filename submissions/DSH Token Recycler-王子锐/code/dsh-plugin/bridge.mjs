import { execFile } from 'node:child_process'
import { createHash } from 'node:crypto'

const MAX_INPUT = 16 * 1024 * 1024
const MAX_ARGUMENTS = 64 * 1024

function run(python, args, input, signal) {
  signal?.throwIfAborted()
  if (args.reduce((size, arg) => size + Buffer.byteLength(arg) + 1, 0) > MAX_ARGUMENTS) {
    throw new Error('Compression arguments exceed 64 KiB')
  }
  const env = Object.fromEntries(['PATH', 'HOME', 'TMPDIR', 'TEMP', 'TMP', 'SYSTEMROOT', 'SystemRoot']
    .filter(key => process.env[key] !== undefined).map(key => [key, process.env[key]]))
  return new Promise((resolve, reject) => {
    const child = execFile(python, ['-I', '-B', '-X', 'utf8', '-m', 'dsh_token_recycler', ...args], {
      encoding: 'utf8', env, signal, timeout: 120_000, killSignal: 'SIGKILL', maxBuffer: MAX_INPUT,
    }, (error, stdout, stderr) => {
      if (!error) return resolve({ stdout, stderr })
      if (signal?.aborted) return reject(signal.reason)
      const reason = error.killed ? 'timeout or output limit' : String(error.code ?? 'launch failure')
      reject(new Error('Python compression failed (' + reason + '). Check the configured interpreter and package.'))
    })
    child.stdin.on('error', error => {
      if (error.code !== 'EPIPE') reject(new Error('Could not send input to the Python compressor'))
    })
    child.stdin.end(input, 'utf8')
  })
}

export function createCompressor(python, store) {
  return async (args, input, signal) => {
    if (Buffer.byteLength(typeof input === 'string' ? input : input.text) > MAX_INPUT) throw new Error('Compression input exceeds 16 MiB')
    const { stdout, stderr } = await run(python, [...args, '--store', store],
      typeof input === 'string' ? input : JSON.stringify(input), signal)
    const receipt = JSON.parse(stderr)
    if (!/^[a-f0-9]{64}$/.test(receipt.source_id) || !Number.isSafeInteger(receipt.input_tokens)) {
      throw new Error('Invalid receipt from the Python compressor')
    }
    return { text: stdout, receipt }
  }
}

// Cache only lengths keyed by content digest. Count all candidate ranges in one batch.
export function createEvidenceCounter(python) {
  const cache = new Map()
  const count = async (text, signal) => (await count.many([text], signal))[0]
  count.many = async (strings, signal) => {
    signal?.throwIfAborted()
    const keys = strings.map(s => createHash('sha256').update(s).digest('hex'))
    const values = new Map(keys.map(key => [key, cache.get(key)]))
    const pending = new Map()
    keys.forEach((key, i) => { if (values.get(key) === undefined) pending.set(key, strings[i]) })
    if (pending.size) {
      const input = JSON.stringify([...pending.values()])
      if (Buffer.byteLength(input) > MAX_INPUT) throw new Error('Evidence count exceeds input limit')
      const { stdout } = await run(python, ['count-views'], input, signal)
      const counts = JSON.parse(stdout)
      if (!Array.isArray(counts) || counts.length !== pending.size || counts.some(n => !Number.isSafeInteger(n) || n < 0)) {
        throw new Error('Invalid evidence token counts')
      }
      let i = 0
      for (const key of pending.keys()) {
        values.set(key, counts[i])
        cache.set(key, counts[i++])
        if (cache.size > 4096) cache.delete(cache.keys().next().value)
      }
    }
    return keys.map(key => values.get(key))
  }
  return count
}
