import RetrievalV2 from './v2.mjs'
import { loadSpill } from './core.mjs'
import { indexV3 } from './index-v3.mjs'

// Exactly the v2 bridge and tools; override only the optional index text.
export default class ActionableIndex extends RetrievalV2 {
  async hint(owner, reference, name = 'output') {
    const index = this.indexed ? indexV3(await loadSpill({ ...owner, reference })) : ''
    return `Saved full ${name}: dsh-spill://${reference}.${index} Both tools accept the ID or full URI as reference. Use spill_search(reference="${reference}", query="...") to search the complete output, or spill_read(reference="${reference}", offset=0, limit=600) with the desired character offset. Tools report physical line numbers. Complete search reports all-match counts; if the evidence answers the question, respond without unrelated follow-up searches.`
  }
}
