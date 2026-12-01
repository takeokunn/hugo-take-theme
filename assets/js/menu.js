// ---------------------------------------------------------------
// Mobile menu (§3.2) - full-screen overlay opened by .menu-toggle
// (aria-expanded / aria-controls). Esc closes, Tab is trapped inside,
// page scroll is locked, and focus returns to the toggle on close.
// Without JS the overlay stays hidden and the nav list is visible.
// ---------------------------------------------------------------
const FOCUSABLE = 'a[href], button:not([disabled]), input, select, textarea, [tabindex]:not([tabindex="-1"])';

export const setupMenu = () => {
    const toggle = document.querySelector('.menu-toggle');
    const menu = document.getElementById(toggle ? toggle.getAttribute('aria-controls') : '');
    if (!toggle || !menu) return;

    const closeButton = menu.querySelector('.mobile-menu__close');
    const isOpen = () => !menu.hidden;

    const setOpen = (open, { restoreFocus = true } = {}) => {
        menu.hidden = !open;
        toggle.setAttribute('aria-expanded', String(open));
        document.body.classList.toggle('menu-is-open', open);
        if (open) {
            (closeButton || menu.querySelector(FOCUSABLE))?.focus();
        } else if (restoreFocus) {
            toggle.focus();
        }
    };

    toggle.addEventListener('click', () => setOpen(!isOpen()));
    closeButton?.addEventListener('click', () => setOpen(false));

    menu.addEventListener('keydown', (event) => {
        if (event.key === 'Escape') {
            event.preventDefault();
            setOpen(false);
            return;
        }
        if (event.key !== 'Tab') return;
        const focusable = [...menu.querySelectorAll(FOCUSABLE)].filter((el) => el.offsetParent !== null);
        if (focusable.length === 0) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (event.shiftKey && document.activeElement === first) {
            event.preventDefault();
            last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
            event.preventDefault();
            first.focus();
        }
    });

    // Following a link closes the overlay. Links that keep this page open
    // (new tab, or an in-page #anchor) return focus to the toggle; for a
    // real navigation the page is about to change, so focus is left alone.
    menu.addEventListener('click', (event) => {
        const link = event.target.closest('a');
        if (!link) return;
        const staysOnPage =
            link.target === '_blank' ||
            (link.hash !== '' && link.origin === location.origin && link.pathname === location.pathname);
        setOpen(false, { restoreFocus: staysOnPage });
    });

    // The overlay only exists below 769px; reset when widening
    window.matchMedia('(min-width: 769px)').addEventListener('change', (event) => {
        if (event.matches && isOpen()) setOpen(false, { restoreFocus: false });
    });
};
