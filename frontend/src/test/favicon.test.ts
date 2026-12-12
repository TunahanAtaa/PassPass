import { describe, it, expect } from 'vitest';
import { extractDomain, getFaviconUrl } from '../utils/favicon';

describe('Favicon & Domain Utilities', () => {
  describe('extractDomain', () => {
    it('extracts domain from full https URL', () => {
      expect(extractDomain('https://github.com/login')).toBe('github.com');
    });

    it('extracts domain from http URL with www', () => {
      expect(extractDomain('http://www.amazon.com/product/123')).toBe('amazon.com');
    });

    it('extracts domain from URL without protocol', () => {
      expect(extractDomain('portswigger.net/burp')).toBe('portswigger.net');
    });

    it('extracts complex subdomains like giris.turkiye.gov.tr', () => {
      expect(extractDomain('giris.turkiye.gov.tr')).toBe('giris.turkiye.gov.tr');
    });

    it('infers domain from known service titles when url is missing', () => {
      expect(extractDomain(null, 'Instagram')).toBe('instagram.com');
      expect(extractDomain('', 'Hepsiburada')).toBe('hepsiburada.com');
      expect(extractDomain(undefined, 'Lens Market')).toBe('lensmarket.com');
      expect(extractDomain('', 'e-devlet')).toBe('turkiye.gov.tr');
      expect(extractDomain(null, 'Amazon')).toBe('amazon.com');
      expect(extractDomain('', 'PortSwigger')).toBe('portswigger.net');
    });

    it('infers generic .com domain from alphanumeric title when unknown', () => {
      expect(extractDomain('', 'MyCustomSite')).toBe('mycustomsite.com');
    });

    it('returns null when neither URL nor valid title is provided', () => {
      expect(extractDomain('', '')).toBeNull();
      expect(extractDomain(null, null)).toBeNull();
    });

    it('prioritizes explicit URL over title', () => {
      expect(extractDomain('https://gitlab.com', 'GitHub')).toBe('gitlab.com');
    });
  });

  describe('getFaviconUrl', () => {
    it('generates DuckDuckGo favicon URL for domain', () => {
      expect(getFaviconUrl('github.com')).toBe('https://icons.duckduckgo.com/ip3/github.com.ico');
      expect(getFaviconUrl('amazon.com')).toBe('https://icons.duckduckgo.com/ip3/amazon.com.ico');
    });
  });
});
