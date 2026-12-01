// Visual regression of the rendered exampleSite. CI renders the base and head of a pull
// request, records SNAPSHOT_DIR from the base with --update-snapshots, then compares the
// head against it, so baselines never need to be committed.
import { defineConfig, devices } from '@playwright/test';

const port = 4173;

export default defineConfig({
    testDir: 'tests/visual',
    snapshotPathTemplate: `${process.env.SNAPSHOT_DIR ?? 'tests/visual/snapshots'}/{projectName}/{arg}{ext}`,
    fullyParallel: true,
    forbidOnly: !!process.env.CI,
    reporter: [['list'], ['html', { open: 'never', outputFolder: 'playwright-report' }]],
    use: {
        baseURL: `http://127.0.0.1:${port}`,
    },
    expect: {
        // Long full-page screenshots need more than the default 5s to come out
        // stable twice in a row on CI runners.
        timeout: 20_000,
        toHaveScreenshot: {
            animations: 'disabled',
            caret: 'hide',
            maxDiffPixels: 0,
            threshold: 0.05,
            stylePath: 'tests/visual/screenshot.css',
        },
    },
    projects: [
        { name: 'desktop-light', use: { ...devices['Desktop Chrome'], colorScheme: 'light' } },
        { name: 'desktop-dark', use: { ...devices['Desktop Chrome'], colorScheme: 'dark' } },
        { name: 'mobile-light', use: { ...devices['Pixel 7'], colorScheme: 'light' } },
        { name: 'mobile-dark', use: { ...devices['Pixel 7'], colorScheme: 'dark' } },
    ],
    webServer: {
        command: `python3 -m http.server ${port} --bind 127.0.0.1 --directory "${process.env.SITE_DIR ?? 'result'}"`,
        url: `http://127.0.0.1:${port}/`,
        reuseExistingServer: false,
    },
});
