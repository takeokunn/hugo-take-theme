// ---------------------------------------------------------------
// Theme (§2.2, §5-1)
// The inline script in _partials/meta/standard.html sets
// <html data-theme> before first paint; this keeps the controls in
// sync and persists the user's choice in localStorage.theme.
// ---------------------------------------------------------------
const THEMES = { dracula: 'Dracula', alucard: 'Alucard' };

// data-theme is the single source of truth: the head script always sets it.
const currentTheme = () => (document.documentElement.dataset.theme === 'alucard' ? 'alucard' : 'dracula');

// Both media-scoped theme-color metas take the chosen theme's color.
const syncThemeColor = (theme) => {
    document.querySelectorAll('meta[name="theme-color"]').forEach((meta) => {
        const color = meta.getAttribute(`data-${theme}`);
        if (color) meta.setAttribute('content', color);
    });
};

const syncThemeControls = (theme) => {
    syncThemeColor(theme);
    document.querySelectorAll('[data-theme-toggle]').forEach((button) => {
        const template = button.dataset.labelTemplate;
        if (template) button.setAttribute('aria-label', template.replace('{name}', THEMES[theme]));
        const label = button.querySelector('[data-theme-label]');
        if (label) label.textContent = THEMES[theme];
    });
    document.querySelectorAll('[data-theme-set]').forEach((button) => {
        button.setAttribute('aria-pressed', String(button.dataset.themeSet === theme));
    });
};

const applyTheme = (theme) => {
    document.documentElement.dataset.theme = theme;
    try {
        localStorage.setItem('theme', theme);
    } catch (e) {
        // Storage may be unavailable (private mode); the choice lasts for this page only.
    }
    syncThemeControls(theme);
};

export const setupTheme = () => {
    syncThemeControls(currentTheme());
    document.addEventListener('click', (event) => {
        const toggle = event.target.closest('[data-theme-toggle]');
        if (toggle) {
            applyTheme(currentTheme() === 'dracula' ? 'alucard' : 'dracula');
            return;
        }
        const option = event.target.closest('[data-theme-set]');
        if (option && THEMES[option.dataset.themeSet]) applyTheme(option.dataset.themeSet);
    });
};
