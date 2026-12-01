// ---------------------------------------------------------------
// Post: copy the page URL (§5-4)
// Each [data-copy-link] reports through the nearest [data-copy-status]
// (an aria-live region) found by walking up from the button. The text
// comes from data-copied-label / data-failed-label set by the template.
// The button itself shows the result through data-copy-state, which CSS
// turns into a check or a warning icon for COPY_STATUS_MS.
// Without the Clipboard API the buttons are hidden rather than left
// inert.
// ---------------------------------------------------------------
const COPY_STATUS_MS = 2000;
// Gap between clearing and rewriting the live region so that the same
// message is announced again.
const COPY_REANNOUNCE_MS = 50;

export const setupCopyLink = () => {
    const buttons = document.querySelectorAll('[data-copy-link]');
    if (buttons.length === 0) return;

    if (!navigator.clipboard || typeof navigator.clipboard.writeText !== 'function') {
        buttons.forEach((button) => {
            button.hidden = true;
            // Author CSS can override [hidden] on the button; the wrapper has no display rule.
            const item = button.closest('li');
            if (item) item.hidden = true;
        });
        return;
    }

    const timers = new WeakMap();

    const findStatus = (button) => {
        for (let node = button.parentElement; node; node = node.parentElement) {
            const status = node.querySelector('[data-copy-status]');
            if (status) return status;
        }
        return null;
    };

    const show = (status, text) => {
        clearTimeout(timers.get(status));
        status.textContent = '';
        if (!text) return;
        timers.set(
            status,
            setTimeout(() => {
                status.textContent = text;
                timers.set(
                    status,
                    setTimeout(() => {
                        status.textContent = '';
                    }, COPY_STATUS_MS)
                );
            }, COPY_REANNOUNCE_MS)
        );
    };

    const markButton = (button, state) => {
        clearTimeout(timers.get(button));
        button.dataset.copyState = state;
        timers.set(
            button,
            setTimeout(() => {
                delete button.dataset.copyState;
            }, COPY_STATUS_MS)
        );
    };

    document.addEventListener('click', async (event) => {
        const button = event.target.closest('[data-copy-link]');
        if (!button) return;
        const status = findStatus(button);
        let state;
        try {
            await navigator.clipboard.writeText(location.href);
            state = 'copied';
        } catch (e) {
            state = 'failed';
        }
        markButton(button, state);
        if (status) {
            show(status, state === 'copied' ? status.dataset.copiedLabel : status.dataset.failedLabel);
        }
    });
};
