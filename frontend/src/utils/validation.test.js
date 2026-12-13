import { describe, expect, it } from 'vitest';
import { passwordStrength, validateLogin, validateProduct, validateRegister } from './validation';

const validRegister = {
  fullName: 'Aarav Sharma',
  email: 'aarav@bmsce.ac.in',
  college: 'BMS College of Engineering',
  studentId: '1BM23CS001',
  password: 'Campus2026',
  confirmPassword: 'Campus2026',
  terms: true,
};

describe('validateLogin', () => {
  it('requires a valid email and a password', () => {
    expect(validateLogin({ email: '', password: '' })).toEqual({ email: 'Email is required.', password: 'Password is required.' });
    expect(validateLogin({ email: 'not-an-email', password: 'x' }).email).toMatch(/valid email/);
    expect(validateLogin({ email: 'a@bmsce.ac.in', password: 'secret' })).toEqual({});
  });
});

describe('validateRegister', () => {
  it('accepts a complete student registration', () => {
    expect(validateRegister(validRegister)).toEqual({});
  });

  it('rejects non-college emails, weak or mismatched passwords and missing terms', () => {
    const errors = validateRegister({ ...validRegister, email: 'me@gmail.com', password: 'short', confirmPassword: 'other', terms: false });
    expect(errors.email).toMatch(/college email/);
    expect(errors.password).toMatch(/at least 8/);
    expect(errors.confirmPassword).toMatch(/do not match/);
    expect(errors.terms).toBeTruthy();
  });

  it('checks the student ID format', () => {
    expect(validateRegister({ ...validRegister, studentId: 'x!' }).studentId).toBeTruthy();
  });
});

describe('validateProduct', () => {
  const product = { name: 'Casio Calculator', description: 'Exam approved, used for one semester.', category: 'electronics', price: '750', quantity: '1', condition: 'Good', images: [{}], location: 'CSE Block' };

  it('accepts a valid listing', () => {
    expect(validateProduct(product)).toEqual({});
  });

  it('checks the quantity: 1 to 100 whole units, 0 only when kept unchanged', () => {
    expect(validateProduct({ ...product, quantity: '' }).quantity).toMatch(/required/);
    expect(validateProduct({ ...product, quantity: '0' }).quantity).toMatch(/at least 1/);
    expect(validateProduct({ ...product, quantity: '2.5' }).quantity).toMatch(/whole number/);
    expect(validateProduct({ ...product, quantity: '101' }).quantity).toMatch(/whole number/);
    expect(validateProduct({ ...product, quantity: '4' })).toEqual({});
    expect(validateProduct({ ...product, quantity: '0' }, 0, 0)).toEqual({}); // all units reserved, left as is
  });

  it('requires a positive, realistic price', () => {
    expect(validateProduct({ ...product, price: '0' }).price).toMatch(/greater than/);
    expect(validateProduct({ ...product, price: '900000' }).price).toMatch(/too high/);
  });

  it('needs a photo unless the listing already has one (edit mode)', () => {
    expect(validateProduct({ ...product, images: [] }).images).toBeTruthy();
    expect(validateProduct({ ...product, images: [] }, 2).images).toBeUndefined();
  });
});

describe('passwordStrength', () => {
  it('grows with length, mixed case, digits and symbols', () => {
    expect(passwordStrength('abc').label).toBe('Too weak');
    expect(passwordStrength('Campus2026!').label).toBe('Strong');
  });
});
