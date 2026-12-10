export function useSiteEffects(main) {
  let cleanup
  onBeforeUnmount(() => cleanup?.())

  onMounted(() => {
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)')
    if (reducedMotion.matches || !main.value) return

    const listeners = new AbortController()
    const { signal } = listeners
    const motion = getComputedStyle(main.value)
    const duration = parseFloat(motion.getPropertyValue('--reveal-duration'))
    const easing = motion.getPropertyValue('--ease').trim()
    const animations = new Set()
    const track = animation => {
      animations.add(animation)
      const remove = () => animations.delete(animation)
      animation.finished.then(remove, remove)
    }
    const hero = main.value.querySelector('.hero')
    const artwork = hero?.querySelector('[data-parallax]')

    const resetArt = () => {
      artwork?.style.removeProperty('--parallax-x')
      artwork?.style.removeProperty('--parallax-y')
    }
    const stopMotion = () => {
      animations.forEach(animation => animation.cancel())
      animations.clear()
      resetArt()
    }

    reducedMotion.addEventListener('change', event => {
      if (event.matches) stopMotion()
    }, { signal })

    if ('IntersectionObserver' in window) {
      const observer = new IntersectionObserver(entries => {
        for (const { target, isIntersecting } of entries) {
          if (!isIntersecting) continue
          observer.unobserve(target)
          if (reducedMotion.matches) continue

          const row = target.matches('.service-list > li')
          const index = row ? Array.from(target.parentElement.children).indexOf(target) : 0
          track(target.animate(
            [{ opacity: .76, translate: '0 12px' }, { opacity: 1, translate: '0 0' }],
            { duration, delay: index * 55, easing }
          ))

          if (target.matches('.approach-visual') && window.matchMedia('(min-width: 981px)').matches) {
            track(target.querySelector('picture').animate(
              [{ translate: '0 0' }, { translate: '0 -7px' }, { translate: '0 0' }],
              { duration: 2800, easing: 'ease-in-out' }
            ))
          }
        }
      }, { threshold: .12 })

      main.value.querySelectorAll('[data-reveal]').forEach(target => observer.observe(target))
      signal.addEventListener('abort', () => observer.disconnect(), { once: true })
    }

    if (artwork && window.matchMedia('(hover: hover) and (pointer: fine)').matches) {
      hero.addEventListener('pointermove', event => {
        if (reducedMotion.matches || event.pointerType !== 'mouse') return
        const rect = hero.getBoundingClientRect()
        artwork.style.setProperty('--parallax-x', `${((event.clientX - rect.left) / rect.width - .5) * 16}px`)
        artwork.style.setProperty('--parallax-y', `${((event.clientY - rect.top) / rect.height - .5) * 12}px`)
      }, { passive: true, signal })
      hero.addEventListener('pointerleave', resetArt, { signal })
    }

    cleanup = () => {
      listeners.abort()
      stopMotion()
    }
  })
}
