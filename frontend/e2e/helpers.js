import { expect } from '@playwright/test';

export const PASSWORD = 'CampusDemo@2026';
export const unique = () => `${Date.now()}${Math.floor(Math.random() * 1000)}`;

export async function register(page, { name, email }) {
  await page.goto('/register');
  await page.fill('#reg-fullName', name);
  await page.fill('#reg-email', email);
  await page.fill('#reg-college', 'BMS College of Engineering');
  await page.fill('#reg-studentId', `1BM${Date.now().toString().slice(-7)}`);
  await page.fill('#reg-password', PASSWORD);
  await page.fill('#reg-confirmPassword', PASSWORD);
  await page.check('#reg-terms');
  await page.getByRole('button', { name: 'Register' }).click();
  await page.waitForURL('**/dashboard');
  await expect(page.locator('.cc-dash-side')).toBeVisible();
}

export async function login(page, email, password = PASSWORD) {
  await page.goto('/login');
  await page.fill('#login-email', email);
  await page.fill('#login-password', password);
  await page.getByRole('button', { name: 'Login' }).click();
  await page.waitForURL('**/dashboard**');
  await expect(page.locator('.cc-dash-side')).toBeVisible(); // dashboard finished loading
}

export async function logout(page) {
  const logoutButton = page.locator('.cc-dropdown').getByRole('button', { name: 'Logout' });
  if (!(await logoutButton.isVisible())) await page.getByRole('button', { name: 'Profile menu' }).click();
  await logoutButton.click();
  await expect(page.getByRole('link', { name: 'Login' }).first()).toBeVisible();
}
