/**
 * Email verification, multi-unit listings (quantity) and forgiving search,
 * clicked through the real React UI against the real Django API.
 */
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { expect, test } from '@playwright/test';
import { login, logout, register, unique, verifyEmail } from './helpers';

const PHOTO = path.join(path.dirname(fileURLToPath(import.meta.url)), 'fixtures', 'calculator.png');

test('a new student must verify their college email before buying', async ({ page }) => {
  const id = unique();
  const email = `meera.${id}@bmsce.ac.in`;
  await register(page, { name: 'Meera Joshi', email }, { verify: false });
  await expect(page.getByText('Verify your college email')).toBeVisible();

  await page.goto('/marketplace?search=Casio%20fx-991ES&availability=available');
  await page.locator('.cc-product-card').first().getByRole('link', { name: 'View Details' }).click();
  await expect(page.getByText('Verify your college email')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Request to Buy' })).toBeDisabled();
  await expect(page.getByRole('button', { name: 'Contact Seller' })).toBeDisabled();
  const productUrl = page.url();

  await verifyEmail(page, email); // the same link as in the email
  await page.goto(productUrl);
  await expect(page.getByText('Verify your college email')).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Contact Seller' })).toBeEnabled();
});

test('a listing with several units: buyer picks a quantity, accepting reduces the stock', async ({ page }) => {
  const id = unique();
  const seller = { name: 'Kiran Seller', email: `kiran.${id}@bmsce.ac.in` };
  const buyer = { name: 'Divya Buyer', email: `divya.${id}@bmsce.ac.in` };
  const title = `Graph Paper Pads ${id}`;

  await register(page, seller);
  await page.goto('/sell');
  await page.fill('#pf-name', title);
  await page.fill('#pf-description', 'Unused A4 graph paper pads, 100 sheets each. Selling the extras.');
  await page.selectOption('#pf-category', 'stationery');
  await page.fill('#pf-quantity', '5');
  await expect(page.getByLabel('Price per unit (₹) *')).toBeVisible();
  await page.fill('#pf-price', '40');
  await page.locator('label.cc-condition', { hasText: 'New' }).first().click();
  await page.setInputFiles('input[type=file]', PHOTO);
  await page.fill('#pf-location', 'Stationery Shop Corner');
  await page.getByRole('button', { name: 'Submit Listing' }).click();
  await expect(page.getByText('Listing published!')).toBeVisible();
  await logout(page);

  await register(page, buyer);
  await page.goto(`/marketplace?search=${encodeURIComponent(title)}`);
  await expect(page.locator('.cc-product-card', { hasText: title }).getByText('5 left')).toBeVisible();
  await page.getByRole('link', { name: title }).first().click();
  await expect(page.getByText('5 available')).toBeVisible();
  await page.getByRole('button', { name: 'One more' }).click();
  await page.getByRole('button', { name: 'One more' }).click();
  await expect(page.locator('.cc-qty-row')).toContainText('Total ₹120');
  await page.getByRole('button', { name: 'Request to Buy' }).click();
  await expect(page.getByRole('button', { name: 'Request sent' })).toBeVisible();
  await page.goto('/orders');
  await expect(page.locator('.cc-order', { hasText: title })).toContainText('3 units × ₹40');
  await logout(page);

  await login(page, seller.email);
  await page.goto('/dashboard?tab=orders');
  const request = page.locator('section', { hasText: 'Requests for my items' }).locator('.cc-order', { hasText: title });
  await request.getByRole('button', { name: 'Accept' }).click();
  await expect(request.getByText('Accepted')).toBeVisible();
  await page.goto('/my-products');
  const row = page.locator('.cc-listing-row', { hasText: title });
  await expect(row).toContainText('2 left');
  await expect(row.locator('.badge')).toHaveText('Available');
});

test('search fixes spelling, suggests while typing and shows related items', async ({ page }) => {
  await page.goto('/marketplace');
  const box = page.getByRole('combobox', { name: 'Search products' });
  await box.fill('calculater');
  await expect(page.getByRole('button', { name: /Did you mean calculator/ })).toBeVisible();
  await expect(page.getByRole('option', { name: /Casio/ }).first()).toBeVisible();

  await box.press('Enter');
  await expect(page.getByRole('status').filter({ hasText: 'Showing results for calculator' })).toBeVisible();
  await expect(page.locator('.cc-product-card', { hasText: 'Casio' }).first()).toBeVisible();

  await box.fill('xyzqw');
  await box.press('Enter');
  await expect(page.getByText('No exact matches for “xyzqw”')).toBeVisible();
  await expect(page.getByText('Popular on campus right now')).toBeVisible();
  await expect(page.locator('.cc-product-card').first()).toBeVisible();

  await box.fill('electronic gadget');
  await box.press('Enter');
  await expect(page.getByText('Similar items you might like')).toBeVisible();
});
