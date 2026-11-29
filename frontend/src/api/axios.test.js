import { describe, expect, it } from 'vitest';
import { getErrorMessage, getFieldErrors } from './axios';

const apiError = (data, status = 400) => ({ response: { status, data } });

describe('getErrorMessage', () => {
  it('reads the backend {detail} format', () => {
    expect(getErrorMessage(apiError({ detail: 'This product is no longer available.' }, 409))).toBe('This product is no longer available.');
  });

  it('explains network failures', () => {
    expect(getErrorMessage({ code: 'ERR_NETWORK', message: 'Network Error' })).toMatch(/Cannot reach the server/);
  });

  it('falls back to a friendly message', () => {
    expect(getErrorMessage(apiError('<html>500</html>', 500), 'Oops')).toBe('Oops');
  });
});

describe('getFieldErrors', () => {
  it('maps API field names to form field names', () => {
    const err = apiError({ detail: 'x', errors: { full_name: ['Too short.'], email: ['Taken.'] } });
    expect(getFieldErrors(err, { full_name: 'fullName' })).toEqual({ fullName: 'Too short.', email: 'Taken.' });
  });
});
