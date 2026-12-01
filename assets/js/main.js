// Site JavaScript, bundled by js.Build in _partials/scripts.html. No dependencies;
// every feature is progressive enhancement. To add a feature, write a module that
// exports a setup function returning early when its markup is absent, then add
// the function to `features`.
import { setupCopyLink } from './copyLink.js';
import { setupGoToTop } from './goToTop.js';
import { setupMenu } from './menu.js';
import { setupTagSort } from './tagSort.js';
import { setupTheme } from './theme.js';
import { setupToc } from './toc.js';

const features = [setupTheme, setupGoToTop, setupMenu, setupTagSort, setupToc, setupCopyLink];

const init = () => features.forEach((setup) => setup());

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
} else {
    init();
}
