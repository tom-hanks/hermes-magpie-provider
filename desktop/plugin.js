import { MODEL_MENU_ROW_AREA } from '@hermes/plugin-sdk'

const REFRESH_MS = 15000

function prefixOf(model) {
  const id = String(model || '')
  const slash = id.indexOf('/')
  return slash > 0 ? id.slice(0, slash) : ''
}

export default {
  id: 'magpie-provider',
  name: 'Magpie Provider',

  register(ctx) {
    let exact = {}
    let known = new Set()
    let signature = ''
    let dispose = null

    const decorate = ({ model }) => {
      const id = String(model || '')
      const prefix = prefixOf(id)
      if (!prefix) return null

      // Routing rows (group/..., auto/...) get an exact entry too — Magpie
      // labels them "routing group", so the group an agent is assigned to
      // never disappears from the menu.
      if (exact[id]) return { badge: exact[id] }
      if (!known.has(prefix)) return null
      return { badge: exact[prefix] || prefix }
    }

    const publish = (nextExact, nextKnown) => {
      const nextSignature =
        [...nextKnown].sort().join('\n') +
        '\u0000' +
        Object.keys(nextExact).sort().map((key) => `${key}=${nextExact[key]}`).join('\n')
      if (nextSignature === signature) return

      signature = nextSignature
      exact = nextExact
      known = nextKnown
      dispose?.()
      dispose = ctx.register({
        area: MODEL_MENU_ROW_AREA,
        id: 'provider-badge',
        data: { decorate }
      })
    }

    const refresh = async () => {
      try {
        const catalog = await ctx.rest('/catalog')
        const nextExact = {}
        const nextKnown = new Set()

        for (const provider of catalog?.providers || []) {
          if (!provider?.id) continue
          nextKnown.add(provider.id)
          nextExact[provider.id] = provider.label || provider.id
        }

        for (const [model, label] of Object.entries(catalog?.models || {})) {
          if (typeof label === 'string' && label) nextExact[model] = label
        }

        publish(nextExact, nextKnown)
      } catch {
        // The backend half may be off, or the gateway may be restarting.
        // Keep the last good map and try again on the next tick.
      }
    }

    publish({}, new Set())
    refresh()
    ctx.setInterval(refresh, REFRESH_MS)
    ctx.onDispose(() => dispose?.())
  }
}
