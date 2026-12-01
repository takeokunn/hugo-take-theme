import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join, relative, sep } from 'node:path';
import { expect, test } from '@playwright/test';

const siteDir = process.env.SITE_DIR ?? 'result';

// Every rendered page of the site under test, skipping Hugo alias redirects.
function pages(dir) {
    return readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
        const path = join(dir, entry.name);
        if (entry.isDirectory()) return pages(path);
        if (!entry.name.endsWith('.html')) return [];
        if (/<meta http-equiv="?refresh/i.test(readFileSync(path, 'utf8'))) return [];
        const rel = relative(siteDir, path).split(sep).join('/');
        return ['/' + rel.replace(/(^|\/)index\.html$/, '$1')];
    });
}

for (const url of pages(siteDir).sort()) {
    const name = (url === '/' ? 'home' : url.replace(/^\/|\/$/g, '').replace(/[/.]/g, '_')) + '.png';

    test(url, async ({ page }, testInfo) => {
        // A page added by the head has no baseline from the base; there is nothing to compare.
        test.skip(
            testInfo.config.updateSnapshots === 'none' && !existsSync(testInfo.snapshotPath(name)),
            'no baseline from the base revision'
        );
        // External resources (embeds) would make screenshots depend on the network.
        await page.route(/^https?:\/\/(?!127\.0\.0\.1)/, (route) => route.abort());
        await page.goto(url, { waitUntil: 'load' });
        await page.evaluate(() => document.fonts.ready);
        // The load event does not wait for loading="lazy" images, and the avatar is one,
        // so a screenshot could show its frame without the picture. decode() rejects for
        // the external images aborted above; those stay broken in both captures.
        await page.evaluate(() =>
            Promise.all(
                [...document.images].map((img) => {
                    img.loading = 'eager';
                    return img.decode().catch(() => {});
                })
            )
        );
        await expect(page).toHaveScreenshot(name, { fullPage: true });
    });
}
