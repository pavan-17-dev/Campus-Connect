/**
 * The 10-step integration workflow from the project brief, clicked through the
 * real React UI against the real Django API and PostgreSQL database.
 */
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { expect, test } from '@playwright/test';
import { login, logout, register, unique } from './helpers';

const PHOTO = path.join(path.dirname(fileURLToPath(import.meta.url)), 'fixtures', 'calculator.png');

test.describe.configure({ mode: 'serial' });

test('student marketplace workflow: register → sell → search → order → complete', async ({ page }) => {
  const id = unique();
  const seller = { name: 'Priya Seller', email: `priya.${id}@bmsce.ac.in` };
  const buyer = { name: 'Aarav Buyer', email: `aarav.${id}@bmsce.ac.in` };
  const title = `Casio Calculator ${id}`;

  // 1. Student registers (and is logged in straight away)
  await register(page, seller);
  await expect(page.getByRole('heading', { name: /Hi, Priya/ })).toBeVisible();

  // 2. Student logs out and logs in again
  await logout(page);
  await login(page, seller.email);

  // 3. Student adds a product with a photo
  await page.goto('/sell');
  await page.fill('#pf-name', title);
  await page.fill('#pf-description', 'Exam-approved scientific calculator, used for one semester, with its cover.');
  await page.selectOption('#pf-category', 'electronics');
  await page.fill('#pf-price', '750');
  await page.locator('label.cc-condition', { hasText: 'Like New' }).click();
  await page.setInputFiles('input[type=file]', PHOTO);
  await page.fill('#pf-location', 'CSE Block, 2nd floor');
  await page.getByRole('button', { name: 'Submit Listing' }).click();
  await expect(page.getByText('Listing published!')).toBeVisible();
  await logout(page);

  // 4. Another student registers and searches for the product
  await register(page, buyer);
  await page.goto(`/search?search=${encodeURIComponent(title)}`);
  await expect(page.locator('.cc-results-bar strong')).toHaveText('1');

  // 5. Buyer views the product details
  await page.getByRole('link', { name: title }).first().click();
  await expect(page.getByRole('heading', { name: title })).toBeVisible();
  await expect(page.getByText('₹750').first()).toBeVisible();
  await expect(page.getByRole('link', { name: /Priya Seller/ })).toBeVisible();

  // 6. Buyer contacts the seller
  await page.getByRole('button', { name: 'Contact Seller' }).click();
  await page.waitForURL('**/messages');
  await page.fill('.cc-chat-input input', 'Hi Priya! Can I pick it up after my 2 PM lab?');
  await page.getByRole('button', { name: 'Send message' }).click();
  await expect(page.locator('.cc-msg-me').last()).toContainText('after my 2 PM lab');

  // 7. Buyer places an order
  await page.goBack();
  await page.getByRole('button', { name: 'Request to Buy' }).click();
  await expect(page.getByRole('button', { name: 'Request sent' })).toBeVisible();
  await logout(page);

  // 8. Seller sees the notification and accepts the order
  await login(page, seller.email);
  const bell = page.getByRole('button', { name: /Notifications, [1-9]\d* unread/ });
  await expect(bell).toBeVisible();
  await bell.click();
  await expect(page.getByText('New order request')).toBeVisible();
  await page.getByText('New order request').click();
  await page.waitForURL('**/dashboard?tab=orders');
  const request = page.locator('section', { hasText: 'Requests for my items' }).locator('.cc-order', { hasText: title });
  await request.getByRole('button', { name: 'Accept' }).click();
  await expect(request.getByText('Accepted')).toBeVisible();

  // 9. Seller marks the order as completed after meeting on campus
  await request.getByRole('button', { name: 'Mark completed' }).click();
  await expect(request.getByText('Completed')).toBeVisible();

  // 10. Both users can view the order history
  await page.goto('/my-products');
  await expect(page.locator('.cc-listing-row', { hasText: title }).locator('.badge')).toHaveText('Sold');
  await logout(page);
  await login(page, buyer.email);
  await page.goto('/orders');
  const purchase = page.locator('section', { hasText: 'My purchases' }).locator('.cc-order', { hasText: title });
  await expect(purchase.getByText('Completed')).toBeVisible();
  await page.getByRole('button', { name: /^Notifications, / }).click();
  await expect(page.getByText('Order completed')).toBeVisible();
});
