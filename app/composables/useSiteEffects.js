export function useSiteEffects() {
  let controller
  onMounted(() => {
    controller = new AbortController()
    initializePage(controller.signal)
  })
  onBeforeUnmount(() => controller?.abort())
}

function initializePage(signal) {
  // Current static hosting never sends visitors' personal data to third parties.
  // Once the same-origin Go API is deployed and explicitly enabled, switch to AJAX.
  const projectForm = document.querySelector('#project-form');
  const contactFeedback = document.querySelector('#contact-feedback');
  const contactConsent = document.querySelector('#contact-consent');
  const contactIntro = document.querySelector('.contact-form-intro');
  const contactPrivacy = document.querySelector('#contact-privacy');
  const contactSubmitLabel = document.querySelector('.contact-submit-label');
  let contactAPIReady = false;

  const initializeContact = async () => {
    if (!projectForm) return;
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 1700);
    try {
      const response = await fetch('/api/health', { cache: 'no-store', signal: controller.signal });
      if (!response.ok) return;
      const health = await response.json();
      if (health.service !== 'lyaskovsky-contact' || health.ready !== true) return;

      contactAPIReady = true;
      contactConsent.hidden = false;
      contactConsent.querySelector('input[type="checkbox"]').required = true;
      contactIntro.textContent = 'Опишите задачу - ответим на указанную почту.';
      contactPrivacy.textContent = 'Заявка будет отправлена напрямую на наш сервер в РФ.';
      contactSubmitLabel.textContent = 'Отправить заявку';
    } catch (_) {
      // The safe mailto flow stays available on static hosting or network failure.
    } finally {
      window.clearTimeout(timeout);
    }
  };
  initializeContact();

  projectForm?.addEventListener('submit', async event => {
    event.preventDefault();
    if (!projectForm.reportValidity()) return;

    const submitButton = projectForm.querySelector('button[type="submit"]');
    const formData = new FormData(projectForm);
    if (formData.get('website')) return;
    const name = String(formData.get('name') || '').trim();
    const email = String(formData.get('email') || '').trim();
    const message = String(formData.get('message') || '').trim();

    if (!contactAPIReady) {
      const subject = encodeURIComponent('Заявка с сайта LYASKOVSKY');
      const body = encodeURIComponent(`Имя: ${name}\nEmail: ${email}\n\nЗадача:\n${message}`);
      contactFeedback.classList.remove('is-error');
      contactFeedback.textContent = 'Откройте почтовую программу и нажмите «Отправить». Если она не открылась, напишите на lae345@mail.ru.';
      window.location.href = `mailto:lae345@mail.ru?subject=${subject}&body=${body}`;
      return;
    }

    submitButton.disabled = true;
    submitButton.setAttribute('aria-busy', 'true');
    contactFeedback.classList.remove('is-error');
    contactFeedback.textContent = 'Отправляем заявку…';

    try {
      const response = await fetch('/api/contact', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify({
          name, email, message,
          website: String(formData.get('website') || ''),
          consent: formData.get('consent') === 'on'
        })
      });
      const result = await response.json();
      if (!response.ok || result.accepted !== true) throw new Error('Contact API rejected request');

      projectForm.reset();
      contactFeedback.textContent = 'Спасибо! Заявка принята. Мы ответим вам по почте.';
    } catch (error) {
      contactFeedback.classList.add('is-error');
      contactFeedback.textContent = 'Сейчас форма недоступна. Напишите нам на lae345@mail.ru или в Telegram.';
    } finally {
      submitButton.disabled = false;
      submitButton.removeAttribute('aria-busy');
    }
  }, { signal });

  // Progressive motion: every section remains readable with JavaScript disabled.
  // Animations are played only after a visitor reaches a section and never hide content persistently.
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const progressBar = document.querySelector('.scroll-progress');
  const header = document.querySelector('.site-header');
  const primaryLinks = [...document.querySelectorAll('.desktop-nav a')];
  const anchoredSections = [...document.querySelectorAll('main > section[id]')];

  let scrollQueued = false;
  const updateScrollState = () => {
    const maxScroll = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
    progressBar?.style.setProperty('transform', `scaleX(${Math.min(1, Math.max(0, window.scrollY / maxScroll))})`);
    header?.classList.toggle('is-scrolled', window.scrollY > 12);

    const marker = Math.min(window.innerHeight * .42, 310);
    const activeSection = anchoredSections.reduce(
      (active, section) => section.getBoundingClientRect().top <= marker ? section.id : active,
      ''
    );
    primaryLinks.forEach(link => {
      if (link.getAttribute('href') === `#${activeSection}`) {
        link.setAttribute('aria-current', 'location');
      } else {
        link.removeAttribute('aria-current');
      }
    });
    scrollQueued = false;
  };

  const scheduleScrollUpdate = () => {
    if (!scrollQueued) {
      scrollQueued = true;
      window.requestAnimationFrame(updateScrollState);
    }
  };

  window.addEventListener('scroll', scheduleScrollUpdate, { passive: true, signal });
  window.addEventListener('resize', scheduleScrollUpdate, { passive: true, signal });
  window.addEventListener('load', updateScrollState, { once: true, signal });
  updateScrollState();

  const activeMotion = new Set();
  const stopMotion = () => {
    for (const animation of activeMotion) animation.cancel();
    activeMotion.clear();
  };
  reducedMotion.addEventListener?.('change', event => {
    if (event.matches) stopMotion();
  }, { signal });

  if ('IntersectionObserver' in window && !reducedMotion.matches) {
    const targets = [];
    const addTargets = (selector, stagger = 0, offset = 0) => {
      document.querySelectorAll(selector).forEach((element, index) => {
        targets.push({ element, delay: offset + index * stagger });
      });
    };

    addTargets('.section-heading h2');
    addTargets('.section-heading > p', 0, 100);
    addTargets('.service-line', 75);
    addTargets('.solution-item', 90, 50);
    addTargets('.solution-action', 0, 100);
    addTargets('.approach-copy h2');
    addTargets('.approach-copy > p', 0, 80);
    addTargets('.approach-points li', 90, 85);
    addTargets('.approach-model', 0, 115);
    addTargets('.about h2');
    addTargets('.about-statement', 0, 75);
    addTargets('.about-description', 0, 130);
    addTargets('.team-person picture', 85, 100);
    addTargets('.subcontract-label');
    addTargets('.subcontract-copy h2', 0, 60);
    addTargets('.subcontract-lead', 0, 100);
    addTargets('.subcontract-copy .btn', 0, 145);
    addTargets('.subcontract-points li', 80, 65);
    addTargets('.subcontract-terms', 0, 145);
    addTargets('.contact-copy h2');
    addTargets('.contact-copy > p', 0, 95);
    addTargets('.contact-action', 0, 150);

    const delays = new Map(targets.map(({ element, delay }) => [element, delay]));
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        observer.unobserve(entry.target);
        if (reducedMotion.matches) continue;

        const rawDelay = delays.get(entry.target) || 0;
        const delay = window.innerWidth < 650 ? Math.min(rawDelay, 160) : Math.min(rawDelay, 280);
        const animation = entry.target.animate(
          [
            { opacity: .64, transform: 'translate3d(0, 18px, 0)' },
            { opacity: 1, transform: 'translate3d(0, 0, 0)' }
          ],
          {
            duration: 680,
            delay,
            easing: 'cubic-bezier(.22, 1, .36, 1)',
            fill: 'backwards'
          }
        );
        activeMotion.add(animation);
        animation.finished.then(() => activeMotion.delete(animation)).catch(() => activeMotion.delete(animation));
      }
    }, { threshold: .1, rootMargin: '0px 0px -7% 0px' });

    signal.addEventListener('abort', () => observer.disconnect(), { once: true });
    targets.forEach(({ element }) => observer.observe(element));
  }

  // The hero object reacts subtly to a mouse, without moving the CTA or copy.
  const hero = document.querySelector('.hero');
  const heroVisual = document.querySelector('.hero-visual');
  if (hero && heroVisual && window.matchMedia('(hover: hover) and (pointer: fine)').matches) {
    let pointerQueued = false;
    let lastPointerEvent = null;
    const updateHeroPointer = () => {
      pointerQueued = false;
      if (!lastPointerEvent || reducedMotion.matches) return;
      const bounds = hero.getBoundingClientRect();
      const x = Math.max(-.5, Math.min(.5, (lastPointerEvent.clientX - bounds.left) / bounds.width - .5));
      const y = Math.max(-.5, Math.min(.5, (lastPointerEvent.clientY - bounds.top) / bounds.height - .5));
      heroVisual.style.setProperty('--pointer-x', `${Math.round(x * 15)}px`);
      heroVisual.style.setProperty('--pointer-y', `${Math.round(y * 10)}px`);
      heroVisual.style.setProperty('--pointer-rx', `${(-y * 2).toFixed(2)}deg`);
      heroVisual.style.setProperty('--pointer-ry', `${(x * 2).toFixed(2)}deg`);
    };
    hero.addEventListener('pointermove', event => {
      lastPointerEvent = event;
      if (!pointerQueued) {
        pointerQueued = true;
        window.requestAnimationFrame(updateHeroPointer);
      }
    }, { passive: true, signal });
    hero.addEventListener('pointerleave', () => {
      lastPointerEvent = null;
      for (const property of ['--pointer-x', '--pointer-y', '--pointer-rx', '--pointer-ry']) {
        heroVisual.style.removeProperty(property);
      }
    }, { signal });
  }
}
