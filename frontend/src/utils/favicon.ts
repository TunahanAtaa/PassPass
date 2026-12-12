/**
 * Favicon and Domain Extraction Utilities
 *
 * Extracts clean domain names from URLs or service titles to retrieve
 * high-resolution, privacy-preserving application logos/favicons.
 */

const KNOWN_SERVICES: Record<string, string> = {
  'e-devlet': 'turkiye.gov.tr',
  'edevlet': 'turkiye.gov.tr',
  'turkiye': 'turkiye.gov.tr',
  'github': 'github.com',
  'gitlab': 'gitlab.com',
  'google': 'google.com',
  'gmail': 'google.com',
  'instagram': 'instagram.com',
  'facebook': 'facebook.com',
  'twitter': 'x.com',
  'x': 'x.com',
  'amazon': 'amazon.com',
  'hepsiburada': 'hepsiburada.com',
  'trendyol': 'trendyol.com',
  'lens market': 'lensmarket.com',
  'lensmarket': 'lensmarket.com',
  'portswigger': 'portswigger.net',
  'netflix': 'netflix.com',
  'spotify': 'spotify.com',
  'youtube': 'youtube.com',
  'linkedin': 'linkedin.com',
  'reddit': 'reddit.com',
  'discord': 'discord.com',
  'apple': 'apple.com',
  'microsoft': 'microsoft.com',
  'steam': 'steampowered.com',
  'telegram': 'telegram.org',
  'whatsapp': 'whatsapp.com',
  'slack': 'slack.com',
  'notion': 'notion.so',
  'figma': 'figma.com',
  'chatgpt': 'openai.com',
  'openai': 'openai.com',
};

/**
 * Extracts a normalized domain from a URL or infers it from a service title.
 */
export function extractDomain(url?: string | null, title?: string | null): string | null {
  // 1. Primary: Extract from URL if provided
  if (url && url.trim()) {
    let clean = url.trim();
    if (!/^https?:\/\//i.test(clean)) {
      clean = 'https://' + clean;
    }
    try {
      const parsed = new URL(clean);
      let hostname = parsed.hostname.toLowerCase().replace(/^www\./, '');
      if (hostname && hostname.includes('.')) {
        return hostname;
      }
    } catch {
      // Fallback regex if URL parsing fails
      const match = url.trim().match(/^(?:https?:\/\/)?(?:www\.)?([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})/i);
      if (match && match[1]) {
        return match[1].toLowerCase();
      }
    }
  }

  // 2. Secondary: Infer domain from title if no valid URL exists
  if (title && title.trim()) {
    const rawTitle = title.trim();
    const lowerTitle = rawTitle.toLowerCase();

    // Check known service dictionary
    if (KNOWN_SERVICES[lowerTitle]) {
      return KNOWN_SERVICES[lowerTitle];
    }

    // Check if title already looks like a domain (e.g. "github.com")
    if (rawTitle.includes('.') && !rawTitle.includes(' ')) {
      return rawTitle.toLowerCase().replace(/^https?:\/\//, '').replace(/^www\./, '');
    }

    // Generic heuristic: alphanumeric title + .com (e.g. "Instagram" -> "instagram.com")
    const simplified = lowerTitle.replace(/[^a-z0-9]/g, '');
    if (simplified.length >= 2) {
      return `${simplified}.com`;
    }
  }

  return null;
}

/**
 * Returns a high-resolution favicon URL for a given domain using DuckDuckGo.
 */
export function getFaviconUrl(domain: string): string {
  return `https://icons.duckduckgo.com/ip3/${domain}.ico`;
}
