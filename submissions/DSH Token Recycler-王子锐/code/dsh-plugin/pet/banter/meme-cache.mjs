// Keep only unused, short public search results. The host owns one cache per pet.
const lifetime = 6 * 60 * 60 * 1000
const cooldown = 60 * 1000
const normalize = text => text.normalize('NFKC').toLowerCase().replace(/[\s\p{P}]+/gu, '')

export function createMemeCache(now) {
  let entries = [], nextSearch = 0
  const seen = new Map()

  function prune() {
    const time = now()
    entries = entries.filter(entry => entry.until > time)
    for (const [key, until] of seen) if (until <= time) seen.delete(key)
  }

  function add(articles) {
    prune()
    for (const article of articles.slice(0, 3)) {
      const keys = [article.url, normalize(article.title), normalize(article.excerpt)].filter(Boolean)
      if (keys.some(key => seen.has(key))) continue
      const until = now() + lifetime
      for (const key of keys) seen.set(key, until)
      entries.push({ article, until })
    }
    while (seen.size > 300) seen.delete(seen.keys().next().value)
  }

  return {
    add,
    peek() { prune(); return entries[0]?.article },
    use(article) { entries = entries.filter(entry => entry.article !== article) },
    maySearch() { return now() >= nextSearch },
    searched() { nextSearch = now() + cooldown },
  }
}
