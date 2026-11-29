/**
 * Feature checks for the integrated app. Uses the demo accounts created by
 * `python manage.py seed_demo_data --with-admin` (password CampusDemo@2026).
 */
import { expect, test } from '@playwright/test';
import { login, logout } from './helpers';

const BUYER = 'demo.student@bmsce.ac.in';
const SELLER = 'aarav.sharma@bmsce.ac.in'; // owns "Engineering Mathematics – B.S. Grewal"
const ADMIN = 'admin@campusconnect.ac.in';
const BOOK = 'Engineering Mathematics – B.S. Grewal (44th Ed.)';

test('home page shows real statistics and featured products', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('.cc-hero-stats strong').first()).toHaveText(/^\d/);
  await expect(page.locator('.cc-product-card').first()).toBeVisible();
});

test('wishlist is saved on the server and survives logging out', async ({ page }) => {
  await login(page, BUYER);
  await page.goto('/marketplace?search=Hoodie');
  const heart = page.locator('.cc-product-card').first().locator('.cc-wish-btn');
  await expect(heart).toBeVisible();
  await page.waitForLoadState('networkidle'); // the server wishlist has loaded
  if ((await heart.getAttribute('aria-pressed')) === 'true') {
    await heart.click(); // start from "not saved"
    await expect(heart).toHaveAttribute('aria-pressed', 'false');
    await page.waitForLoadState('networkidle');
  }
  await heart.click();
  await expect(heart).toHaveAttribute('aria-pressed', 'true');
  await page.waitForLoadState('networkidle');
  await logout(page);
  await login(page, BUYER);
  await page.goto('/wishlist');
  await expect(page.getByRole('heading', { name: /Hoodie/ })).toBeVisible();
});

test('seller edits a listing and changes its availability', async ({ page }) => {
  const price = String(400 + Math.floor(Math.random() * 90));
  await login(page, SELLER);
  await page.goto('/my-products');
  const row = page.locator('.cc-listing-row', { hasText: BOOK });
  await row.getByRole('link', { name: 'Edit' }).click();
  await page.waitForURL('**/edit');
  await page.fill('#pf-price', price);
  await page.getByRole('button', { name: 'Save Changes' }).click();
  await page.waitForURL(/\/product\/\d+$/);
  await expect(page.locator('.cc-detail-price strong')).toHaveText(`₹${price}`);

  await page.goto('/my-products');
  await row.getByRole('combobox').selectOption('reserved');
  await expect(row.locator('.badge')).toHaveText('Reserved');
  await row.getByRole('combobox').selectOption('available');
  await expect(row.locator('.badge')).toHaveText('Available');
});

test('public seller profile lists their items', async ({ page }) => {
  await page.goto('/marketplace?search=Grewal');
  await page.getByRole('link', { name: BOOK }).first().click();
  await page.getByRole('link', { name: /Aarav Sharma/ }).click();
  await expect(page.getByRole('heading', { name: /Aarav Sharma/ })).toBeVisible();
  await expect(page.getByText(/Available now/)).toBeVisible();
});

test('contact form sends a message to the backend', async ({ page }) => {
  await page.goto('/contact');
  await page.fill('#ct-name', 'Meera');
  await page.fill('#ct-email', 'meera@bmsce.ac.in');
  await page.fill('#ct-msg', 'How do I change my pickup location?');
  await page.getByRole('button', { name: 'Send message' }).click();
  await expect(page.getByText(/Your message has been sent/)).toBeVisible();
});

test('profile can be edited and wrong current password is rejected', async ({ page }) => {
  await login(page, BUYER);
  await page.goto('/profile?tab=edit');
  await page.fill('#ep-dept', 'Computer Science');
  await page.selectOption('#ep-year', '2');
  await page.getByRole('button', { name: 'Save changes' }).click();
  await expect(page.getByText('Computer Science')).toBeVisible();
  await expect(page.getByText('2nd year')).toBeVisible();

  await page.goto('/profile?tab=edit');
  await page.fill('#cp-current', 'wrong-password-1');
  await page.fill('#cp-new', 'NewPassword2026');
  await page.fill('#cp-confirm', 'NewPassword2026');
  await page.getByRole('button', { name: 'Update password' }).click();
  await expect(page.locator('#cp-current-error')).toHaveText(/incorrect/);
});

test('email links: invalid verify and reset links show a clear message', async ({ page }) => {
  await page.goto('/verify-email?uid=MQ&token=forged');
  await expect(page.getByText(/invalid or has expired/)).toBeVisible();
  await page.goto('/reset-password?uid=MQ&token=forged');
  await page.fill('#rp-password', 'Another2026!');
  await page.fill('#rp-confirm', 'Another2026!');
  await page.getByRole('button', { name: 'Reset password' }).click();
  await expect(page.getByText(/invalid or has expired/)).toBeVisible();
});

test('route aliases and admin-only navigation', async ({ page }) => {
  await page.goto('/categories/books');
  await expect(page).toHaveURL(/marketplace\?category=books/);
  await expect(page.getByRole('heading', { name: 'Books' })).toBeVisible();

  await login(page, BUYER);
  await page.getByRole('button', { name: 'Profile menu' }).click();
  await expect(page.getByRole('link', { name: 'Dashboard' })).toBeVisible();
  await expect(page.getByRole('link', { name: 'Admin Panel' })).toHaveCount(0);
  await page.keyboard.press('Escape'); // menus close with Escape
  await expect(page.locator('.cc-dropdown')).toHaveCount(0);
  await logout(page);

  await login(page, ADMIN);
  await page.getByRole('button', { name: 'Profile menu' }).click();
  await page.getByRole('link', { name: 'Admin Panel' }).click();
  await expect(page.locator('.cc-admin-stat').first()).toBeVisible();
});

test.describe('mobile layout', () => {
  test.use({ viewport: { width: 390, height: 844 } });

  for (const path of ['/', '/marketplace', '/product/1', '/login', '/register', '/contact']) {
    test(`no sideways scrolling on ${path}`, async ({ page }) => {
      await page.goto(path);
      await page.waitForLoadState('networkidle');
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(overflow).toBeLessThanOrEqual(0);
    });
  }

  test('logged-in pages fit on a phone', async ({ page }) => {
    await login(page, BUYER);
    for (const path of ['/dashboard', '/orders', '/messages', '/sell']) {
      await page.goto(path);
      await page.waitForLoadState('networkidle');
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(overflow, path).toBeLessThanOrEqual(0);
    }
  });
});
