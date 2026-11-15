import { greetingFor } from './greeting';

describe('greetingFor', () => {
  it('greets by name', () => {
    expect(greetingFor(' Ada ')).toBe('Hello, Ada');
  });

  it('gives blank names a neutral greeting', () => {
    expect(greetingFor('')).toBe('Hello');
    expect(greetingFor(undefined)).toBe('Hello');
  });
});
