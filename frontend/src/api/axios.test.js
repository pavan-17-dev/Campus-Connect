import { AxiosError } from 'axios';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import api, { getErrorMessage, getFieldErrors, SLOW_AFTER_MS, WAKE_BUDGET_MS } from './axios';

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

// A fake server that is asleep for the first `failures` requests.
function sleepyAdapter(failures, failure = 'network') {
  let calls = 0;
  const adapter = vi.fn(async (config) => {
    calls += 1;
    if (calls <= failures) {
      if (failure === 'network') throw new AxiosError('Network Error', 'ERR_NETWORK', config);
      const response = { status: 503, data: 'starting', headers: {}, config };
      throw new AxiosError('Service Unavailable', 'ERR_BAD_RESPONSE', config, null, response);
    }
    return { status: 200, statusText: 'OK', data: { ok: true }, headers: {}, config };
  });
  return adapter;
}

describe('waking a sleeping server', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('retries GET requests until the server answers', async () => {
    const adapter = sleepyAdapter(3);
    const request = api.get('/products/', { adapter });
    await vi.advanceTimersByTimeAsync(30000);
    await expect(request).resolves.toMatchObject({ data: { ok: true } });
    expect(adapter).toHaveBeenCalledTimes(4);
  });

  it('also waits through 503 answers from the host', async () => {
    const adapter = sleepyAdapter(2, '503');
    const request = api.get('/products/', { adapter });
    await vi.advanceTimersByTimeAsync(30000);
    await expect(request).resolves.toMatchObject({ data: { ok: true } });
  });

  it('gives up after the wake-up budget', async () => {
    const adapter = sleepyAdapter(1000);
    const request = api.get('/products/', { adapter });
    const outcome = expect(request).rejects.toMatchObject({ code: 'ERR_NETWORK' });
    await vi.advanceTimersByTimeAsync(WAKE_BUDGET_MS + 10000);
    await outcome;
  });

  it('never repeats POST requests', async () => {
    const adapter = sleepyAdapter(1);
    const request = api.post('/orders/', { product: 1 }, { adapter });
    const outcome = expect(request).rejects.toMatchObject({ code: 'ERR_NETWORK' });
    await vi.advanceTimersByTimeAsync(1000);
    await outcome;
    expect(adapter).toHaveBeenCalledTimes(1);
  });

  it('reports slow requests so the "Waking up" notice can show', async () => {
    const events = [];
    const listener = (event) => events.push(event.detail);
    window.addEventListener('cc:slow-requests', listener);
    const request = api.get('/products/', { adapter: sleepyAdapter(3) });
    await vi.advanceTimersByTimeAsync(SLOW_AFTER_MS + 100);
    expect(events.at(-1)).toBe(1);
    await vi.advanceTimersByTimeAsync(30000);
    await request;
    expect(events.at(-1)).toBe(0);
    window.removeEventListener('cc:slow-requests', listener);
  });
});
