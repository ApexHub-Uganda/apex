(() => {
  const root = document.documentElement;
  const menuButton = document.querySelector('.nav-toggle');
  const siteHeader = document.querySelector('.site-header');
  const navigation = document.querySelector('#privacy-navigation');
  const year = String(new Date().getFullYear());

  document.querySelectorAll('[data-current-year]').forEach((element) => {
    element.textContent = year;
  });

  if (menuButton && siteHeader && navigation) {
    const setMenuOpen = (open) => {
      menuButton.setAttribute('aria-expanded', String(open));
      menuButton.setAttribute('aria-label', open ? 'Close privacy menu' : 'Open privacy menu');
      siteHeader.classList.toggle('is-menu-open', open);
    };

    menuButton.addEventListener('click', () => {
      setMenuOpen(menuButton.getAttribute('aria-expanded') !== 'true');
    });
    navigation.addEventListener('click', (event) => {
      if (event.target.closest('a')) setMenuOpen(false);
    });
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && menuButton.getAttribute('aria-expanded') === 'true') {
        setMenuOpen(false);
        menuButton.focus();
      }
    });
    document.addEventListener('click', (event) => {
      if (!siteHeader.contains(event.target)) setMenuOpen(false);
    });
    window.addEventListener('resize', () => {
      if (window.matchMedia('(min-width: 1101px)').matches) setMenuOpen(false);
    });
  }

  const homeLink = document.querySelector('[data-app-home]');
  if (homeLink && document.referrer) {
    try {
      const referrer = new URL(document.referrer);
      const currentDirectory = new URL('.', window.location.href).pathname;
      if (referrer.origin !== window.location.origin || referrer.pathname !== currentDirectory) {
        homeLink.href = `${referrer.origin}/`;
      }
    } catch {
      // Keep the relative homepage fallback when the referrer is unavailable.
    }
  }

  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const elements = document.querySelectorAll(
    '.hero .container, .content, .side-card, .policy-card, .site-footer',
  );

  if (reduceMotion || !('IntersectionObserver' in window)) {
    elements.forEach((element) => element.classList.add('is-visible'));
    return;
  }

  root.classList.add('has-reveal-motion');
  const observer = new IntersectionObserver((entries, activeObserver) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      entry.target.classList.add('is-visible');
      activeObserver.unobserve(entry.target);
    });
  }, { threshold: 0.08, rootMargin: '0px 0px -24px 0px' });

  elements.forEach((element, index) => {
    element.classList.add('reveal-item');
    if (element.matches('.policy-card')) {
      element.classList.add(`reveal-delay-${(index % 3) + 1}`);
    }
    observer.observe(element);
  });
})();
