(function (root, factory) {
  const api = factory();
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (root) root.JobPilotCompanyIntel = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';
  const STORAGE_KEY = 'jobpilot_v8_company_intel';
  const MAX_NOTES = 500;

  function normalizeCompany(value) {
    return String(value || '')
      .toLowerCase()
      .replace(/&/g, ' and ')
      .replace(/\b(private limited|pvt\.?\s*ltd\.?|limited|ltd\.?|incorporated|inc\.?|llc|llp|company|co\.?)\b/g, ' ')
      .replace(/[^a-z0-9]+/g, ' ')
      .trim()
      .replace(/\s+/g, ' ');
  }

  function queryUrl(query) {
    return 'https://www.google.com/search?q=' + encodeURIComponent(query);
  }

  function buildResearchLinks(company, role) {
    const c = String(company || '').trim();
    const r = String(role || '').trim();
    if (!c) return [];
    const roleSuffix = r ? ' "' + r + '"' : '';
    return [
      { label: 'AmbitionBox employee reviews', source: 'AmbitionBox', url: queryUrl('site:ambitionbox.com/reviews "' + c + '" company reviews'), purpose: 'Employee reviews, pros, cons and workplace themes' },
      { label: 'AmbitionBox salaries', source: 'AmbitionBox', url: queryUrl('site:ambitionbox.com/salaries "' + c + '" salaries'), purpose: 'Reported pay by designation and experience' },
      { label: 'AmbitionBox interview experiences', source: 'AmbitionBox', url: queryUrl('site:ambitionbox.com/interviews "' + c + '"' + roleSuffix), purpose: 'Interview rounds and candidate experiences' },
      { label: 'AmbitionBox role-specific feedback', source: 'AmbitionBox', url: queryUrl('site:ambitionbox.com "' + c + '"' + roleSuffix + ' review'), purpose: 'Feedback relevant to this vacancy or role' },
      { label: 'Glassdoor reviews', source: 'Glassdoor', url: queryUrl('site:glassdoor.co.in/Reviews "' + c + '"'), purpose: 'Independent employee review cross-check' },
      { label: 'Official company careers site', source: 'Official web', url: queryUrl('"' + c + '" official careers jobs website'), purpose: 'Verify employer identity and vacancy on the company site' },
      { label: 'Company legitimacy and hiring warnings', source: 'Independent web', url: queryUrl('"' + c + '" recruitment scam hiring complaints fees'), purpose: 'Search for hiring warnings; verify claims independently' },
      { label: 'Company news', source: 'News', url: queryUrl('"' + c + '" company news layoffs funding'), purpose: 'Recent company developments and employment context' }
    ];
  }

  function numberOrNull(value, min, max) {
    if (value === '' || value === null || value === undefined) return null;
    const n = Number(value);
    return Number.isFinite(n) && n >= min && n <= max ? n : null;
  }

  function sampleBand(count) {
    const n = numberOrNull(count, 0, 100000000);
    if (n === null || n === 0) return { label: 'Review count not recorded', note: 'Do not interpret a rating without its review count.' };
    if (n < 10) return { label: 'Very small sample', note: 'A few reviews are not enough to infer a stable company-wide pattern.' };
    if (n < 50) return { label: 'Limited sample', note: 'Treat this as an initial signal and read individual reviews.' };
    if (n < 200) return { label: 'Moderate sample', note: 'A broader sample, but reviews remain self-selected and may not represent every team.' };
    return { label: 'Larger sample', note: 'More reviews provide context, but do not prove that every team or manager has the same experience.' };
  }

  function analyze(record, now = Date.now()) {
    const r = record || {};
    const rating = numberOrNull(r.overall_rating, 0, 5);
    const count = numberOrNull(r.review_count, 0, 100000000);
    const band = sampleBand(count);
    const flags = [];
    const lastReview = r.latest_review_date ? Date.parse(r.latest_review_date) : NaN;
    if (rating === null) flags.push('Overall rating has not been recorded.');
    if (count === null || count === 0) flags.push('Review count has not been recorded.');
    if (rating !== null && count !== null && count > 0 && count < 10) flags.push('Rating is based on a very small reported sample.');
    if (rating !== null && count !== null && count >= 10 && rating < 2.8) flags.push('Low reported rating: inspect recent, role-specific reviews before deciding.');
    if (rating !== null && count !== null && count >= 10 && rating >= 4.2) flags.push('High reported rating: still cross-check negative reviews and your specific team.');
    if (Number.isFinite(lastReview)) {
      const days = Math.max(0, Math.floor((now - lastReview) / 86400000));
      if (days > 730) flags.push('Latest review date entered is over two years old.');
      else if (days > 365) flags.push('Latest review date entered is over one year old.');
    } else {
      flags.push('Latest review date is unknown; recency could not be assessed.');
    }
    if (String(r.concerns || '').trim()) flags.push('Your notes contain concerns to verify against original sources.');
    if (!String(r.ambitionbox_url || '').trim()) flags.push('No specific AmbitionBox page URL was saved.');
    let assessment = 'Insufficient information';
    if (rating !== null && count !== null && count >= 10) {
      if (rating < 2.8) assessment = 'Review carefully';
      else if (rating < 3.5) assessment = 'Mixed / investigate';
      else assessment = 'No major rating warning recorded';
    }
    return { rating, count, sample: band.label, sampleNote: band.note, flags, assessment };
  }

  function getAll(storage) {
    const s = storage || (typeof localStorage !== 'undefined' ? localStorage : null);
    if (!s) return {};
    try {
      const value = JSON.parse(s.getItem(STORAGE_KEY) || '{}');
      return value && typeof value === 'object' && !Array.isArray(value) ? value : {};
    } catch (_) { return {}; }
  }

  function get(company, storage) {
    const key = normalizeCompany(company);
    if (!key) return null;
    return getAll(storage)[key] || null;
  }

  function save(company, data, storage) {
    const key = normalizeCompany(company);
    if (!key) throw new Error('A company name is required.');
    const s = storage || (typeof localStorage !== 'undefined' ? localStorage : null);
    if (!s) throw new Error('Browser storage is unavailable.');
    const all = getAll(s);
    const rating = numberOrNull(data.overall_rating, 0, 5);
    const count = numberOrNull(data.review_count, 0, 100000000);
    all[key] = {
      company: String(company).trim().slice(0, 160),
      role: String(data.role || '').trim().slice(0, 160),
      overall_rating: rating,
      review_count: count,
      latest_review_date: String(data.latest_review_date || '').slice(0, 10),
      work_life_balance: numberOrNull(data.work_life_balance, 0, 5),
      salary_benefits: numberOrNull(data.salary_benefits, 0, 5),
      job_security: numberOrNull(data.job_security, 0, 5),
      skill_development: numberOrNull(data.skill_development, 0, 5),
      career_growth: numberOrNull(data.career_growth, 0, 5),
      salary_notes: String(data.salary_notes || '').trim().slice(0, 1000),
      positives: String(data.positives || '').trim().slice(0, 3000),
      concerns: String(data.concerns || '').trim().slice(0, 3000),
      role_notes: String(data.role_notes || '').trim().slice(0, 3000),
      ambitionbox_url: String(data.ambitionbox_url || '').trim().slice(0, 1000),
      other_sources: String(data.other_sources || '').trim().slice(0, 1500),
      checked_at: new Date().toISOString()
    };
    const keys = Object.keys(all);
    if (keys.length > MAX_NOTES) {
      keys.sort((a,b) => String(all[a].checked_at || '').localeCompare(String(all[b].checked_at || '')));
      for (const old of keys.slice(0, keys.length - MAX_NOTES)) delete all[old];
    }
    s.setItem(STORAGE_KEY, JSON.stringify(all));
    return all[key];
  }

  function importData(data, storage) {
    const s = storage || (typeof localStorage !== 'undefined' ? localStorage : null);
    if (!s) throw new Error('Browser storage is unavailable.');
    if (!data || typeof data !== 'object' || Array.isArray(data)) throw new Error('Company research backup is invalid.');
    s.setItem(STORAGE_KEY, JSON.stringify(data));
    return Object.keys(data).length;
  }

  function summary(company, storage) {
    const r = get(company, storage);
    if (!r) return '';
    const a = analyze(r);
    const rating = a.rating === null ? 'Rating not entered' : `${a.rating.toFixed(1)}/5`;
    const count = a.count === null ? 'review count unknown' : `${a.count} reviews`;
    return `${rating} · ${count} · ${a.sample}`;
  }

  return { STORAGE_KEY, normalizeCompany, buildResearchLinks, sampleBand, analyze, getAll, get, save, importData, summary };
});
