const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

// ---------------------------------------------------------------
// Back-to-top button
// Visibility is driven by the `hidden` attribute so the button is
// also removed from the accessibility tree while off-screen.
// ---------------------------------------------------------------
export const setupGoToTop = () => {
    const button = document.getElementById('totop');
    if (!button) return;

    let ticking = false;
    const update = () => {
        ticking = false;
        button.hidden = window.scrollY <= 300;
    };
    window.addEventListener(
        'scroll',
        () => {
            if (!ticking) {
                ticking = true;
                requestAnimationFrame(update);
            }
        },
        { passive: true }
    );
    update();

    button.addEventListener('click', () => {
        window.scrollTo({
            top: 0,
            behavior: prefersReducedMotion.matches ? 'auto' : 'smooth',
        });
        // Return keyboard focus to the top of the document
        const skipTarget = document.getElementById('main-content') || document.body;
        skipTarget.focus({ preventScroll: true });
    });
};
