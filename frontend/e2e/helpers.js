import { execFileSync } from 'node:child_process';
import { expect } from '@playwright/test';
import { BACKEND, python } from '../../scripts/common.mjs';

export const PASSWORD = 'CampusDemo@2026';
export const unique = () => `${Date.now()}${Math.floor(Math.random() * 1000)}`;

/**
 * The student's real verification link, made by the backend command
 * `python manage.py verify_student <email> --link` (the same link the email contains).
 */
export function verificationLink(email, baseURL) {
  return execFileSync(python(), ['manage.py', 'verify_student', email, '--link', '--base-url', baseURL], { cwd: BACKEND, encoding: 'utf8' }).trim();
}

/** Opens the verification link like the student would from their inbox. */
export async function verifyEmail(page, email) {
  await page.goto(verificationLink(email, new URL(page.url()).origin));
  await expect(page.getByRole('heading', { name: /You.re verified/ })).toBeVisible();
}

/** Registers a student; by default also verifies their college email (pass verify: false to skip). */
export async function register(page, { name, email }, { verify = true } = {}) {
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
  if (verify) {
    await verifyEmail(page, email);
    await page.goto('/dashboard');
    await expect(page.locator('.cc-dash-side')).toBeVisible();
  }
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
