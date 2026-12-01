// ---------------------------------------------------------------
// Post: TOC current section and reading progress (§4.2, §5-3)
// Every [data-toc] (sidebar panel and the <details> below 1100px; one of
// them is not rendered) is updated together. The tracked headings are
// the targets of the links in the TOC, so the TOC levels set by the site
// (markup.tableOfContents) and the script cannot disagree. Links keep the
// browser's default anchor jump.
// ---------------------------------------------------------------
export const setupToc = () => {
    const article = document.querySelector('[data-post]');
    const tocs = [...document.querySelectorAll('[data-toc]')];
    if (!article || tocs.length === 0) return;

    const targets = [];
    tocs.forEach((toc) => {
        toc.querySelectorAll('a[href^="#"]').forEach((link) => {
            let id = link.getAttribute('href').slice(1);
            try {
                id = decodeURIComponent(id);
            } catch (e) {
                // Malformed escape: compare the raw fragment.
            }
            const heading = document.getElementById(id);
            if (heading && article.contains(heading)) targets.push({ link, heading });
        });
    });
    if (targets.length === 0) return;

    const headings = [...new Set(targets.map(({ heading }) => heading))].sort((a, b) =>
        a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1
    );
    const links = targets.map(({ link, heading }) => ({ link, index: headings.indexOf(heading) }));

    const bars = tocs.flatMap((toc) =>
        [...toc.querySelectorAll('[data-toc-progress]')].map((bar) => ({
            bar,
            percent: bar.querySelector('[data-toc-percent]'),
        }))
    );

    // A heading is "reached" once its top is at or above this line: the
    // bottom of the fixed header, or the heading's scroll-margin-top (where
    // an anchor jump puts it), whichever is lower. The +1 absorbs sub-pixel
    // rounding so a heading reached by an anchor jump counts as current.
    const readLine = () => {
        const header = document.querySelector('.site-header');
        const fixedHeader = header && getComputedStyle(header).position === 'fixed' ? header.offsetHeight : 0;
        const margin = parseFloat(getComputedStyle(headings[0]).scrollMarginTop) || 0;
        return Math.ceil(Math.max(fixedHeader, margin)) + 1;
    };

    // The sidebar TOC scrolls inside itself (max-height). Fade its bottom
    // edge while entries remain below, and keep the current entry in view
    // by moving only the list's scrollTop (scrollIntoView would also
    // scroll the page).
    const scrollers = tocs.map((toc) => toc.querySelector('.toc__scroll')).filter(Boolean);
    const updateFade = (box) => {
        box.classList.toggle('has-more', box.scrollTop + box.clientHeight < box.scrollHeight - 1);
    };
    const REVEAL_MARGIN = 24;
    // Height of the bottom fade (.toc__scroll.has-more in tableOfContent.css):
    // an entry under it is not counted as visible.
    const FADE_HEIGHT = 32;
    const revealIn = (box) => {
        const link = box.querySelector('[aria-current="location"]');
        if (link && box.clientHeight > 0 && box.scrollHeight > box.clientHeight) {
            const top = link.getBoundingClientRect().top - box.getBoundingClientRect().top + box.scrollTop;
            const bottom = top + link.offsetHeight;
            const fade = box.classList.contains('has-more') ? FADE_HEIGHT : 0;
            if (top < box.scrollTop) {
                box.scrollTop = Math.max(0, top - REVEAL_MARGIN);
            } else if (bottom > box.scrollTop + box.clientHeight - fade) {
                box.scrollTop = bottom - box.clientHeight + FADE_HEIGHT + REVEAL_MARGIN;
            }
        }
        updateFade(box);
    };
    const revealCurrent = () => scrollers.forEach(revealIn);
    scrollers.forEach((box) => box.addEventListener('scroll', () => updateFade(box), { passive: true }));

    // A TOC hidden by the layout (the sidebar below 1100px, a closed
    // <details>) has no height, so it cannot scroll while hidden. Reveal the
    // current entry once when it becomes visible; otherwise leave the list
    // where the reader scrolled it.
    const shown = new Map();
    const revealNewlyShown = () => {
        scrollers.forEach((box) => {
            const visible = box.clientHeight > 0;
            if (visible && !shown.get(box)) revealIn(box);
            else updateFade(box); // the list height follows the viewport
            shown.set(box, visible);
        });
    };

    let currentIndex = -2; // -1 = above the first heading; -2 = not yet applied
    const updateCurrent = () => {
        const line = readLine();
        let index = -1;
        headings.forEach((heading, i) => {
            if (heading.getBoundingClientRect().top <= line) index = i;
        });
        if (index === currentIndex) return false;
        currentIndex = index;
        links.forEach(({ link, index: linkIndex }) => {
            const isCurrent = linkIndex === index;
            link.classList.toggle('is-current', isCurrent);
            link.classList.toggle('is-read', linkIndex < index);
            if (isCurrent) {
                link.setAttribute('aria-current', 'location');
            } else {
                link.removeAttribute('aria-current');
            }
        });
        return true;
    };

    let progress = -1;
    const updateProgress = () => {
        const top = article.getBoundingClientRect().top + window.scrollY;
        const height = article.offsetHeight;
        const range = height - window.innerHeight;
        const ratio = range > 0 ? (window.scrollY - top) / range : window.scrollY + window.innerHeight >= top + height ? 1 : 0;
        const value = Math.round(Math.min(1, Math.max(0, ratio)) * 100);
        if (value === progress) return;
        progress = value;
        bars.forEach(({ bar, percent }) => {
            bar.setAttribute('aria-valuenow', String(value));
            bar.style.setProperty('--progress', String(value));
            if (percent) percent.textContent = String(value);
        });
    };

    // Heading positions are re-read on every frame that scrolls or
    // resizes. Reading them all is cheap (no layout write in between), and
    // it cannot skip a section on a long smooth scroll or an anchor jump.
    let ticking = false;
    const update = () => {
        if (ticking) return;
        ticking = true;
        requestAnimationFrame(() => {
            ticking = false;
            if (updateCurrent()) revealCurrent();
            revealNewlyShown();
            updateProgress();
        });
    };

    window.addEventListener('scroll', update, { passive: true });
    window.addEventListener('resize', update, { passive: true });
    if ('ResizeObserver' in window) new ResizeObserver(update).observe(article);

    updateCurrent();
    revealCurrent();
    scrollers.forEach((box) => shown.set(box, box.clientHeight > 0));
    updateProgress();
};
