// Offline lines for receipts and for clicks without a usable web result.
const lines = {
  meme: ['今天也在摸鱼，毕竟是本职工作。', '说好早睡，我只是把时区换到了海底。', '海里的冷笑话，讲完就能保鲜。'],
  idle: ['鱼在等第一份阅读回执。', '今天的账本还是空白页。'],
  reading: ['重点捞上来了，剩下的留在海里。', '这页我替你嚼过了。'],
  growth: ['这份太短，盒子比点心还重。', '包装也占地方，这笔我记上了。'],
  even: ['不多不少，鱼秤正好平了。', '这回收支刚好打平。'],
  unknown: ['段落挑好了，这笔先不算鱼粮。', '有选段，等得到数字再算账。'],
  output: ['日志沥过水了，可以上桌。', '这份工具大餐，装成便当了。'],
  evidence: ['这几行见过，翻回上一页就好。', '老熟鱼了，留个路标就够。'],
  fallback: ['这口不能省，原盘端上来。', '这回让原文自己说话。'],
}

export function createLocalLines() {
  const next = new Map()
  return fact => {
    let kind = fact?.kind ?? 'idle'
    if (kind === 'reading') {
      if (fact.inputTokens === undefined || fact.outputTokens === undefined) kind = 'unknown'
      else if (fact.inputTokens < fact.outputTokens) kind = 'growth'
      else if (fact.inputTokens === fact.outputTokens) kind = 'even'
    }
    const choices = lines[kind] ?? lines.idle
    const index = next.get(kind) ?? 0
    next.set(kind, (index + 1) % choices.length)
    return choices[index]
  }
}
